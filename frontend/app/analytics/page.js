"use client";

import { useState } from "react";
import { ChartBuilder } from "@/components/analytics/charts";
import { Configuration, labelFor } from "@/components/analytics/configuration";
import { ResultDisplay } from "@/components/analytics/results";
import { DatasetSelectors, ResourceState, SelectField, useWorkspaceData } from "@/components/datasets/workspace-controls";
import { Panel, PreviewTable } from "@/components/preview/primitives";
import { Button, EmptyState, ErrorState, LoadingState, PageHeading } from "@/components/ui";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { apiPath, workspaceRequest } from "@/lib/api/workspace";

const base = "/analytics";
const pageSize = 6;

function History({ history, page, setPage, open, busy }) {
  const data = history.data;
  return <Panel title="Saved analyses">
    <ResourceState resource={history} />
    {data && <div className="space-y-3">
      <PreviewTable caption="Saved analyses" columns={["Analysis", "Dataset version", "Status", "Created", "Action"]}
        empty="No analyses have been saved for this dataset."
        rows={data.items.map(item => [
          labelFor(item.formula_id), `Version ${item.version_number}`, labelFor(item.status), new Date(item.created_at).toLocaleString(),
          <Button key={item.id} disabled={busy} onClick={() => open(item)} aria-label={`Open ${labelFor(item.formula_id)} · version ${item.version_number}`}>Open</Button>,
        ])} />
      {data.total > pageSize && <div className="flex items-center gap-3 text-xs">
        <Button disabled={busy || page === 1} onClick={() => setPage(page - 1)}>Previous analyses</Button>
        <span>Page {page} of {Math.ceil(data.total / pageSize)}</span>
        <Button disabled={busy || page * pageSize >= data.total} onClick={() => setPage(page + 1)}>Next analyses</Button>
      </div>}
      <Button disabled={busy} onClick={history.reload}>Refresh saved analyses</Button>
    </div>}
  </Panel>;
}

function WorkspaceAnalysis({ model, scope, profile, caps }) {
  const [operation, setOperation] = useState("statistics");
  const context = `${scope.version_id}:${operation}`;
  return <>
    <Panel title="Analysis operation">
      <SelectField label="Analytical operation" value={operation} options={caps.operations.filter(item => item.id !== "chart")}
        onChange={value => value && setOperation(value)} />
    </Panel>
    <AnalysisRun key={context} {...{ model, scope, profile, caps, operation }} />
  </>;
}

function AnalysisRun({ model, scope, profile, caps, operation }) {
  const [record, setRecord] = useState(null);
  const [chart, setChart] = useState(null);
  const [historical, setHistorical] = useState(false);
  const [retry, setRetry] = useState(null);
  const [page, setPage] = useState(1);
  const history = useResource(apiPath(`${base}/results`, { project_id: scope.project_id, dataset_id: scope.dataset_id, page, page_size: pageSize }));
  const action = useWorkspaceAction();
  const columns = profile.columns.map(column => ({ id: column.name, name: `${column.name} · ${labelFor(column.effective_role)}` }));

  function request(path, body, destination) {
    const perform = () => action.run(async signal => {
      const data = await workspaceRequest(path, { method: body ? "POST" : "GET", body, signal });
      if (signal.aborted) return;
      if (destination === "chart") setChart(data);
      else {
        setRecord(data);
        setChart(null);
        setHistorical(!body);
      }
      if (body) {
        setPage(1);
        history.reload();
      }
    });
    setRetry(() => perform);
    perform();
  }
  const matchingColumns = !record || record.request.version_id === scope.version_id;
  return <div className="space-y-4">
    <Panel title="Analysis configuration" description={`${model.dataset.name} · Version ${model.version.version_number}`}>
      <Configuration {...{ operation, scope, caps, columns }} busy={action.busy}
        onSubmit={body => request(`${base}/execute`, body, "analysis")} />
    </Panel>
    {action.busy && <LoadingState>Working with the local analytical engine…</LoadingState>}
    {action.error && <Panel title="Analysis request failed">
      <div className="space-y-2">
        <ErrorState>{action.error.message}</ErrorState>
        {action.error.details?.fields?.length > 0 && <p className="text-xs text-muted">
          {action.error.details.fields.map(item => item.field.join(".")).join(", ")}
        </p>}
        {retry && <Button onClick={retry}>Retry analytical request</Button>}
      </div>
    </Panel>}
    {record ? <ResultDisplay record={record} history={historical} /> : !action.busy &&
      <Panel title="Results"><EmptyState title="Ready to analyze" description="Run an analysis or reopen a saved result." /></Panel>}
    {matchingColumns && <ChartBuilder key={record?.result.id ?? "new"} {...{ record, caps, columns, scope }} busy={action.busy}
      onSubmit={body => request(`${base}/execute`, body, "chart")} />}
    {chart && <ResultDisplay record={chart} />}
    <History {...{ history, page, setPage }} busy={action.busy}
      open={item => request(apiPath(`${base}/results/${item.id}`, { ...scope, version_id: item.version_id }), undefined, "analysis")} />
  </div>;
}

export default function AnalyticsStudio() {
  const model = useWorkspaceData();
  const capabilities = useResource(`${base}/capabilities`);
  const kpis = useResource(`${base}/kpis`);
  const profile = useResource(model.version ? apiPath(`${model.base}/profile`, model.versionScope) : null);
  const { projectId, dataset, version } = model;
  const scope = { project_id: projectId, dataset_id: dataset?.id, version_id: version?.id };
  const key = [projectId, dataset?.id, version?.id].join(":");
  return <>
    <PageHeading title="Analytics Studio" description="Analyze an imported dataset version and review its calculation evidence." />
    <div className="mt-6 space-y-4">
      <Panel title="Dataset selection">
        <DatasetSelectors model={model} />
        {version && <div className="mt-3 text-xs leading-5 text-muted">
          {dataset.original_filename} · {version.row_count} rows · {version.column_count} columns · {version.storage_format.toUpperCase()} ·
          {version.id === model.activeId ? " Active version" : " Historical version"}
        </div>}
        <ResourceState resource={profile} />
        {profile.data && <details className="mt-3 text-xs">
          <summary className="cursor-pointer font-medium">Columns and semantic roles</summary>
          <div className="mt-2 max-h-64 overflow-auto">
            <PreviewTable caption="Dataset columns" columns={["Column", "Type", "Suggested role", "Effective role"]}
              rows={profile.data.columns.map(column => [column.name, column.logical_type, labelFor(column.suggested_role),
                `${labelFor(column.effective_role)}${column.corrected_role ? " · Corrected" : ""}`])} />
          </div>
        </details>}
        {!dataset && model.projects.data && (!projectId || model.datasets.data) &&
          <EmptyState title="No dataset available" description="Import a dataset before starting analysis." />}
      </Panel>
      <ResourceState resource={capabilities} /><ResourceState resource={kpis} />
      {version && profile.data && capabilities.data && kpis.data &&
        <WorkspaceAnalysis key={key} {...{ model, scope }} profile={profile.data} caps={{ ...capabilities.data, kpis: kpis.data }} />}
    </div>
  </>;
}
