"use client";

import { Button, ErrorState, LoadingState } from "@/components/ui";
import { useResource } from "@/hooks/use-workspace-request";
import { apiPath } from "@/lib/api/workspace";
import { useWorkspaceSelection } from "./workspace-context";

export function SelectField({ label, options, value, onChange, placeholder = "Select…", disabled = false }) {
  return (
    <label className="grid min-w-0 gap-1.5 text-xs font-medium text-muted">
      {label}
      <select value={value ?? ""} onChange={event => onChange(event.target.value)}
        disabled={disabled}
        className="min-h-9 w-full min-w-0 rounded-lg border border-outline bg-shell px-3 text-[13px] text-foreground disabled:text-muted">
        <option value="">{placeholder}</option>
        {options.map(option => <option key={option.id} value={option.id}>{option.name}</option>)}
      </select>
    </label>
  );
}

export function ResourceState({ resource }) {
  if (resource.error) return <div className="space-y-2" role="group" aria-label="Request failure">
    <ErrorState>{resource.error.message}</ErrorState><Button onClick={resource.reload}>Retry</Button>
  </div>;
  if (resource.loading) return <LoadingState />;
  return null;
}

export function useWorkspaceData() {
  const { selection, setSelection } = useWorkspaceSelection();
  const projects = useResource("/projects?page_size=100");
  const projectId = projects.data?.items.find(row => row.id === selection.projectId)?.id ?? projects.data?.items[0]?.id;
  const datasets = useResource(projectId ? apiPath("/datasets", { project_id: projectId, page_size: 100 }) : null);
  const dataset = datasets.data?.items.find(row => row.id === selection.datasetId) ?? datasets.data?.items[0];
  const base = dataset ? `/datasets/${dataset.id}` : null;
  const scope = { project_id: projectId };
  const versions = useResource(base ? apiPath(`${base}/versions`, scope) : null);
  const active = useResource(base ? apiPath(`${base}/active-version`, scope) : null);
  const activeId = active.data?.id ?? dataset?.active_version_id;
  const version = versions.data?.find(row => row.id === selection.versionId)
    ?? versions.data?.find(row => row.id === activeId);
  const versionScope = { ...scope, version_id: version?.id };
  return { projects, datasets, dataset, projectId, base, scope, versionScope, version, versions, active, activeId, setSelection };
}

export function DatasetSelectors({ model, disabled = false }) {
  const { projects, datasets, dataset, projectId, version, versions, active, activeId, setSelection } = model;
  return (
    <>
      <div className="grid gap-4 sm:grid-cols-3">
        <SelectField label="Project" value={projectId} options={projects.data?.items ?? []} disabled={disabled}
          onChange={id => setSelection({ projectId: id })} />
        <SelectField label="Dataset" value={dataset?.id} options={datasets.data?.items ?? []} disabled={disabled}
          onChange={id => setSelection({ projectId, datasetId: id })} />
        <SelectField label="Dataset version" value={version?.id} disabled={disabled}
          options={(versions.data ?? []).map(item => ({ id: item.id, name: `Version ${item.version_number}${item.id === activeId ? " · Active" : ""}` }))}
          onChange={id => setSelection({ projectId, datasetId: dataset.id, versionId: id })} />
      </div>
      {[projects, datasets, versions, active].map((resource, index) => <ResourceState key={index} resource={resource} />)}
    </>
  );
}
