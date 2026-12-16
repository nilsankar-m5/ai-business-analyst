import { MetricCards, Panel, PreviewTable } from "@/components/preview/primitives";
import { EmptyState } from "@/components/ui";
import { ChartDisplay } from "./charts";
import { labelFor } from "./configuration";

const displayNumber = new Intl.NumberFormat("en", { maximumSignificantDigits: 10 });
export function valueOf(value, unit) {
  if (value === null || value === undefined) return "Unavailable";
  if (typeof value !== "number") return String(value);
  return `${displayNumber.format(value)}${unit ? (unit === "%" ? "%" : ` ${unit}`) : ""}`;
}

function observationText(observation) {
  if (!observation) return "—";
  return `${observation.valid} valid of ${observation.total} · ${observation.missing} missing · ${observation.invalid} invalid`;
}

function Warnings({ warnings }) {
  const distinct = [...new Map(warnings.map(item => [`${item.code}:${item.column ?? ""}:${item.message}`, item])).values()];
  return distinct.length > 0 && <ul className="list-disc space-y-1 pl-4 text-xs leading-5 text-muted" aria-label="Analytical warnings">
    {distinct.map((item, index) => <li key={index}>{item.column ? `${item.column} · ` : ""}{item.message}</li>)}
  </ul>;
}

function SliceDetails({ row }) {
  return <details>
    <summary className="cursor-pointer">{row.row_count} rows{row.warnings.length ? ` · ${row.warnings.length} notices` : ""}</summary>
    <div className="mt-2 space-y-1">
      {Object.entries(row.observations).map(([name, observation]) => <p key={name}>{labelFor(name)} · {observationText(observation)}</p>)}
      {row.denominator !== null && <p>Denominator · {valueOf(row.denominator)}</p>}
      {row.coverage_incomplete && <p>Incomplete observed coverage</p>}
      <Warnings warnings={row.warnings} />
    </div>
  </details>;
}

function Statistics({ calculation }) {
  const { values, observations } = calculation;
  return <>
    <MetricCards metrics={[
      ["Selected rows", valueOf(values.row_count), `of ${calculation.input_rows} dataset rows`],
      ["Columns summarized", valueOf(values.summarized_column_count), `of ${values.column_count} columns`],
      ["Missing cells", valueOf(values.missing_cells), `${valueOf(values.valid_cells)} valid cells`],
    ]} />
    <PreviewTable caption="Descriptive statistics" columns={["Column", "Summary", "Observations", "Details"]}
      rows={Object.entries(values.columns).map(([name, stats]) => [name,
        stats.kind === "numeric" ? `Mean ${valueOf(stats.mean)} · Median ${valueOf(stats.median)}`
          : `${valueOf(stats.unique_count)} unique`,
        observationText(observations[name]), <details key={name}>
          <summary className="cursor-pointer">View statistics</summary>
          {stats.kind === "numeric" ? <dl className="mt-2 grid gap-x-4 gap-y-1 sm:grid-cols-2">
            {Object.entries(stats).filter(([key, value]) => key !== "kind" && (value === null || typeof value !== "object"))
              .map(([key, value]) => <div key={key}><dt className="text-muted">{labelFor(key)}</dt><dd>{valueOf(value)}</dd></div>)}
            <div><dt className="text-muted">Quartiles (Q1, Q2, Q3)</dt><dd>{Object.values(stats.quartiles).map(item => valueOf(item)).join(" · ")}</dd></div>
            <div><dt className="text-muted">Modes</dt><dd>{stats.modes.map(item => valueOf(item)).join(", ") || "None"}</dd></div>
            {stats.percentiles.map(item => <div key={item.percentile}><dt className="text-muted">Percentile {item.percentile}</dt>
              <dd>{valueOf(item.value)}</dd></div>)}
          </dl> : <ul className="mt-2 space-y-1">{stats.distribution.map((item, index) => <li key={index}>
            {String(item.value)}{item.label_truncated ? "…" : ""} · {item.count} ({valueOf(item.percentage, "%")})
          </li>)}</ul>}
        </details>])} />
  </>;
}

function Kpi({ calculation }) {
  return <MetricCards metrics={[
    [labelFor(calculation.formula_id), valueOf(calculation.values.value, calculation.units.result), calculation.values.formula],
    ["Selected rows", valueOf(calculation.selected_rows), `of ${calculation.input_rows} dataset rows`],
    ["Denominator", calculation.denominator == null ? "—" : valueOf(calculation.denominator), "When applicable"],
  ]} />;
}

function Trend({ values }) {
  return <>
    <MetricCards metrics={[
      ["Observed direction", labelFor(values.direction) || "Unavailable", "First to last valid period"],
      ["Absolute change", valueOf(values.absolute_change), "Across observed periods"],
      ["Growth", valueOf(values.percentage_change, "%"), "Relative to the first valid period"],
    ]} />
    <PreviewTable caption="Trend periods" columns={["UTC period", "Value", "Change", "Growth", "Moving average", "Cumulative", "Observations"]}
      rows={values.periods.map(row => [`${row.start} to ${row.end}`, valueOf(row.value, row.units.result),
        valueOf(row.absolute_change, row.units.result), valueOf(row.percentage_change, "%"), valueOf(row.moving_average, row.units.result),
        valueOf(row.cumulative, row.units.result), <SliceDetails key={row.start} row={row} />])} />
  </>;
}

function Comparison({ values, unit }) {
  return <>
    <MetricCards metrics={[
      ["Absolute difference", valueOf(values.absolute_difference, unit), "Comparison minus baseline"],
      ["Percentage difference", valueOf(values.percentage_difference, "%"), "Relative to baseline"],
    ]} />
    <PreviewTable caption="Period comparison" columns={["Period", "Start (UTC)", "End (exclusive)", "Value", "Observations"]}
      rows={["baseline", "comparison"].map(key => {
        const row = values[key];
        return [labelFor(key), row.start, row.end, valueOf(row.value, row.units.result), <SliceDetails key={key} row={row} />];
      })} />
  </>;
}

function Correlation({ values }) {
  let heading = "Column";
  while (values.columns.includes(heading)) heading += " label";
  return <>
    <PreviewTable caption="Correlation matrix" columns={[heading, ...values.columns]}
      rows={values.columns.map((name, index) => [name, ...values.matrix[index].map(item => valueOf(item))])} />
    <PreviewTable caption="Paired correlations" columns={["Column X", "Column Y", "Coefficient", "Association", "Observations"]}
      rows={values.pairs.map(pair => [pair.x, pair.y, valueOf(pair.coefficient),
        pair.warning ? labelFor(pair.warning.toLowerCase()) : `${pair.direction} · ${pair.strength}`, observationText(pair.observations)])} />
    <p className="text-xs text-muted">{values.limitations.join(" ")}</p>
  </>;
}

function Groups({ values }) {
  return <PreviewTable caption="Ranked groups" columns={["Group", "Rank", "Value", "Contribution", "Observations"]}
    rows={[...values.groups].sort((a, b) => (a.rank ?? Infinity) - (b.rank ?? Infinity)).map(row => [
      row.labels.map(label => `${label.column}: ${label.value ?? `(${label.kind})`}${label.label_truncated ? "…" : ""}`).join(" · "),
      row.rank ?? "—", valueOf(row.value, row.units.result), valueOf(row.contribution_percentage, "%"), <SliceDetails key={row.group_id} row={row} />,
    ])} />;
}

function Outliers({ values }) {
  return <>
    <MetricCards metrics={[
      ["Potential outliers", valueOf(values.potential_outlier_count), valueOf(values.potential_outlier_percentage, "%")],
      ["Valid observations", valueOf(values.valid_count), "Observations tested"],
      ["Detection boundaries", `${valueOf(values.lower)} to ${valueOf(values.upper)}`, "Potential outliers require investigation"],
    ]} />
    <PreviewTable caption="Potential outlier samples" columns={["Version ID", "Row position (zero-based)", "Value"]}
      rows={values.samples.map(row => [row.version_id, row.row_position, valueOf(row.value)])} />
  </>;
}

const views = { statistics: Statistics, kpi: Kpi, trend: Trend, period_comparison: Comparison,
  correlation: Correlation, group_comparison: Groups, outliers: Outliers };

function EvidenceDetails({ record }) {
  const { evidence, id } = record.result;
  const calculation = evidence.calculation;
  const entries = [
    ["Result ID", id], ["Evidence ID", evidence.id], ["Dataset ID", calculation.dataset_id],
    ["Dataset version", `Version ${record.version_number} · ${calculation.version_id}`],
    ["Version SHA-256", calculation.version_sha256], ["Operation", labelFor(calculation.operation)],
    ["Method", `${labelFor(calculation.method)} · revision ${calculation.method_version}`],
    ["Formula", calculation.values.formula ?? calculation.parameters.metric?.formula ?? labelFor(calculation.formula_id)],
    ["Input columns", calculation.input_columns.join(", ") || "No column selection"],
    ["Filters", calculation.filters.length ? calculation.filters.map(filter =>
      `${filter.column} ${labelFor(filter.operator)}${filter.value == null ? "" : ` ${JSON.stringify(filter.value)}`}`).join(" · ") : "None"],
    ["Selected rows", `${calculation.selected_rows} of ${calculation.input_rows}`],
    ["Denominator", calculation.denominator == null ? "See slice details where applicable" : valueOf(calculation.denominator)],
    ["Created", new Date(evidence.generated_at).toLocaleString()],
  ];
  return <details className="rounded-lg border border-outline p-3">
    <summary className="cursor-pointer text-sm font-semibold">Analytical evidence</summary>
    <dl className="mt-3 grid gap-2 text-xs sm:grid-cols-2">
      {entries.map(([label, value]) => <div key={label} className="min-w-0">
        <dt className="font-semibold text-muted">{label}</dt><dd className="break-words">{value}</dd>
      </div>)}
    </dl>
    {Object.keys(calculation.observations).length > 0 && <div className="mt-3 max-h-56 overflow-auto">
      <PreviewTable caption="Analytical observation counts" columns={["Input", "Observations"]}
        rows={Object.entries(calculation.observations).map(([name, count]) => [labelFor(name), observationText(count)])} />
    </div>}
    <details className="mt-3 text-xs">
      <summary className="cursor-pointer">Calculation parameters</summary>
      <pre className="mt-2 max-h-64 overflow-auto rounded border border-outline bg-shell p-2">{JSON.stringify(calculation.parameters, null, 2)}</pre>
    </details>
    <div className="mt-3"><Warnings warnings={calculation.warnings} /></div>
  </details>;
}

export function ResultDisplay({ record, history = false }) {
  const calculation = record.result.evidence.calculation;
  const View = views[calculation.operation];
  return <Panel title={history ? "Saved analytical result" : "Analytical result"} description={
    `Version ${record.version_number} · ${labelFor(calculation.operation)} · ${labelFor(calculation.status)}`
  }>
    <div className="space-y-4">
      {View && calculation.status === "unavailable" && <EmptyState title="Calculation unavailable"
        description={calculation.warnings[0]?.message ?? "Review the available observations and inputs."} />}
      {View ? <View calculation={calculation} values={calculation.values} unit={calculation.units.result} />
        : <ChartDisplay record={record} />}
      {View && <Warnings warnings={calculation.warnings} />}
      <EvidenceDetails record={record} />
    </div>
  </Panel>;
}
