# Analytical engine

M8.1–M8.5 implements read-only analytics as a local Python service. Call `AnalyticalEngine(storage).execute(request)` with a typed request or a mapping tagged by `operation`. Supported operations are `statistics`, `kpi`, `trend`, `period_comparison`, `correlation`, `group_comparison`, `outliers` and `chart`. Requests require the project, dataset and exact version IDs. The engine uses M7's scoped storage and checksum verification. It does not require an HTTP server, credentials or a provider.

| Module | Responsibility |
| --- | --- |
| `analytics.contracts` | Pydantic request, observation, warning, calculation, evidence and result contracts |
| `analytics.selection` | Scoped loading, role corrections, approved scalar filters and numeric observation validation |
| `analytics.statistics` | Numerical and categorical calculations |
| `analytics.kpis` | Business definitions, role mapping, unit and input validation, and KPI calculations |
| `analytics.engine` | Operation dispatch and evidence construction |
| `analytics.calendar` | Strict calendar parsing, UTC dates and period boundaries |
| `analytics.metrics` | Shared aggregates and KPI execution within a selected slice |
| `analytics.temporal` | Historical series and period comparison |
| `analytics.diagnostics` | Pairwise correlations, grouped metrics and potential outliers |
| `analytics.charts` | Bounded chart-ready data and renderer metadata |

## Selection and evidence

Apply up to 20 conjunctive filters. Each uses `column`, `operator` and an optional `value`. `equals` and `not_equals` use typed, case-sensitive equality and exclude missing values. `in` takes up to 50 typed choices. `gt`, `gte`, `lt` and `lte` compare finite numeric observations without parsing numeric strings. `date_range` takes two YYYY-MM-DD boundaries and uses an inclusive start and exclusive end. The missing checks `is_missing` and `is_not_missing` take no value. Filter and mapping columns must exist in the specified version. Counts include the original and selected rows and, per summarized column or resolved KPI input, total, valid, missing, invalid and excluded observations. Missing includes null and blank or whitespace-only text, following M7. Invalid calculations return stable warning codes or typed request errors. An unavailable KPI has a null value.

Each result has a UUID and one evidence object with its own UUID, a result reference and UTC generation time. The evidence calculation carries project, dataset, version and SHA-256, operation, formula ID and revision, method, input columns, filters, validated parameters, values, units, denominator when applicable, observation counts and warnings. Repeating the same calculation on the same input and role metadata reproduces the calculation content. Generated metadata is separate. The Flask adapter persists completed calculations and their metadata as immutable snapshots. Direct Python calls remain read-only with respect to SQLite results.

## Descriptive statistics

Select columns or summarize the whole dataset. Automatic classification combines M7 type inspection and corrected roles, so identifier, category, geography, date and text roles use categorical summaries. An explicit numeric or categorical request overrides that choice. Summaries give selected row count, source column count, valid and missing cell totals for the summarized columns, and per-column results.

- Numerical observations are finite real scalars. Boolean values, numeric-looking strings, non-finite values and integers that would round during binary64 conversion are excluded and counted. Storage parsing still follows M7 conventions. Numerical statistics include count, sum, mean, median, minimum, maximum, range, mode, quartiles, configurable percentiles (0–100), interquartile range, variance, standard deviation and coefficient of variation.
- Quartiles and percentiles use linear interpolation at index `(n−1) × p`, with `p` expressed as a fraction. Variance and standard deviation each report sample (`n−1`) and population (`n`) conventions. Sample dispersion requires two observations. Coefficient of variation is sample standard deviation divided by a positive mean and is returned as a fraction. Overflow or an undefined metric produces null and a warning. Arithmetic uses binary64 and is subject to floating-point precision and underflow.
- Tied numerical modes are ordered ascending. A maximum frequency of one produces no mode. Categorical frequencies use all valid observations as the denominator, with ties ordered by first occurrence. Categories preserve scalar types, so number 1 and text "1" count separately. Frequency and mode output defaults to 20 entries and is configurable up to 100. Distinct counts include omitted categories. Display labels longer than 256 characters are marked and truncated.

## Business KPIs

Requests declare the input grain as additive records or one row per order. M7's effective revenue and quantity roles can resolve a single matching column. Explicit mappings override inference. Multiple candidates produce an ambiguity warning, and specialized roles such as COGS, customer ID, order ID and acquisition expenditure require explicit mappings. The caller is responsible for the business meaning, compatible scope, units and additive grain of input records.

For each dimensional role, declare a uniform unit or identify a unit column. When both are supplied, they must agree. Unit-column checks apply to every selected row. Ratios or differences requiring like units reject incompatible inputs. The engine performs no currency or unit conversions. Numeric KPI inputs require complete finite records. Count-based rate inputs require nonnegative integers, and subset rates validate the numerator against the denominator per row. Ratio denominators must be positive. Signed revenue and net income remain valid where the formula allows them. Identifier inputs require complete finite numbers or nonblank text. Rates expressed as percentages are multiplied by 100.

| KPI identifier | Required roles and formula |
| --- | --- |
| `total_revenue` | Sum revenue |
| `total_cost` | Sum the explicitly mapped cost |
| `gross_profit` | Sum revenue minus sum identified COGS |
| `gross_profit_margin` | 100 × gross profit ÷ total revenue |
| `net_profit` | Sum verified net-income records |
| `net_profit_margin` | 100 × total net income ÷ total revenue |
| `total_quantity_sold` | Sum quantity sold |
| `average_selling_price` | Total revenue ÷ total quantity sold |
| `average_order_value` | Total revenue ÷ distinct order IDs |
| `order_count` | Count distinct order IDs, or rows if the grain is declared one row per order |
| `return_on_investment` | 100 × (attributable gross return minus investment cost) ÷ investment cost, with totals used on both sides |
| `total_output` | Sum output |
| `total_resource_input` | Sum resource input |
| `productivity` | Total output ÷ total resource input |
| `defect_rate` | 100 × total defective items ÷ total inspected items |
| `completion_rate` | 100 × total completed work ÷ total eligible work |
| `average_processing_time` | Mean of per-event processing durations |
| `on_time_delivery_rate` | 100 × total on-time deliveries ÷ total eligible deliveries |
| `capacity_utilization` | 100 × total used capacity ÷ total available capacity |
| `unique_customer_count` | Count distinct customer IDs |
| `revenue_per_customer` | Total revenue ÷ distinct customer IDs |
| `repeat_customer_rate` | 100 × customers with two or more distinct orders ÷ distinct customers |
| `conversion_rate` | 100 × total conversions ÷ total eligible opportunities |
| `customer_acquisition_cost` | Total acquisition spend ÷ unduplicated acquired-customer count for the same cohort |

Rate formulas use aggregate numerators and denominators. Repeat-customer calculations reject order IDs assigned to more than one customer. Inference does not establish whether sales, costs, returns or cohort counts are complete or additive. Verify business mappings and unit declarations before interpreting results. Numerical profiling limits, protected sources and immutable child versions are described in the [data architecture](data-architecture.md).

## Trends and period comparisons

Trend requests take `date_column`, calendar `grain`, a `metric`, an optional `period`, and a moving window of 2–52 buckets (default 3). Supported grains are day, week, month, quarter and year. Weeks begin Monday and end before the following Monday. Quarters start in January, April, July and October. Date-only values and timezone-naive ISO timestamps use UTC. Offset-aware timestamps are converted to UTC before grouping. Unambiguous ISO dates and timestamps in the supported 1678–2260 range are accepted. Blank and invalid dates are counted separately.

Explicit bounds are YYYY-MM-DD with inclusive start and exclusive end. The default trend range spans the first through the last selected observation day. Missing buckets have null values and zero rows. Genuine zeros are retained. A coverage warning marks requested intervals that clip a calendar bucket or extend outside observed date coverage. Observed endpoints establish coverage bounds only. They cannot establish completeness within a bucket.

A metric is tagged `kind: "aggregate"` or `kind: "kpi"`. Aggregate methods are `sum`, `mean`, `median`, `min`, `max`, `count`, `distinct_count` and sample `std`. Columnless count counts rows. Column counts use valid supported observations. A unit column verifies one nonblank matching unit in each measured slice. A declared unit without a unit column is a caller assertion. KPI metrics accept registry fields and recompute each numerator and denominator within its own slice.

Growth compares adjacent observed buckets without bridging gaps. Percentage change is 100 × difference ÷ baseline when the baseline is positive. Zero and negative baselines retain the absolute change and suppress the percentage. Moving averages need a complete window, including zeros. Cumulative totals apply to additive metrics and stop at the first unavailable bucket. Historical direction compares the first and last valid values, with at least two comparable periods. Highest and lowest periods use the earliest period in a tie. These are descriptive historical observations.

Period comparison requires `comparison` bounds and a `mode`. Previous period uses the immediately preceding equal-day range. Monthly and quarterly comparisons require full calendar periods and compare the previous calendar month or quarter. Year over year shifts both boundaries back one calendar year and follows Gregorian leap-day adjustment. A custom request also supplies `baseline`. The response exposes each range, metric, units, denominator, row and input counts. Overlapping ranges withhold the change. Unequal durations and incomplete coverage are flagged. Incompatible units withhold cross-period comparisons.

## Diagnostic methods

- **Correlation** uses pairwise-complete Pearson or Pearson on average ranks for Spearman. Matrices preserve column order. Each pair reports valid, missing and invalid row counts. Fewer than three observations and constant paired inputs give null coefficients. Numerical noise below 10⁻¹⁵ is treated as zero. Descriptive levels are none at zero, weak below absolute 0.30, moderate from 0.30 to below 0.70, and strong from 0.70. These labels are conventions. The engine makes no claim of significance or causation.
- **Group comparison** accepts up to three grouping columns. A group key with a calendar grain derives a UTC category. Missing labels and invalid date labels remain visible as distinct categories. Groups smaller than three rows are flagged. Dense descending ranks tie at equal values. Only compatible and nonnegative additive results with a complete positive total receive contribution percentages. Rates, margins and ratios are recalculated from the underlying inputs per group.
- **Outliers** use linear Q1 and Q3 with Tukey fences Q1 − multiplier × IQR and Q3 + multiplier × IQR (default multiplier 1.5, at least four values), or absolute population Z-scores (default threshold 3, at least three values). Only strict boundary exceedances are flagged. Zero IQR or deviation makes that method unavailable. Counts use all valid observations. Bounded samples carry the dataset version and zero-based position in the version before filtering. A flag identifies a record for investigation and leaves all stored data intact.

## Chart data contracts and limits

The `chart` operation returns a chart specification within deterministic evidence and a separate generated `chart_reference` with dataset, version and evidence IDs. Chart specifications carry title, type, axis labels, units, series, categories, data and limitations. Line, bar and heatmap charts use trend, group and correlation requests respectively. Pie and doughnut charts require a group metric with a complete nonnegative additive total, a positive denominator and a known common unit. Derived charts take a nested `source` request with the same project, dataset, version and filter list.

Scatter takes two columns and samples evenly spaced valid pairs in version order when limited. Correlation calculations use unsampled observations. Histograms count all valid values in equal-width bins where representable. Intervals exclude their upper edge except the last interval. A constant series has one bin. Box charts use the observed minimum, Q1, median, Q3 and maximum, with min/max whiskers. Group display values exceeding 256 characters are marked as truncated and retain distinct keys.

| Limit | Handling |
| --- | --- |
| 366 time buckets and 100 groups | Reject requests beyond the limit and ask for a narrower selection. |
| 12 unique correlation columns | Reject requests above 12, including heatmap sources. |
| 500 scatter points | Deterministically sample endpoints and evenly spaced positions. Report both plotted and valid counts. |
| 2–50 requested histogram bins | Report fewer bins if data are constant or adjacent boundaries cannot be represented distinctly. |
| 0–100 outlier samples, default 20 | Report full counts and disclose when only the first flagged version rows are shown. |

## Verification and next scope

The complete backend suite passed 149 tests, including the 115-test M8.1–M8.3 baseline. Isolated workflows verified analytical calculations, chart inputs, version selection, deterministic evidence and original-source SHA-256. See the [M8.1–M8.3 evidence](../codex-evidence/03-build/M8.1-M8.3-task-log.md) and [M8.4–M8.5 evidence](../codex-evidence/03-build/M8.4-M8.5-task-log.md).

M8.6–M8.7 adds the analytical REST API, SQLite result snapshots and Analytics Studio. See the [implemented endpoints](api-specification.md#implemented-analytical-endpoints) and [result lifecycle](data-architecture.md#analytical-result-lifecycle). AI interpretation and forecasting remain outside M8. The consolidated [M8 completion log](../codex-evidence/03-build/M8.8-task-log.md) records Engineer approval and verification.

## Agent tool evidence

M10.2 reuses the analytical engine and the M7 profiling and quality functions for registered read-only agent tools. It stores actual calculations in the existing M8 evidence table with an internal origin marker. Agent snapshots remain outside the Analytics Studio history and are retrieved under the original project, dataset, version and matching evidence IDs and checksum. See the [tool contract and limits](ai-architecture.md#m102-analytical-tool-registry-and-executor).

## Agent observations in M10.3 and M10.4

The orchestrator validates proposals against the offered tool schemas and delegates to the existing executor. It loads scoped evidence snapshots to prepare model observations. Observations preserve calculation status, inputs, units, filters, denominators, warnings and the version hash. Oversized value payloads receive a bounded summary and the full scoped evidence reference. Calculation metadata stays mandatory even when values are summarized. The internal run retains already collected references if a later model request reaches the context limit.

## Claim validation over analytical results

The validator recognizes descriptive count and numeric statistics, business KPI values, period and trend values and changes, and group values and contribution shares. It uses the recorded metric dimension, edited schema scope, formula, filter and warnings. Recorded percentages and percentage-point differences are separate measures. Period-comparison growth uses the baseline value as its denominator. Sample and population statistics retain distinct names and observation bases. Descriptive statistics without stored units remain unit-unspecified.

Values match exactly as decimal representations unless the claim specifies zero through twelve decimal places. In that case the stored value is rounded to that scale with decimal half-even rounding. No relative tolerance or implicit conversion is applied. Zero is distinct from an unavailable result. The original snapshot value and calculation metadata remain in the verified section.

## AI Insights selection and interpretation

AI Insights orchestrates the existing analytical tool executor for registered KPIs, descriptive statistics, historical trends, explicit period comparisons, group comparisons, IQR outliers and data quality. A business KPI requires explicit mappings for its required roles. Default selection ranks numeric measures by lexical overlap with the objective and business context, breaking ties by column name. It selects at most two measures. Date or category columns are inferred only when one eligible column matches the role. Explicit mappings resolve ambiguity.

Findings reuse recorded values, units, denominators, filters, method revisions and version checksums. Group extrema use the existing ranks and are presented as numeric positions rather than business judgments. Observed changes do not imply statistical significance or causality. Potential outliers are review signals. Missing inputs, insufficient samples, overlapping quality counts and incomplete period coverage remain visible limitations. Result categories and snapshot references let later modules reuse the same persistence and retrieval boundaries.

## Diagnostic, risk and opportunity methods

Root Cause Analysis starts with a nonzero observed change across two explicit periods. It reuses the existing trend and matched segment calculations. Signed additive segment movements are reported only when corresponding groups, units and totals reconcile within absolute and relative tolerances of 1e-9. For non-additive metrics, comparable changes describe each segment without attribution. Missing segment observations are never imputed. Pearson coefficients use pairwise complete observations from the filtered dataset and describe association only.

Risk Assessment uses direction supplied by the caller when assessing deterioration. It compares adverse relative change magnitude, largest nonnegative additive segment share, or sample coefficient of variation against the matching supplied threshold. Meeting the threshold classifies a signal as elevated. A signal below its threshold is suppressed. Without a threshold an observed signal is unclassified. An absolute deterioration can be reported when the relative baseline is unavailable. Quality and outlier rules remain review signals. No probability or financial loss is estimated.

Opportunity Discovery requires a preferred direction and comparable segment extrema to identify a performance gap. A supplied gap fraction produces a hypothetical interpolation between the selected segment and benchmark. Percentage levels and percentage-point gaps keep separate units. Implementation cost, return and transferability remain unestimated. Data quality findings may also suggest an investigation or improvement.

## BI user inputs and evidence display

The BI screens expose aggregate and registered KPI mappings, date and group dimensions, comparison periods, filters, risk thresholds and hypothetical gap closure where applicable. Findings show the calculation category, observed values, units and limitations. Evidence panes retrieve the scoped snapshot and show the dataset version, method revision, parameters, filters, units, denominators and warnings. Opportunity scenarios expose the starting value, benchmark, closure fraction, direction and hypothetical result.
