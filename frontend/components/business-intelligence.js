"use client";

import { useState } from "react";
import { ColumnList, dateRange, filterPayload, Filters, Input, labelFor, metricConfig, MetricFields, options } from "@/components/analytics/configuration";
import { valueOf } from "@/components/analytics/results";
import { DatasetSelectors, ResourceState, SelectField, useWorkspaceData } from "@/components/datasets/workspace-controls";
import { Detail, MetricCards, Panel, PreviewPage, PreviewTable } from "@/components/preview/primitives";
import { Badge, Button, EmptyState, ErrorState, LoadingState } from "@/components/ui";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { apiPath, workspaceRequest } from "@/lib/api/workspace";

const modules = {
  insights: { title: "AI Insights", heading: "Key findings", action: "Generate insights" },
  root_cause: { title: "Root Cause", heading: "Observed changes and potential contributing factors", action: "Analyze root cause" },
  risk_assessment: { title: "Risk Assessment", heading: "Risk overview", action: "Assess risk" },
  opportunity_discovery: { title: "Opportunities", heading: "Identified opportunities", action: "Find opportunities" },
};
const grid = "grid gap-4 sm:grid-cols-2 xl:grid-cols-3";
const details = "rounded-lg border border-outline bg-shell p-3 text-xs";
const display = value => value == null ? "Unspecified" : typeof value === "object" ? JSON.stringify(value) : String(value);
const initial = { objective: "", context: "", metricMode: "auto", metricKind: "aggregate", aggregation: "sum",
  mappings: {}, units: {}, unitColumns: {}, grain: "additive_records", timeGrain: "month", factors: [], filters: [] };

function numberInput(value, label, upper) {
  if (value == null || value === "") return undefined;
  const number = Number(value);
  if (!Number.isFinite(number) || number <= 0 || (upper != null && number > upper)) {
    throw Error(upper ? `${label} must be greater than zero and at most ${upper}.` : `${label} must be greater than zero.`);
  }
  return number;
}

function payload(module, form, caps, interpret, allowCloud) {
  let metrics = [];
  if (form.metricMode === "mapped") {
    if (form.metricKind === "kpi" && !caps.kpis.find(kpi => kpi.identifier === form.kpi)
      ?.required_roles.every(role => form.mappings[role])) throw Error("Map every required KPI input.");
    metrics = [metricConfig(form)];
  }
  const before = dateRange(form.baselineStart, form.baselineEnd);
  const after = dateRange(form.comparisonStart, form.comparisonEnd);
  if (Boolean(before) !== Boolean(after)) throw Error("Supply both periods to compare them.");
  const fraction = module === "opportunity_discovery" ? numberInput(form.closure, "Gap closure", 100) : undefined;
  return {
    module, objective: form.objective.trim() || undefined, business_context: form.context,
    metrics, date_column: form.dateColumn || undefined, group_column: form.groupColumn || undefined,
    grain: form.timeGrain, period: dateRange(form.start, form.end), baseline: before, comparison: after,
    factor_columns: form.factors, filters: filterPayload(form.filters),
    direction: form.direction || undefined, scenario_fraction: fraction === undefined ? undefined : fraction / 100,
    risk_thresholds: module === "risk_assessment" ? {
      deterioration_percent: numberInput(form.deterioration, "Deterioration threshold"),
      concentration_percent: numberInput(form.concentration, "Concentration threshold", 100),
      variability_ratio: numberInput(form.variability, "Variability threshold"),
    } : undefined,
    interpret, allow_cloud: allowCloud,
  };
}

function Evidence({ result, reference, scope, label = "Supporting evidence" }) {
  const [open, setOpen] = useState(false);
  const resource = useResource(open ? apiPath(`/bi/results/${result}/evidence/${reference.evidence_id}`, scope) : null);
  const data = resource.data;
  return <details className={details} onToggle={event => setOpen(event.currentTarget.open)}>
    <summary className="cursor-pointer text-link">{label}</summary>
    <div className="mt-2 space-y-2"><ResourceState resource={resource} />
      {data && <>
        <dl className="grid gap-2 sm:grid-cols-2">
          {[
            ["Evidence identifier", data.id], ["Dataset version", data.calculation.version_id],
            ["Method and revision", `${data.calculation.method} · ${data.calculation.method_version}`],
            ["Filters", data.calculation.filters.length ? data.calculation.filters : "None"],
            ["Denominator", data.calculation.denominator], ["Units", data.calculation.units],
            ["Calculation parameters", data.calculation.parameters],
          ].map(([name, value]) => <div key={name} className="min-w-0"><dt className="text-muted">{name}</dt>
            <dd className="break-all">{display(value)}</dd></div>)}
        </dl>
        {data.calculation.warnings.map((warning, index) => <p key={index}>{warning.message}</p>)}
        {data.values_limited && <p>The saved calculation values exceed the display limit.</p>}
      </>}
    </div>
  </details>;
}

function FindingDetails({ item }) {
  const scenario = item.scenario;
  return <div className="space-y-2">
    {!item.fact.startsWith(item.title) && <h4 className="font-semibold">{item.title}</h4>}
    <p>{item.fact}</p>
    <p className="font-semibold">{valueOf(item.value, item.unit)}</p>
    {item.denominator != null && <p>Denominator · {item.denominator}</p>}
    {item.risk && <p><Badge>{labelFor(item.risk.classification)}</Badge>{" "}
      {item.risk.threshold == null ? "No applicable threshold" : `Threshold ${item.risk.threshold}`} · {labelFor(item.risk.method)}</p>}
    {item.dimensions.labels && <p>Group · {item.dimensions.labels.map(label => `${label.column}=${display(label.value)}`).join(", ")}</p>}
    {item.dimensions.factor_column && <p>Factor · {item.dimensions.factor_column}</p>}
    {item.dimensions.periods && <p>Periods · {item.dimensions.periods.map(period => period.start + " to " + period.end).join(" / ")}</p>}
    {scenario && <div className={details}>
      <p className="font-semibold">Hypothetical gap closure</p>
      <dl className="mt-2 grid gap-1">
        <div><dt>Starting value</dt><dd>{valueOf(scenario.baseline, scenario.unit)}</dd></div>
        <div><dt>Reference benchmark</dt><dd>{valueOf(scenario.benchmark, scenario.unit)}</dd></div>
        <div><dt>Closure percentage</dt><dd>{valueOf(scenario.gap_fraction * 100, "%")}</dd></div>
        <div><dt>Metric direction</dt><dd>{labelFor(item.dimensions.direction)}</dd></div>
        <div><dt>Resulting hypothetical value</dt><dd>{valueOf(scenario.illustrative_value, scenario.unit)}</dd></div>
      </dl>
    </div>}
    {item.interpretation && <p>{item.interpretation}</p>}
    {item.implication && <p>{item.implication}</p>}
    {[...item.assumptions, ...item.limitations, ...item.warnings.map(warning => warning.message)].map((note, index) =>
      <p className="text-muted" key={index}>{note}</p>)}
  </div>;
}

function Findings({ result, config, scope }) {
  if (!result) return <EmptyState title="No analysis selected" description="Generate an analysis or open a saved result." />;
  const evidence = (item, label) => <Evidence key={item.evidence_id} result={result.id} scope={scope} reference={item} label={label} />;
  return <>
    {result.module === "insights" && result.findings.length > 0 && <MetricCards metrics={[...new Map(
      result.findings.map(item => [item.title, item])
    ).values()].slice(0, 3)
      .map(item => [item.title, valueOf(item.value, item.unit), labelFor(item.category)])} />}
    <Panel title={config.heading} description={result.objective}>
      {result.findings.length ? <PreviewTable caption={config.heading}
        columns={["Category", "Finding", "Evidence", result.module === "root_cause" ? "Investigation" : "Recommended action"]}
        rows={result.findings.map((item, index) => [
          <span key={index}>{labelFor(item.category)}{item.classification !== "observed" && <span className="block text-muted">{labelFor(item.classification)}</span>}</span>,
          <FindingDetails key="finding" item={item} />,
          <div key="evidence" className="grid min-w-28 gap-2">{evidence(item.evidence)}{item.related_evidence.map(ref => evidence(ref, "Related evidence"))}</div>,
          item.recommendation ?? "—",
        ])} /> : <EmptyState title={result.status === "unavailable" ? "Analysis unavailable" : "Insufficient data"}
          description="Review the limitations and adjust the selected inputs." />}
      {!!result.limitations.length && <div className="mt-4 space-y-2">
        <h3 className="text-sm font-semibold">Limitations</h3>
        <ul className="list-disc space-y-1 pl-4 text-xs text-muted">{result.limitations.map((item, index) => <li key={index}>{item.message}</li>)}</ul>
      </div>}
    </Panel>
    {result.interpretation_status !== "not_requested" && <Panel title="AI interpretation"
      description={result.interpretation_model ? `${result.interpretation_provider} · ${result.interpretation_model}` : undefined}>
      {result.interpretations.length ? result.interpretations.map((item, index) => <div key={index} className="mb-3 space-y-2">
        <Detail title={labelFor(item.category)}>{item.text}</Detail>{evidence(item.evidence)}
      </div>) : <p className="text-sm text-muted">Validated AI interpretation is unavailable. Deterministic findings are retained.</p>}
    </Panel>}
  </>;
}

function Analysis({ module, config, scope, model, caps, columns }) {
  const [form, setForm] = useState({ ...initial, kpi: caps.kpis[0]?.identifier ?? "" });
  const [selected, setSelected] = useState("");
  const [generated, setGenerated] = useState(null);
  const [offset, setOffset] = useState(0);
  const [interpret, setInterpret] = useState(false);
  const [consent, setConsent] = useState(null);
  const action = useWorkspaceAction();
  const ai = useResource("/ai/status");
  const list = useResource(apiPath("/bi/results", { ...scope, module, limit: 20, offset }));
  const saved = useResource(selected && generated?.id !== selected ? apiPath("/bi/results/" + selected, scope) : null);
  const active = ai.data?.active_provider;
  const providerKey = active + "/" + ai.data?.selection?.selected?.id;
  const needsConsent = interpret && active === "openai";
  const authorized = !needsConsent || consent === providerKey;
  const set = (name, value) => setForm(previous => ({ ...previous, ...(typeof name === "string" ? { [name]: value } : name) }));
  const risk = module === "risk_assessment";
  const opportunity = module === "opportunity_discovery";
  const root = module === "root_cause";

  function start(event) {
    event.preventDefault();
    if (!authorized || action.busy) return;
    action.run(async signal => {
      const body = payload(module, form, caps, interpret, needsConsent && authorized);
      const result = await workspaceRequest(apiPath("/bi/results", scope), { method: "POST", body, signal });
      if (signal.aborted) return;
      setGenerated(result);
      setSelected(result.id);
      setConsent(null);
      setOffset(0);
      list.reload();
    });
  }

  return <>
    <Panel title={root ? "Selected business problem" : "Analysis inputs"}>
      <form className="space-y-4" onSubmit={start}>
        <fieldset className="space-y-4" disabled={action.busy}>
          <div className={grid}>
            <Input label="Business objective" value={form.objective} onChange={value => set("objective", value)} maxLength={512} />
            <Input label="Business context" value={form.context} onChange={value => set("context", value)} maxLength={2000} />
            <SelectField label="Metric selection" value={form.metricMode} options={[{ id: "auto", name: "Automatic numeric measures" }, { id: "mapped", name: "Map a metric" }]}
              onChange={value => value && set("metricMode", value)} />
          </div>
          {form.metricMode === "mapped" && <MetricFields {...{ caps, columns, form }} change={set} explicitKpi />}
          <div className={grid}>
            {!opportunity && <SelectField label="Date column" value={form.dateColumn} options={columns} onChange={value => set("dateColumn", value)} placeholder="Use a unique date role" />}
            <SelectField label="Group column" value={form.groupColumn} options={columns} onChange={value => set("groupColumn", value)} placeholder="Use a unique category role" />
            {!opportunity && <SelectField label="Time grain" value={form.timeGrain} options={options(caps.time_grains)} onChange={value => value && set("timeGrain", value)} />}
            {(risk || opportunity) && <SelectField label="Metric direction" value={form.direction} options={options(["higher_is_better", "lower_is_better"])} onChange={value => set("direction", value)} />}
            {opportunity && <Input label="Hypothetical gap closure (%)" type="number" min="0" max="100" step="any" value={form.closure} onChange={value => set("closure", value)} />}
            {risk && [["Deterioration threshold (%)", "deterioration"], ["Concentration threshold (%)", "concentration"], ["Variability threshold (ratio)", "variability"]]
              .map(([label, field]) => <Input key={field} label={label} type="number" min="0" step="any" value={form[field]} onChange={value => set(field, value)} />)}
          </div>
          {!opportunity && <details className={details} open={root || undefined}><summary className="cursor-pointer">Analysis periods</summary>
            <p className="my-2 text-muted">End dates are exclusive. Root Cause requires a baseline and comparison range.</p>
            <div className={grid}>
              {[["Trend start", "start"], ["Trend end", "end"], ["Baseline start", "baselineStart"], ["Baseline end", "baselineEnd"],
                ["Comparison start", "comparisonStart"], ["Comparison end", "comparisonEnd"]].map(([label, field]) =>
                <Input key={field} label={label} type="date" value={form[field]} onChange={value => set(field, value)} />)}
            </div>
          </details>}
          {root && <ColumnList label="Potential factor columns" columns={columns} value={form.factors} max={4} onChange={value => set("factors", value)} />}
          <Filters caps={caps} columns={columns} filters={form.filters} change={value => set("filters", value)} />
          <div className="flex flex-wrap items-center gap-3 text-xs text-muted">
            <Badge>{active ? `${active} · ${ai.data?.selection?.selected?.id ?? "Connected"}` : "AI disconnected · deterministic analysis available"}</Badge>
            <Button onClick={ai.reload}>Refresh AI connection</Button>
            <label className="flex items-center gap-2"><input type="checkbox" checked={interpret} onChange={event => {
              setInterpret(event.target.checked); setConsent(null);
            }} /> Include optional AI interpretation</label>
          </div>
          {needsConsent && <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={authorized} onChange={event => setConsent(event.target.checked ? providerKey : null)} />
            Authorize OpenAI to receive selected evidence and business context for this request
          </label>}
        </fieldset>
        <Button variant="primary" type="submit" disabled={action.busy || !authorized}>{config.action}</Button>
        {action.busy && <LoadingState>Calculating and saving analysis…</LoadingState>}
        {action.error && <ErrorState>{action.error.message} Adjust inputs or retry.</ErrorState>}
      </form>
    </Panel>
    <Panel title="Saved analyses" description={`${model.dataset.name} · Version ${model.version.version_number}`}>
      <ResourceState resource={list} />
      {list.data && <div className="flex flex-wrap items-end gap-3">
        <SelectField label="Open saved analysis" value={selected} options={list.data.items.map(item => ({
          id: item.id, name: `${item.objective} · ${labelFor(item.status)} · ${new Date(item.created_at).toLocaleString()}`,
        }))} onChange={setSelected} />
        {offset > 0 && <Button onClick={() => setOffset(offset - 20)}>Previous</Button>}
        {list.data.next_offset != null && <Button onClick={() => setOffset(list.data.next_offset)}>Next</Button>}
      </div>}
    </Panel>
    <ResourceState resource={saved} />
    <Findings key={selected} result={selected && generated?.id === selected ? generated : saved.data} config={config} scope={scope} />
  </>;
}

export default function BusinessIntelligence({ module }) {
  const model = useWorkspaceData();
  const config = modules[module];
  const scope = { project_id: model.projectId, dataset_id: model.dataset?.id, version_id: model.version?.id };
  const profile = useResource(model.version ? apiPath(model.base + "/profile", model.versionScope) : null);
  const analytic = useResource("/analytics/capabilities");
  const kpis = useResource("/analytics/kpis");
  const key = [module, ...Object.values(scope)].join("/");
  return <PreviewPage title={config.title} description="Analyze a selected dataset version and inspect the evidence behind the findings.">
    <Panel title="Workspace selection"><DatasetSelectors model={model} /></Panel>
    {[profile, analytic, kpis].map((resource, index) => <ResourceState key={index} resource={resource} />)}
    {model.version && profile.data && analytic.data && kpis.data ?
      <Analysis key={key} module={module} config={config} scope={scope} model={model}
        caps={{ ...analytic.data, kpis: kpis.data }}
        columns={profile.data.columns.map(item => ({ id: item.name, name: item.name }))} /> :
      !model.version && <EmptyState title="Select a dataset version" description="Import a dataset or choose one from the workspace." />}
  </PreviewPage>;
}
