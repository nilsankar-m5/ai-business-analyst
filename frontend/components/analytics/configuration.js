"use client";

import { useState } from "react";
import { SelectField } from "@/components/datasets/workspace-controls";
import { Button, ErrorState } from "@/components/ui";

const control = "min-h-9 w-full rounded-lg border border-outline bg-shell px-3 text-[13px] text-foreground";
const grid = "grid gap-3 sm:grid-cols-2 xl:grid-cols-3";
export const labelFor = value => String(value ?? "").replaceAll("_", " ");
export const options = values => values.map(id => ({ id, name: labelFor(id) }));

export function Input({ label, value, onChange, ...props }) {
  return <label className="grid min-w-0 gap-1.5 text-xs font-medium text-muted">
    {label}<input className={control} value={value ?? ""} onChange={event => onChange(event.target.value)} {...props} />
  </label>;
}

export function ColumnList({ label, columns, value, max, onChange }) {
  return <fieldset className="sm:col-span-2">
    <legend className="mb-2 text-xs font-medium text-muted">{label}</legend>
    <div className="grid max-h-36 gap-1.5 overflow-y-auto rounded-lg border border-outline bg-shell p-3 sm:grid-cols-2">
      {columns.map(column => <label key={column.id} className="flex items-start gap-2 break-all text-xs">
        <input type="checkbox" className="mt-0.5 accent-link"
          checked={value.includes(column.id)} disabled={!value.includes(column.id) && value.length >= max}
          onChange={event => onChange(event.target.checked ? [...value, column.id] : value.filter(item => item !== column.id))} />
        {column.name}
      </label>)}
    </div>
  </fieldset>;
}

const initial = caps => ({
  kind: "auto", columns: [], percentiles: "", frequency: "20", kpi: caps.kpis[0]?.identifier ?? "",
  mappings: {}, units: {}, unitColumns: {}, grain: "additive_records", aggregation: "sum",
  metricKind: "aggregate", dateColumn: "", timeGrain: "month", start: "", end: "", baselineStart: "",
  baselineEnd: "", mode: "month_over_month", moving: "3", correlation: "pearson",
  groups: [{ column: "" }], outlier: "iqr", threshold: "", samples: "20", filters: [],
});

const withoutEmpty = object => Object.fromEntries(Object.entries(object).filter(([, value]) => value?.trim()));

function kpiConfig(form) {
  const definition = form.kpi;
  return {
    kpi: definition, grain: form.grain, mappings: withoutEmpty(form.mappings),
    units: withoutEmpty(form.units), unit_columns: withoutEmpty(form.unitColumns),
  };
}

export function metricConfig(form) {
  if (form.metricKind === "kpi") return { kind: "kpi", ...kpiConfig(form) };
  const { aggregation } = form;
  if (!form.metricColumn && aggregation !== "count") throw Error("Select a metric column.");
  const hasUnits = !["count", "distinct_count"].includes(aggregation);
  return {
    kind: "aggregate", aggregation, column: form.metricColumn || undefined,
    unit: hasUnits ? form.metricUnit?.trim() || undefined : undefined,
    unit_column: hasUnits ? form.metricUnitColumn || undefined : undefined,
  };
}

export function dateRange(start, end, required) {
  if (!required && !start && !end) return undefined;
  if (!start || !end || start >= end) throw Error("Enter an end date after the start date.");
  return { start, end };
}

export function filterPayload(filters) {
  return filters.map(({ column, operator, type, value }) => {
    if (!column) throw Error("Select a column for each filter.");
    if (["is_missing", "is_not_missing"].includes(operator)) return { column, operator };
    if (operator === "date_range") {
      const [start, end] = value.split(",").map(item => item.trim());
      dateRange(start, end, true);
      return { column, operator, value: [start, end] };
    }
    function scalar(text) {
      if (type === "number" || ["gt", "gte", "lt", "lte"].includes(operator)) {
        if (!text.trim() || !Number.isFinite(Number(text))) throw Error("Enter a finite number for the filter.");
        return Number(text);
      }
      if (type === "boolean") {
        if (!["true", "false"].includes(text)) throw Error("Enter true or false for the filter.");
        return text === "true";
      }
      return text;
    }
    return { column, operator, value: operator === "in" ? value.split(",").map(item => scalar(item.trim())) : scalar(value) };
  });
}

function buildRequest(scope, operation, form) {
  const request = { ...scope, operation, filters: filterPayload(form.filters) };
  if (operation === "statistics") {
    const percentiles = form.percentiles.trim() ? form.percentiles.split(",").map(item => item.trim()) : [];
    if (percentiles.some(item => !item || !Number.isFinite(Number(item)) || Number(item) < 0 || Number(item) > 100)) {
      throw Error("Enter comma-separated percentiles between 0 and 100.");
    }
    return { ...request, kind: form.kind, columns: form.columns, percentiles: percentiles.map(Number),
      frequency_limit: Number(form.frequency) };
  }
  if (operation === "kpi") return { ...request, ...kpiConfig(form) };
  if (operation === "correlation") {
    if (form.columns.length < 2) throw Error("Select at least two columns for correlation.");
    return { ...request, columns: form.columns, method: form.correlation };
  }
  if (operation === "outliers") {
    if (!form.column) throw Error("Select a numerical column.");
    return { ...request, column: form.column, method: form.outlier, threshold: form.threshold ? Number(form.threshold) : undefined,
      sample_limit: Number(form.samples) };
  }
  const metric = metricConfig(form);
  if (operation === "group_comparison") {
    if (form.groups.some(group => !group.column) || new Set(form.groups.map(group => group.column)).size !== form.groups.length) {
      throw Error("Select a different column for each grouping.");
    }
    return { ...request, metric, groups: form.groups };
  }
  if (!form.dateColumn) throw Error("Select a date column.");
  if (operation === "trend") return { ...request, metric, date_column: form.dateColumn, grain: form.timeGrain,
    period: dateRange(form.start, form.end, false), moving_window: Number(form.moving) };
  return { ...request, metric, date_column: form.dateColumn, mode: form.mode,
    baseline: form.mode === "custom" ? dateRange(form.baselineStart, form.baselineEnd, true) : undefined,
    comparison: dateRange(form.start, form.end, true) };
}

function KpiFields({ caps, columns, form, change, explicitKpi }) {
  const definition = caps.kpis.find(item => item.identifier === form.kpi);
  if (!definition) return null;
  const field = (bag, key) => value => change(bag, { ...form[bag], [key]: value });
  return <>
    <div className={grid}>
      <SelectField label="Business KPI" value={form.kpi} options={caps.kpis.map(item => ({ id: item.identifier, name: item.display_name }))}
        onChange={id => id && change({ kpi: id, mappings: {}, units: {}, unitColumns: {} })} />
      <SelectField label="Record grain" value={form.grain} options={options(["additive_records", "one_row_per_order"])}
        onChange={value => value && change("grain", value)} />
    </div>
    <p className="text-xs text-muted">{definition.business_definition}. {definition.applicability}</p>
    {[...definition.required_roles, ...definition.optional_roles].map(role => <div className={grid} key={role}>
      <SelectField label={labelFor(role)} value={form.mappings[role]} options={columns}
        placeholder={!explicitKpi && definition.inferable_roles.includes(role) ? "Infer from a unique role" : "Map a column…"}
        onChange={field("mappings", role)} />
      {definition.dimensional_roles.includes(role) && <>
        <Input label={`${labelFor(role)} unit`} value={form.units[role]} onChange={field("units", role)} placeholder="e.g. USD or hours" maxLength={80} />
        <SelectField label={`${labelFor(role)} unit column`} value={form.unitColumns[role]} options={columns}
          onChange={field("unitColumns", role)} placeholder="Optional unit column" />
      </>}
    </div>)}
  </>;
}

export function MetricFields({ caps, columns, form, change, explicitKpi = false }) {
  const count = ["count", "distinct_count"].includes(form.aggregation);
  return <>
    <div className={grid}>
      <SelectField label="Metric type" value={form.metricKind} options={options(["aggregate", "kpi"])}
        onChange={value => value && change("metricKind", value)} />
      {form.metricKind === "aggregate" && <>
        <SelectField label="Aggregation" value={form.aggregation} options={options(caps.aggregations)}
          onChange={value => value && change("aggregation", value)} />
        <SelectField label="Metric column" value={form.metricColumn} options={columns} onChange={value => change("metricColumn", value)}
          placeholder={form.aggregation === "count" ? "Count rows" : "Select a column…"} />
        {!count && <>
          <Input label="Metric unit" value={form.metricUnit} onChange={value => change("metricUnit", value)} maxLength={80} />
          <SelectField label="Metric unit column" value={form.metricUnitColumn} options={columns}
            onChange={value => change("metricUnitColumn", value)} />
        </>}
      </>}
    </div>
    {form.metricKind === "kpi" && <KpiFields {...{ caps, columns, form, change, explicitKpi }} />}
  </>;
}

export function Filters({ caps, columns, filters, change }) {
  function update(index, field, value) {
    change(filters.map((filter, key) => key === index ? { ...filter, [field]: value } : filter));
  }
  return <details className="rounded-lg border border-outline p-3">
    <summary className="cursor-pointer text-sm font-medium">Analytical filters{filters.length ? ` (${filters.length})` : ""}</summary>
    <div className="mt-3 space-y-3">
      <p className="text-xs text-muted">Rows must match every filter. Separate range boundaries or list choices with a comma.</p>
      {filters.map((item, index) => <fieldset key={index} className={grid}>
        <legend className="sr-only">Filter {index + 1}</legend>
        <SelectField label="Filter column" value={item.column} options={columns} onChange={value => update(index, "column", value)} />
        <SelectField label="Filter operator" value={item.operator} options={options(caps.filter_operators)}
          onChange={value => value && update(index, "operator", value)} />
        {!["is_missing", "is_not_missing", "date_range", "gt", "gte", "lt", "lte"].includes(item.operator) &&
          <SelectField label="Filter value type" value={item.type} options={options(["text", "number", "boolean"])}
            onChange={value => value && update(index, "type", value)} />}
        {!["is_missing", "is_not_missing"].includes(item.operator) &&
          <Input label="Filter value" value={item.value} onChange={value => update(index, "value", value)} maxLength={512}
            placeholder={item.operator === "date_range" ? "YYYY-MM-DD, YYYY-MM-DD" : undefined} />}
        <Button onClick={() => change(filters.filter((_, key) => key !== index))}>Remove filter {index + 1}</Button>
      </fieldset>)}
      <Button disabled={filters.length >= caps.limits.filters}
        onClick={() => change([...filters, { column: "", operator: "equals", type: "text", value: "" }])}>Add filter</Button>
    </div>
  </details>;
}

export function Configuration({ operation, scope, caps, columns, busy, onSubmit }) {
  const [form, setForm] = useState(() => initial(caps));
  const [error, setError] = useState("");
  const change = (key, value) => setForm(previous => ({ ...previous, ...(typeof key === "string" ? { [key]: value } : key) }));
  const field = name => value => change(name, value);
  const grouped = operation === "group_comparison";
  const temporal = ["trend", "period_comparison"].includes(operation);
  const select = (label, name, values) => <SelectField label={label} value={form[name]} options={options(values)}
    onChange={value => value && change(name, value)} />;
  function submit(event) {
    event.preventDefault();
    try {
      const request = buildRequest(scope, operation, form);
      setError("");
      onSubmit(request);
    } catch (failure) {
      setError(failure.message);
    }
  }
  return <form className="space-y-4" onSubmit={submit}>
    {operation === "kpi" && <KpiFields {...{ caps, columns, form, change }} />}
    {(temporal || grouped) && <MetricFields {...{ caps, columns, form, change }} />}
    {temporal && <div className={grid}>
      <SelectField label="Date column" value={form.dateColumn} options={columns} onChange={field("dateColumn")} />
      {operation === "trend" ? <>
        {select("Time interval", "timeGrain", caps.time_grains)}
        <Input label="Moving average window" type="number" min={caps.limits.moving_window.min} max={caps.limits.moving_window.max}
          value={form.moving} onChange={field("moving")} required />
      </> : select("Comparison mode", "mode", caps.comparison_modes)}
      <Input label={operation === "trend" ? "Range start" : "Comparison start"} type="date" value={form.start} onChange={field("start")} />
      <Input label={operation === "trend" ? "Range end (exclusive)" : "Comparison end (exclusive)"} type="date" value={form.end} onChange={field("end")} />
      {operation === "period_comparison" && form.mode === "custom" && <>
        <Input label="Baseline start" type="date" value={form.baselineStart} onChange={field("baselineStart")} />
        <Input label="Baseline end (exclusive)" type="date" value={form.baselineEnd} onChange={field("baselineEnd")} />
      </>}
    </div>}
    {grouped && <div className="space-y-3">
      {form.groups.map((group, index) => <div key={index} className={grid}>
        <SelectField label={`Group column ${index + 1}`} options={columns} value={group.column}
          onChange={value => change("groups", form.groups.map((item, key) => key === index ? { ...item, column: value } : item))} />
        <SelectField label={`Group date interval ${index + 1}`} options={options(caps.time_grains)} value={group.grain}
          placeholder="Categorical values" onChange={value => change("groups", form.groups.map((item, key) =>
            key === index ? { ...item, grain: value || undefined } : item))} />
        {index > 0 && <Button onClick={() => change("groups", form.groups.filter((_, key) => key !== index))}>Remove group {index + 1}</Button>}
      </div>)}
      <Button disabled={form.groups.length >= caps.limits.grouping_columns}
        onClick={() => change("groups", [...form.groups, { column: "" }])}>Add grouping column</Button>
    </div>}
    {["correlation", "statistics"].includes(operation) && <div className={grid}>
      {operation === "statistics" ? select("Summary type", "kind", caps.statistics_kinds)
        : select("Correlation method", "correlation", caps.correlation_methods)}
      <ColumnList label={operation === "statistics" ? "Summary columns (all if none selected)" : "Correlation columns"}
        max={operation === "statistics" ? caps.limits.statistics_columns : caps.limits.correlation_columns}
        columns={columns} value={form.columns} onChange={field("columns")} />
      {operation === "statistics" && <>
        {form.kind !== "categorical" && <Input label="Percentiles" placeholder="e.g. 10, 90" value={form.percentiles} onChange={field("percentiles")} />}
        <Input label="Frequency and mode limit" type="number" min="1" max="100" value={form.frequency} onChange={field("frequency")} required />
      </>}
    </div>}
    {operation === "outliers" && <div className={grid}>
      <SelectField label="Numerical column" options={columns} value={form.column} onChange={field("column")} />
      {select("Outlier method", "outlier", caps.outlier_methods)}
      <Input label="Outlier threshold" type="number" min="0.01" max="100" step="any" value={form.threshold}
        placeholder={form.outlier === "iqr" ? "Default 1.5" : "Default 3"} onChange={field("threshold")} />
      <Input label="Outlier sample limit" type="number" min="0" max={caps.limits.outlier_samples} value={form.samples} onChange={field("samples")} required />
    </div>}
    <Filters caps={caps} columns={columns} filters={form.filters} change={field("filters")} />
    {error && <ErrorState>{error}</ErrorState>}
    <Button type="submit" variant="primary" disabled={busy}>{busy ? "Running analysis…" : "Run analysis"}</Button>
  </form>;
}
