"use client";

import { useState } from "react";
import { ShieldCheck } from "lucide-react";
import { Button, EmptyState, ErrorState, InputField, LoadingState, PageHeading, StatusIndicator } from "@/components/ui";
import { MetricCards, Panel, PreviewTable } from "@/components/preview/primitives";
import { DatasetSelectors, ResourceState, SelectField, useWorkspaceData } from "@/components/datasets/workspace-controls";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { apiPath, workspaceRequest } from "@/lib/api/workspace";

const operationOptions = [
  ["drop_duplicates", "Remove exact duplicate rows"], ["drop_missing", "Remove rows missing a selected column"],
  ["fill_missing", "Fill missing values"], ["impute", "Impute missing values"],
  ["trim", "Trim whitespace"], ["change_case", "Standardize capitalization"],
  ["replace", "Replace a value"], ["convert", "Convert a column type"],
  ["rename", "Rename a column"], ["drop_columns", "Remove a column"],
].map(([id, name]) => ({ id, name }));

function scalar(value) {
  if (value === "") return "";
  try {
    const parsed = JSON.parse(value);
    return parsed === null || ["number", "boolean", "string"].includes(typeof parsed) ? parsed : value;
  } catch {
    return value;
  }
}

function cleaningOperation(kind, column, value, replacement, choice) {
  switch (kind) {
    case "drop_duplicates": return { kind };
    case "drop_missing":
    case "trim":
    case "drop_columns": return { kind, columns: [column] };
    case "fill_missing": return { kind, column, value: scalar(value) };
    case "impute": return { kind, column, method: choice || "mean" };
    case "change_case": return { kind, columns: [column], case: choice || "lower" };
    case "replace": return { kind, column, old: scalar(value), new: scalar(replacement) };
    case "convert": return { kind, column, dtype: choice || "string" };
    case "rename": return { kind, column, new_name: value.trim() };
    default: return null;
  }
}

const choiceOptions = {
  impute: ["mean", "median", "mode"],
  change_case: ["lower", "upper", "title"],
  convert: ["string", "integer", "number", "boolean", "datetime"],
};

function Cleaning({ model, columns, action, onApplied }) {
  const [kind, setKind] = useState("drop_duplicates");
  const [column, setColumn] = useState("");
  const [value, setValue] = useState("");
  const [replacement, setReplacement] = useState("");
  const [choice, setChoice] = useState("");
  const [preview, setPreview] = useState(null);
  const [confirmed, setConfirmed] = useState(false);
  const [activate, setActivate] = useState(false);
  const activeColumn = column || columns[0]?.name;
  const choices = choiceOptions[kind];
  const operation = cleaningOperation(kind, activeColumn, value, replacement, choice);

  function edit(set, next) {
    set(next); setPreview(null); setConfirmed(false); action.clearError();
  }

  function requestPreview() {
    setConfirmed(false);
    setPreview(null);
    action.run(async signal => {
      const result = await workspaceRequest(`${model.base}/clean`, { method: "POST", signal, body: {
        ...model.versionScope, mode: "preview", operations: [operation],
      } });
      if (!signal.aborted) setPreview(result);
    });
  }

  function apply() {
    if (!confirmed || !preview) return;
    action.run(async signal => {
      const created = await workspaceRequest(`${model.base}/clean`, { method: "POST", signal, body: {
        ...model.scope, mode: "confirm", operations: [operation], preview_token: preview.preview_token,
        confirmed: true, activate,
      } });
      if (!signal.aborted) onApplied(created);
    });
  }

  return <Panel title="Review proposed transformation" description="Preview changes before creating a separate version.">
    <div className="space-y-4">
      <SelectField label="Cleaning operation" value={kind} options={operationOptions} disabled={action.busy}
        onChange={value => { setChoice(""); setValue(""); setReplacement(""); edit(setKind, value); }} />
      {kind && kind !== "drop_duplicates" && <SelectField label="Cleaning column" value={activeColumn}
        options={columns.map(item => ({ id: item.name, name: item.name }))} disabled={action.busy}
        onChange={value => edit(setColumn, value)} />}
      {choices && <SelectField label="Operation setting" value={choice || choices[0]} disabled={action.busy}
        options={choices.map(item => ({ id: item, name: item }))} onChange={value => edit(setChoice, value)} />}
      {["fill_missing", "replace", "rename"].includes(kind) && <InputField label={
        kind === "rename" ? "New column name" : kind === "replace" ? "Value to replace" : "Fill value"
      } value={value} disabled={action.busy} onChange={event => edit(setValue, event.target.value)}
        description={kind === "rename" ? undefined : "Numbers and booleans use JSON syntax. Quote them to keep them as text."} />}
      {kind === "replace" && <InputField label="Replacement value" value={replacement}
        disabled={action.busy} onChange={event => edit(setReplacement, event.target.value)} />}
      <Button disabled={action.busy || !operation || (kind !== "drop_duplicates" && !activeColumn) || (kind === "rename" && !value.trim())}
        onClick={requestPreview}>Preview changes</Button>
      {preview && <>
        <StatusIndicator tone="warning">Awaiting approval</StatusIndicator>
        <PreviewTable caption="Transformation preview" columns={["Metric", "Before", "After"]}
          rows={[["Rows", preview.before.rows, preview.after.rows],
            ["Missing cells", preview.before.missing_cells, preview.after.missing_cells],
            ["Duplicate rows", preview.before.duplicate_rows, preview.after.duplicate_rows],
            ["Columns", preview.before.columns, preview.after.columns]]} />
        {preview.affected_records.length > 0 && <PreviewTable caption="Affected record sample" columns={["Source row", "Before", "After"]}
          rows={preview.affected_records.map(item => [item.row_position + 1, JSON.stringify(item.before), item.after ? JSON.stringify(item.after) : "Removed"])} />}
        <div className="space-y-2 text-[13px]">
          <label className="flex items-center gap-2"><input type="checkbox" checked={confirmed} disabled={action.busy}
            onChange={event => setConfirmed(event.target.checked)} /> I reviewed these changes</label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={activate} disabled={action.busy}
            onChange={event => setActivate(event.target.checked)} /> Activate the new version</label>
        </div>
        <Button variant="primary" disabled={!confirmed || action.busy} onClick={apply}>Confirm and create copy</Button>
      </>}
      {action.error && <ErrorState>{action.error.message}</ErrorState>}
      {action.busy && <LoadingState>Processing request…</LoadingState>}
      <p className="text-xs text-muted">The protected source and previous versions remain available.</p>
    </div>
  </Panel>;
}

export default function DataQuality() {
  const model = useWorkspaceData();
  const action = useWorkspaceAction();
  const [notice, setNotice] = useState("");
  const versionId = model.version?.id;
  const quality = useResource(versionId ? apiPath(`${model.base}/quality`, model.versionScope) : null);
  const columns = useResource(versionId ? apiPath(`${model.base}/columns`, model.versionScope) : null);
  const issues = quality.data?.issues ?? [];
  const count = code => issues.filter(item => item.code === code).reduce((total, item) => total + item.count, 0);
  function onApplied(version) {
    setNotice(`Version ${version.version_number} created. Showing its quality assessment.`);
    model.setSelection({ projectId: model.projectId, datasetId: model.dataset.id, versionId: version.id });
    model.versions.reload();
    model.active.reload();
  }
  return <>
    <PageHeading title="Data Quality" description="Review confirmed observations and potential issues in the selected version." />
    <div className="mt-6 space-y-4">
      <Panel title="Dataset version"><DatasetSelectors model={model} disabled={action.busy} /></Panel>
      {notice && <p role="status" className="text-[13px] text-success">{notice}</p>}
      {quality.data && <MetricCards className="grid-cols-2 xl:grid-cols-4" metrics={[
        ["Missing cells", count("missing_values"), "Confirmed observations"],
        ["Duplicate records", count("duplicate_rows"), "Repeated exact rows"],
        ["Invalid numeric values", count("invalid_numeric"), "Review flagged columns"],
        ["Potential outliers", count("potential_outlier"), "Review business context"],
      ]} />}
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <Panel id="dataset-evidence" title="Column issues" description="Counts can overlap. Potential findings require review.">
          <ResourceState resource={quality} />
          {!versionId && !model.versions.loading && <EmptyState icon={ShieldCheck} title="No dataset selected" />}
          {quality.data && <PreviewTable caption="Data quality findings" columns={["Column", "Issue", "Count", "Classification", "Severity", "Recommended action"]}
            empty="No issues were flagged for this version." rows={issues.map(issue => [
              issue.columns.join(", ") || "Dataset", issue.code.replaceAll("_", " "), issue.count, issue.classification, issue.severity,
              `${issue.rationale} ${issue.recommended_action}`,
            ])} />}
        </Panel>
        {versionId && <ResourceState resource={columns} />}
        {columns.data && <Cleaning key={versionId} model={model} columns={columns.data} action={action} onApplied={onApplied} />}
      </div>
    </div>
  </>;
}
