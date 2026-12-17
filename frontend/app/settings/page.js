"use client";

import { useState } from "react";
import { useShellControls } from "@/components/shell-controls";
import { AiConfiguration } from "@/components/ai-connection";
import { Button, ErrorState, InputField, PageHeading } from "@/components/ui";
import { PreviewSelect } from "@/components/preview/interaction";
import { Detail, Panel, PreviewTable } from "@/components/preview/primitives";
import { ResourceState } from "@/components/datasets/workspace-controls";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { workspaceRequest } from "@/lib/api/workspace";

const categories = ["General", "AI Configuration", "Local Storage", "Cloud Connections", "Privacy and Security", "About"];
const storageAreas = {
  originals: "Original datasets", processed: "Processed dataset versions", database: "SQLite database",
  reports: "Report files", cache: "Cache", logs: "Application logs",
};
const privacyTopics = {
  processing: "Local processing", providers: "AI providers", authorization: "Cloud authorization",
  credentials: "Credential protection", retention: "Retention", deletion: "Scoped deletion",
};
const integer = new Intl.NumberFormat();
const bytes = value => value == null ? "Unavailable" : `${integer.format(value)} bytes`;

function ActionMessage({ action, message }) {
  return <>{action.error && <ErrorState>{action.error.message}</ErrorState>}
    <p role="status" className="text-sm text-muted">{message}</p></>;
}

function PreferenceForm({ initial }) {
  const [saved, setSaved] = useState(initial.preferences);
  const [draft, setDraft] = useState(initial.preferences);
  const [message, setMessage] = useState("");
  const action = useWorkspaceAction();
  const changed = Object.keys(saved).some(key => saved[key] !== draft[key]);

  function set(key, value) {
    setDraft(previous => ({ ...previous, [key]: value }));
    setMessage("");
    action.clearError();
  }

  function submit(event) {
    event.preventDefault();
    setMessage("");
    action.run(async signal => {
      const result = await workspaceRequest("/settings/preferences", { method: "PATCH", body: draft, signal });
      if (signal.aborted) return;
      setSaved(result.preferences);
      setDraft(result.preferences);
      setMessage("Preferences saved.");
    });
  }

  return <form className="mt-4 space-y-4 border-t border-outline pt-4" onSubmit={submit}>
    <fieldset disabled={action.busy} className="grid gap-4">
      <label className="grid max-w-64 gap-1 text-xs text-muted">Default report export format
        <select value={draft.report_export_format} onChange={event => set("report_export_format", event.target.value)}
          className="rounded-lg border border-outline bg-shell p-2 text-sm text-foreground">
          <option value="html">HTML</option><option value="markdown">Markdown</option><option value="json">JSON</option>
        </select>
      </label>
      <label className="flex gap-2 text-sm"><input type="checkbox" checked={draft.group_report_numbers}
        onChange={event => set("group_report_numbers", event.target.checked)} />Group numbers in report preview and text exports</label>
      <label className="flex gap-2 text-sm"><input type="checkbox" checked={draft.include_objective_in_exports}
        onChange={event => set("include_objective_in_exports", event.target.checked)} />Include the business objective in exports and printing</label>
      <InputField label="Upload limit (bytes)" type="number" value={draft.max_upload_bytes ?? ""} min={1}
        max={initial.upload_ceiling_bytes - 1} step={1} onChange={event => set("max_upload_bytes", event.target.value === "" ? null : event.target.valueAsNumber)}
        description={`Leave blank to use the deployment limit of ${bytes(initial.upload_ceiling_bytes)}.`} />
    </fieldset>
    <ActionMessage action={action} message={message} />
    <Button variant="primary" type="submit" disabled={action.busy || !changed}>Save preferences</Button>
  </form>;
}

function General({ shell }) {
  const resource = useResource("/settings/preferences");
  return <Panel title="General">
    <div className="max-w-64">
      <PreviewSelect label="Sidebar layout" value={shell.collapsed ? "Collapsed" : "Expanded"} options={["Expanded", "Collapsed"]}
        onChange={value => shell.setCollapsed(value === "Collapsed")} />
    </div>
    <ResourceState resource={resource} />
    {resource.data && <PreferenceForm initial={resource.data} />}
  </Panel>;
}

function LocalStorage() {
  const resource = useResource("/settings/storage");
  const action = useWorkspaceAction();
  const [plan, setPlan] = useState(null);
  const [message, setMessage] = useState("");

  function preview() {
    setMessage("");
    setPlan(null);
    action.run(async signal => {
      const result = await workspaceRequest("/settings/storage/cache/preview", { method: "POST", body: {}, signal });
      if (!signal.aborted) setPlan(result);
    });
  }

  function cleanup() {
    const confirmation_id = plan.confirmation_id;
    setPlan(null);
    action.run(async signal => {
      const result = await workspaceRequest("/settings/storage/cache/cleanup", {
        method: "POST", body: { confirmation_id, confirmed: true }, signal,
      });
      if (signal.aborted) return;
      setMessage(`Removed ${result.deleted_files} cache files (${bytes(result.deleted_bytes)}). Skipped ${result.skipped_files}.`);
      resource.reload();
    });
  }

  return <Panel title="Local Storage">
    <ResourceState resource={resource} />
    {resource.data && <div className="space-y-3">
      <p className="break-all text-sm">Managed storage · {resource.data.location}</p>
      <p className="text-sm">Total managed usage · {bytes(resource.data.total_managed_bytes)}</p>
      <p className="text-sm">Disk free · {bytes(resource.data.disk_free_bytes)} / {bytes(resource.data.disk_capacity_bytes)}</p>
      <PreviewTable caption="Managed storage use" columns={["Area", "Files", "Size", "Status"]}
        rows={Object.entries(resource.data.areas).map(([name, area]) => [storageAreas[name], area.files, bytes(area.bytes),
          area.skipped ? `${area.status} (${area.skipped} skipped)` : area.status])} />
      <p className="text-xs text-muted">Saved report snapshots contribute to SQLite usage. Storage relocation is deferred.</p>
    </div>}
    <div className="mt-4 space-y-3 border-t border-outline pt-4">
      <Button disabled={action.busy} onClick={preview}>Preview cache cleanup</Button>
      {plan && <div className="space-y-2 text-sm">
        <p>{plan.files} eligible files · {bytes(plan.bytes)}. Preview expires in {plan.expires_in_seconds} seconds.</p>
        {plan.files > 0 && <div className="flex gap-2">
          <Button disabled={action.busy} onClick={cleanup}>Confirm cache cleanup</Button>
          <Button disabled={action.busy} onClick={() => setPlan(null)}>Cancel</Button>
        </div>}
      </div>}
      <ActionMessage action={action} message={message} />
    </div>
  </Panel>;
}

function Information({ about = false }) {
  const resource = useResource(about ? "/settings/about" : "/settings/privacy");
  const data = resource.data;
  return <Panel title={about ? "About" : "Privacy and Security"}>
    {about && <p className="mb-2 text-sm text-muted">Version v{process.env.NEXT_PUBLIC_APP_VERSION}</p>}
    <ResourceState resource={resource} />
    {data && (about ? <div className="space-y-3">
      <Detail title={data.name}>{data.platform} · Python {data.python} · SQLite {data.sqlite}</Detail>
      <Detail title={data.brand}>{data.tagline}</Detail>
      <a className="text-sm text-link underline" href={data.website} target="_blank" rel="noopener noreferrer">{data.brand}</a>
    </div> : <div className="space-y-3">
      {Object.entries(privacyTopics).map(([key, title]) => <Detail key={key} title={title}>{data[key]}</Detail>)}
    </div>)}
  </Panel>;
}

export default function Settings() {
  const shell = useShellControls();
  const [category, setCategory] = useState("AI Configuration");

  return (
    <>
      <PageHeading title="Settings" description="Workspace preferences and configuration" />
      <div className="mt-6 grid gap-4 lg:grid-cols-[minmax(0,0.32fr)_minmax(0,1fr)]">
        <Panel title="Settings categories">
          <div role="group" aria-label="Settings categories" className="grid gap-3">
            {categories.map(item => (
              <Button key={item} aria-pressed={category === item} onClick={() => setCategory(item)} className="justify-start bg-shell text-left font-medium aria-pressed:bg-selected aria-pressed:text-link">{item}</Button>
            ))}
          </div>
        </Panel>
        <div className="min-w-0 space-y-4">
          {category === "General" && <General shell={shell} />}
          {category === "AI Configuration" && <Panel id="ai-connection" title="AI Configuration">
            <AiConfiguration />
            <div className="mt-4 flex justify-end"><Button onClick={shell.openConnection}>Open AI Connection panel</Button></div>
          </Panel>}
          {category === "Local Storage" && <LocalStorage />}
          {category === "Cloud Connections" && <Panel title="Cloud Connections">
            <Detail title="Google Drive and Google OAuth">Deferred. Workspace files and saved results are managed locally.</Detail>
          </Panel>}
          {category === "Privacy and Security" && <Information />}
          {category === "About" && <Information key="about" about />}
        </div>
      </div>
    </>
  );
}
