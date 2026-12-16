"use client";

import { useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";
import { SelectField } from "@/components/datasets/workspace-controls";
import { Panel, PreviewTable } from "@/components/preview/primitives";
import { Button, EmptyState, ErrorState } from "@/components/ui";
import { Input, options } from "./configuration";

const colors = ["var(--color-link)", "var(--color-accent)", "var(--color-success)", "var(--color-warning)",
  "#ba8cfa", "#eb8dae", "#6dc9c0", "#e3af72"];
const tick = { fill: "var(--color-muted)", fontSize: 11 };
const tooltip = { background: "var(--color-shell)", border: "1px solid var(--color-outline)", borderRadius: 8 };
const grid = { stroke: "var(--color-outline)", strokeDasharray: "4 4" };
const compact = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 2 });

function unitLabel(value, unit) {
  return `${value}${unit ? (unit === "%" ? "%" : ` ${unit}`) : ""}`;
}

function Heatmap({ chart }) {
  const names = chart.categories.map(item => item.label);
  let heading = "Column";
  while (names.includes(heading)) heading += " label";
  return <PreviewTable caption="Correlation heatmap" columns={[heading, ...names]}
    rows={chart.categories.map(row => [row.label, ...chart.categories.map(column => {
      const coefficient = chart.data.find(item => item.x === column.key && item.y === row.key)?.value;
      const shade = coefficient === null || coefficient === undefined ? 0 : Math.round(Math.abs(coefficient) * 55);
      return <span key={column.key} title={coefficient == null ? "Unavailable" : String(coefficient)}
        className="block min-w-16 rounded px-2 py-1 text-center font-semibold"
        style={{ background: `color-mix(in srgb, ${coefficient < 0 ? "var(--color-warning)" : "var(--color-link)"} ${shade}%, var(--color-shell))` }}>
        {coefficient == null ? "—" : coefficient.toFixed(3)}
      </span>;
    })])} />;
}

function BoxPlot({ chart }) {
  const { minimum, q1, median, q3, maximum } = chart.data[0];
  const scale = Math.max(Math.abs(minimum), Math.abs(maximum), Number.MIN_VALUE);
  const low = minimum / scale;
  const high = maximum / scale;
  const point = value => high === low ? 300 : 38 + ((value / scale - low) / (high - low)) * 524;
  const left = point(minimum), right = point(maximum), quartile = point(q1), third = point(q3);
  return <>
    <svg viewBox="0 0 600 105" role="img" aria-label={`${chart.title}. Whiskers show the observed minimum and maximum.`} className="w-full max-w-3xl">
      <title>{[minimum, q1, median, q3, maximum].map(String).join(", ")}</title>
      <path d={`M${left} 47 H${right} M${left} 35 v24 M${right} 35 v24`} stroke="var(--color-link)" strokeWidth="2" />
      <rect x={quartile} y="23" width={Math.max(1, third - quartile)} height="48" rx="3"
        fill="var(--color-selected)" stroke="var(--color-link)" />
      <path d={`M${point(median)} 23 v48`} stroke="var(--color-accent)" strokeWidth="3" />
      <text x={left} y="91" textAnchor="middle" fill="var(--color-muted)" fontSize="12">{compact.format(minimum)}</text>
      {right - left > 45 && <text x={right} y="91" textAnchor="middle" fill="var(--color-muted)" fontSize="12">{compact.format(maximum)}</text>}
    </svg>
    <PreviewTable caption="Box plot values" columns={["Minimum", "Q1", "Median", "Q3", "Maximum"]}
      rows={[[minimum, q1, median, q3, maximum].map(value => unitLabel(value, chart.units[chart.axes.y]))]} />
  </>;
}

function StandardChart({ chart }) {
  const { chart_type: type, axes, series } = chart;
  const categories = new Map(chart.categories.map(item => [item.key, item.label]));
  const data = chart.data.map(item => ({
    ...item, label: type === "histogram" ? `${compact.format(item.lower)} – ${compact.format(item.upper)}`
      : categories.get(item.category) ?? item.category,
  }));
  const unit = series[0]?.unit;
  const margins = { top: 12, right: 18, bottom: 17, left: 8 };
  const popup = <Tooltip contentStyle={tooltip} itemStyle={{ color: "var(--color-foreground)" }}
    labelStyle={{ color: "var(--color-muted)" }} formatter={value => unitLabel(value, unit)} />;
  let plot;
  if (type === "scatter") {
    plot = <ScatterChart margin={margins}>
      <CartesianGrid {...grid} />
      <XAxis type="number" dataKey="x" name={axes.x} unit={series[0]?.unit ? ` ${series[0].unit}` : undefined} tick={tick} />
      <YAxis type="number" dataKey="y" name={axes.y} unit={series[1]?.unit ? ` ${series[1].unit}` : undefined} tick={tick} />
      <Tooltip contentStyle={tooltip} itemStyle={{ color: "var(--color-foreground)" }} />
      <Scatter name={chart.title} data={data} fill={colors[0]} isAnimationActive={false} />
    </ScatterChart>;
  } else if (type === "pie" || type === "doughnut") {
    plot = <PieChart>
      {popup}
      {data.length <= 12 && <Legend wrapperStyle={{ fontSize: 11 }} />}
      <Pie data={data} dataKey="value" nameKey="label" outerRadius="72%" innerRadius={type === "doughnut" ? "47%" : 0}
        isAnimationActive={false} stroke="var(--color-panel)">
        {data.map((item, index) => <Cell key={item.category} fill={colors[index % colors.length]} />)}
      </Pie>
    </PieChart>;
  } else {
    const x = <XAxis dataKey="label" tick={tick} minTickGap={22} tickLine={false} />;
    const y = <YAxis tick={tick} tickFormatter={value => compact.format(value)} width={54} />;
    plot = type === "line" ? <LineChart data={data} margin={margins}>
      <CartesianGrid {...grid} />{x}{y}{popup}
      <Line dataKey="value" name={series[0]?.label} stroke={colors[0]} strokeWidth={2} dot={data.length < 30}
        connectNulls={false} isAnimationActive={false} />
    </LineChart> : <BarChart data={data} margin={margins}>
      <CartesianGrid {...grid} />{x}{y}{popup}
      <Bar dataKey={series[0]?.key} name={series[0]?.label} fill={colors[0]} maxBarSize={56}
        radius={[4, 4, 0, 0]} isAnimationActive={false} />
    </BarChart>;
  }
  return <div className="h-72 min-w-0 w-full"><ResponsiveContainer width="100%" height="100%" minWidth={1} initialDimension={{ width: 480, height: 288 }}>{plot}</ResponsiveContainer></div>;
}

export function ChartDisplay({ record }) {
  const chart = record.result.evidence.calculation.values.chart;
  return <Panel title={chart.title}>
    <section aria-label={`${chart.chart_type} chart`} className="space-y-3">
      <p className="text-xs text-muted">{chart.axes.x} · {chart.axes.y}
        {Object.values(chart.units).length > 0 && ` · ${[...new Set(Object.values(chart.units))].join(", ")}`}</p>
      {!chart.data.length ? <EmptyState title="Chart unavailable" description={chart.limitations[0]} /> :
        chart.chart_type === "heatmap" ? <Heatmap chart={chart} /> :
        chart.chart_type === "box" ? <BoxPlot chart={chart} /> : <StandardChart chart={chart} />}
      {chart.sampling && <p className="text-xs text-muted">{chart.sampling.points} plotted of {chart.sampling.valid_pairs} valid pairs</p>}
      {chart.binning && <p className="text-xs text-muted">{chart.binning}</p>}
      {chart.whiskers && <p className="text-xs text-muted">Whiskers · {chart.whiskers}</p>}
      {chart.categories.some(category => category.components?.some(item => item.label_truncated)) &&
        <p className="text-xs text-muted">Some category labels are shortened for display.</p>}
      {chart.limitations.length > 0 && <ul className="list-disc space-y-1 pl-4 text-xs text-muted">
        {[...new Set(chart.limitations)].map(item => <li key={item}>{item}</li>)}
      </ul>}
      {chart.data.length > 0 && !["heatmap", "box"].includes(chart.chart_type) &&
        <details className="text-xs"><summary className="cursor-pointer">Chart data</summary>
          <div className="mt-2 max-h-64 overflow-auto">
            <PreviewTable caption="Accessible chart data" columns={Object.keys(chart.data[0])}
              rows={chart.data.map(row => Object.values(row).map(value => value ?? "Unavailable"))} />
          </div>
        </details>}
    </section>
  </Panel>;
}

export function ChartBuilder({ record, caps, columns, scope, busy, onSubmit }) {
  const derived = caps.chart_types.filter(type => record && caps.chart_sources[type] === record.request.operation);
  const choices = [...derived, ...caps.chart_types.filter(type => !caps.chart_sources[type])];
  const [form, setForm] = useState(() => ({ type: derived[0] ?? "histogram", title: "", x: "", y: "", bins: "10", points: "500" }));
  const [error, setError] = useState("");
  const change = field => value => setForm(previous => ({ ...previous, [field]: value }));
  const isDerived = derived.includes(form.type);
  function submit(event) {
    event.preventDefault();
    const selected = form.type === "scatter" ? [form.x, form.y] : [form.x];
    if (!isDerived && (selected.some(item => !item) || new Set(selected).size !== selected.length)) {
      setError("Select the required distinct chart columns.");
      return;
    }
    setError("");
    const { project_id, dataset_id, version_id, filters } = record?.request ?? scope;
    onSubmit({ project_id, dataset_id, version_id, filters: filters ?? [], operation: "chart",
      chart_type: form.type, title: form.title.trim() || `${form.type[0].toUpperCase()}${form.type.slice(1)} chart`,
      source: isDerived ? record.request : undefined, columns: isDerived ? undefined : selected,
      bins: form.type === "histogram" ? Number(form.bins) : undefined,
      point_limit: form.type === "scatter" ? Number(form.points) : undefined });
  }
  return <Panel title="Visualization">
    <form onSubmit={submit} className="space-y-3">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        <SelectField label="Chart type" options={options(choices)} value={form.type} onChange={value => value && change("type")(value)} />
        <Input label="Chart title" maxLength={80} value={form.title} onChange={change("title")} />
        {!isDerived && <SelectField label="Chart column" options={columns} value={form.x} onChange={change("x")} />}
        {form.type === "scatter" && <>
          <SelectField label="Y column" options={columns} value={form.y} onChange={change("y")} />
          <Input label="Scatter point limit" type="number" min="1" max={caps.limits.scatter_points} value={form.points} onChange={change("points")} required />
        </>}
        {form.type === "histogram" && <Input label="Histogram bins" type="number" min="2" max={caps.limits.histogram_bins}
          value={form.bins} onChange={change("bins")} required />}
      </div>
      {isDerived && <p className="text-xs text-muted">This chart uses the current analytical request and its recorded filters.</p>}
      {error && <ErrorState>{error}</ErrorState>}
      <Button type="submit" disabled={busy}>Generate chart</Button>
    </form>
  </Panel>;
}
