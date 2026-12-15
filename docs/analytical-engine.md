# Analytical engine

The engine accepts validated dataset views and typed arguments from the application service. It operates independently of HTTP, providers and conversation state. Use Pandas and NumPy for deterministic calculations. Return typed errors for invalid input and explicit insufficient-data results for valid requests with inadequate data.

~~~mermaid
flowchart LR
    Request["Typed operation and dataset version"] --> Check["Resolve columns, units and filters"]
    Check --> Execute["Deterministic Python operation"]
    Execute --> Verify["Validate outputs and denominators"]
    Verify --> Evidence["Versioned evidence and chart-ready data"]
~~~

| Capability | Proposed function |
| --- | --- |
| Profile and quality | Implemented in M7.4–M7.5 through profile_dataset and assess_data_quality. See the [methods and limitations](data-architecture.md#profiling-quality-and-cleaning-in-m74m75). |
| Statistics and KPIs | calculate_statistics, calculate_kpi |
| Time and comparison | analyze_trends, compare_periods, compare_groups |
| Correlation and outliers | analyze_correlation, detect_outliers |
| Data selection and summaries | filter_dataset, aggregate_data |
| Charts | generate_chart_data |

Each KPI declares required column roles, units, aggregation grain, denominator and missing-data behavior. Require compatible units, explicit period boundaries and comparison bases. Report sample size, exclusions and method for correlations and outliers. Use explicit null results for undefined ratios. Chart payloads include series keys, labels, units, order and missing points. Preserve unrounded numeric values for verification and apply display rounding separately.

Each evidence record carries evidence ID, project ID, dataset ID and version, operation and method revision, calculation parameters, filters, units, result, sample/exclusion counts and execution status. Link verified evidence to analytical results and reports. The [M3 service-operations example](../design/design-specification.md) illustrates a schema-independent workflow. Deterministic test fixtures should cover multiple domains.

Descriptive and diagnostic analytics are the initial focus. Predictive methods require suitable data and validation before release. AI-assisted recommendations must reference verified evidence and disclose uncertainty. Advanced ML is outside the initial core scope. See [testing](testing-strategy.md).
