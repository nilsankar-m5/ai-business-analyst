"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Database } from "lucide-react";
import { Button, EmptyState, ErrorState, InputField, LoadingState, PageHeading, StatusIndicator } from "@/components/ui";
import { Detail, Panel, PreviewTable } from "@/components/preview/primitives";
import { DatasetSelectors, ResourceState, SelectField, useWorkspaceData } from "@/components/datasets/workspace-controls";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { apiPath, workspaceRequest } from "@/lib/api/workspace";

const pageSize = 5;
const initial = { search: "", filter_column: "", filter_value: "", sort_column: "", sort_direction: "asc" };
const display = value => value === null ? "—" : String(value);

function Records({ model, columns }) {
  const [draft, setDraft] = useState(initial);
  const [query, setQuery] = useState(initial);
  const [page, setPage] = useState(1);
  const options = columns.map(name => ({ id: name, name }));
  const records = useResource(apiPath(`${model.base}/preview`, {
    ...model.versionScope, page, page_size: pageSize, search: query.search,
    filter_column: query.filter_column || undefined,
    filter_value: query.filter_column ? query.filter_value : undefined,
    sort_column: query.sort_column || undefined, sort_direction: query.sort_direction,
  }));
  const total = records.data?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / pageSize));

  function edit(field, value) {
    setDraft(current => ({ ...current, [field]: value }));
  }

  return <Panel title="Records" className="min-h-[435px]">
    <form onSubmit={event => { event.preventDefault(); setQuery(draft); setPage(1); }} className="mb-5 space-y-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <InputField label="Search records" type="search" maxLength={160} value={draft.search} onChange={event => edit("search", event.target.value)} />
        <SelectField label="Filter column" options={options} value={draft.filter_column} placeholder="All records" onChange={value => edit("filter_column", value)} />
        <InputField label="Exact filter value" disabled={!draft.filter_column} value={draft.filter_value}
          maxLength={160} placeholder="Blank selects missing values" onChange={event => edit("filter_value", event.target.value)} />
        <SelectField label="Sort column" options={options} value={draft.sort_column} placeholder="Source order" onChange={value => edit("sort_column", value)} />
      </div>
      <div className="flex flex-wrap items-end gap-3">
        <SelectField label="Sort direction" options={[{ id: "asc", name: "Ascending" }, { id: "desc", name: "Descending" }]}
          value={draft.sort_direction} onChange={value => edit("sort_direction", value || "asc")} />
        <Button type="submit" variant="primary">Apply filters</Button>
        <Button onClick={() => { setDraft(initial); setQuery(initial); setPage(1); }}>Clear filters</Button>
      </div>
    </form>
    <ResourceState resource={records} />
    {records.data && <>
      <PreviewTable caption="Dataset records" columns={records.data.columns} rows={records.data.rows.map(row => row.map(display))} />
      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 text-xs text-muted">
        <p role="status">{total} matching records · Page {page} of {pages}</p>
        <div className="flex gap-2">
          <Button disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
          <Button disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</Button>
        </div>
      </div>
    </>}
  </Panel>;
}

function ColumnProfile({ model, profile }) {
  const [column, setColumn] = useState("");
  const [role, setRole] = useState("");
  const [notice, setNotice] = useState("");
  const action = useWorkspaceAction();
  const configuration = useResource("/datasets/clean/options");
  const selected = profile.data?.columns.find(item => item.name === column) ?? profile.data?.columns[0];

  function saveRole() {
    action.run(async signal => {
      await workspaceRequest(`${model.base}/columns/role`, { method: "PATCH", signal,
        body: { ...model.versionScope, column: selected.name, role: role || null } });
      if (!signal.aborted) { setNotice("Semantic role updated."); profile.reload(); }
    });
  }

  return <Panel title="Column profile">
    <ResourceState resource={profile} />
    <ResourceState resource={configuration} />
    {selected && <div className="space-y-4">
      <SelectField label="Selected column" value={selected.name} disabled={action.busy}
        options={profile.data.columns.map(item => ({ id: item.name, name: item.name }))}
        onChange={value => { setColumn(value); setRole(""); setNotice(""); }} />
      <Detail title={`Type · ${selected.logical_type} (${selected.physical_type})`}>
        Suggested role: {selected.suggested_role}. Effective role: {selected.effective_role}.
      </Detail>
      <PreviewTable caption="Column statistics" columns={["Statistic", "Value"]} rows={[
        ["Non-missing", selected.non_null_count], ["Missing", selected.missing_count], ["Unique", display(selected.unique_count)],
        ...(selected.numeric_statistics ? ["minimum", "maximum", "mean", "median"].map(name => [name, display(selected.numeric_statistics[name])]) : []),
        ...(selected.date_range ? [["Earliest", selected.date_range.minimum], ["Latest", selected.date_range.maximum]] : []),
      ]} />
      {selected.most_frequent_values.length > 0 && <PreviewTable caption="Most frequent values" columns={["Value", "Count"]}
        rows={selected.most_frequent_values.map(item => [display(item.value), item.count])} />}
      <SelectField label="Semantic role correction" placeholder="Use suggested role" value={role} disabled={action.busy}
        options={(configuration.data?.roles ?? []).map(item => ({ id: item, name: item }))}
        onChange={setRole} />
      <Button variant="primary" disabled={action.busy || !configuration.data} onClick={saveRole}>Save role</Button>
      {action.error && <ErrorState>{action.error.message}</ErrorState>}
      {notice && <p role="status" className="text-xs text-success">{notice}</p>}
    </div>}
  </Panel>;
}

function Explorer() {
  const model = useWorkspaceData();
  const query = useSearchParams();
  const action = useWorkspaceAction();
  const versionKey = model.version?.id;
  const profile = useResource(versionKey ? apiPath(`${model.base}/profile`, model.versionScope) : null);
  function activate() {
    action.run(async signal => {
      await workspaceRequest(`${model.base}/active-version`, { method: "PATCH", signal, body: model.versionScope });
      if (!signal.aborted) model.active.reload();
    });
  }
  return <>
    <PageHeading title="Data Explorer" description="Browse a stored dataset version and review its column profiles." />
    {query.get("imported") === "1" && model.dataset && <p role="status" className="mt-4 text-[13px] text-success">Dataset imported successfully.</p>}
    <div className="mt-6 space-y-4">
      <Panel title="Dataset">
        <DatasetSelectors model={model} disabled={action.busy} />
        {model.version && <div className="mt-4 flex flex-wrap items-center gap-3 text-[13px] text-muted">
          <span>{model.dataset.original_filename} · {model.version.row_count} rows · {model.version.column_count} columns{model.dataset.worksheet && ` · ${model.dataset.worksheet}`}</span>
          <StatusIndicator tone={versionKey === model.activeId ? "ready" : "neutral"}>{versionKey === model.activeId ? "Active version" : "Historical version"}</StatusIndicator>
          <Button disabled={action.busy || versionKey === model.activeId} onClick={activate}>Set active version</Button>
          <Button href="/data-quality" variant="primary" className="lg:ml-auto">Continue to Data Quality</Button>
        </div>}
        {action.error && <ErrorState>{action.error.message}</ErrorState>}
      </Panel>
      {model.version ? <div className="grid gap-4 lg:grid-cols-[minmax(0,1.9fr)_minmax(0,1fr)]">
        <Records key={"records-" + versionKey} model={model} columns={profile.data?.columns.map(item => item.name) ?? []} />
        <ColumnProfile key={"profile-" + versionKey} model={model} profile={profile} />
      </div> : !model.projects.loading && !model.datasets.loading && !model.versions.loading &&
        <Panel title="Records"><EmptyState icon={Database} title="No dataset available" description="Import a dataset to browse its records." /></Panel>}
    </div>
  </>;
}

export default function DataExplorer() {
  return <Suspense fallback={<LoadingState>Loading Data Explorer…</LoadingState>}><Explorer /></Suspense>;
}
