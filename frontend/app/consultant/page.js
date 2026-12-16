"use client";

import { useEffect, useRef, useState } from "react";
import { MessageSquareText } from "lucide-react";
import { DatasetSelectors, ResourceState, useWorkspaceData } from "@/components/datasets/workspace-controls";
import { Detail, Panel, PreviewPage } from "@/components/preview/primitives";
import { Badge, Button, EmptyState, ErrorState, InputField } from "@/components/ui";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { watchExecution } from "@/lib/api/agent";
import { apiPath, workspaceRequest } from "@/lib/api/workspace";

const progress = {
  accepted: "Request accepted",
  context_preparing: "Preparing analytical context",
  context_prepared: "Analytical context prepared",
  model_started: "Requesting the connected model",
  tool_requested: "Analytical tool requested",
  tool_started: "Calculating business metrics",
  tool_completed: "Analytical calculation completed",
  tool_failed: "Analytical calculation unavailable",
  evidence_collected: "Supporting evidence collected",
  checkpoint_created: "Continuation checkpoint saved",
  continuation_started: "Continuing the response",
  continuation_deferred: "Continuation deferred",
  continuation_limit_reached: "Continuation limit reached",
  validation_started: "Validating findings",
  correction_started: "Requesting a bounded correction",
  validated_response_available: "Validation completed",
  cancellation_requested: "Stop requested",
  completed: "Execution completed",
  failed: "Execution failed",
  limit_reached: "Execution limit reached",
  cancelled: "Local execution stopped",
};
const labels = { fact: "Validated finding", interpretation: "Interpretation", hypothesis: "Hypothesis", recommendation: "Recommendation" };
const show = value => value == null ? "Unavailable" : typeof value === "object" ? JSON.stringify(value) : String(value);

function Evidence({ path, section, historical }) {
  const [open, setOpen] = useState(false);
  const evidence = useResource(open ? path + "/evidence/" + section.metric_key : null);
  const data = evidence.data;
  const fields = data ? [
    ["Evidence ID", data.reference.evidence_id], ["Dataset version", data.reference.version_id],
    ["Operation", data.operation], ["Metric", data.metric.join(" / ")], ["Calculated value", data.value],
    ["Method", data.method + " · " + data.revision], ["Unit", data.unit], ["Denominator", data.denominator],
    ["Filters", data.filters.length ? data.filters : "None"],
    ["Scope and periods", data.dimensions ?? "Details exceed the display limit"],
  ] : [];
  return <details className="rounded-lg border border-outline p-3 text-xs" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary className="cursor-pointer text-link">{historical ? "Historical supporting evidence" : "Supporting evidence"}</summary>
    <div className="mt-3"><ResourceState resource={evidence} />
      {data && <>
        <dl className="grid gap-2 sm:grid-cols-2">{fields.map(([label, value]) =>
          <div className="min-w-0" key={label}><dt className="text-muted">{label}</dt><dd className="break-all">{show(value)}</dd></div>)}</dl>
        {!!data.warnings.length && <ul className="mt-3 list-disc space-y-1 pl-4">{data.warnings.map((warning, index) =>
          <li key={index}>{warning.message}</li>)}</ul>}
      </>}
    </div>
  </details>;
}

function Result({ path, version, currentVersion, fallback }) {
  const response = useResource(path + "/response");
  const data = response.data;
  return <article className="space-y-3 rounded-[10px] border border-outline bg-shell p-4">
    <ResourceState resource={response} />
    {!data && response.error && fallback && <p className="whitespace-pre-wrap text-sm">{fallback}</p>}
    {data?.sections.map((section, index) =>
      <div key={section.metric_key + index} className="space-y-2">
        <Detail title={labels[section.category]}>{section.text}</Detail>
        <Evidence path={path} section={section} historical={version !== currentVersion} />
      </div>)}
    {data?.status !== "validated" && data && <Detail title="Evidence limitations">
      {data.status === "insufficient_evidence" ? data.answer : "Unsupported claims were withheld."}
    </Detail>}
  </article>;
}

function Conversation({ base, row, workspace, ai, onChange, onDelete }) {
  const path = base + "/" + row.id;
  const messages = useResource(path + "/messages");
  const action = useWorkspaceAction();
  const stopAction = useWorkspaceAction();
  const [older, setOlder] = useState({ items: [], before: null });
  const [draft, setDraft] = useState("");
  const [title, setTitle] = useState(row.title);
  const [editing, setEditing] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [consent, setConsent] = useState(null);
  const [submitted, setSubmitted] = useState(null);
  const [streamState, setStreamState] = useState(null);
  const pendingAdmission = useRef(null);
  const reloadMessages = useRef(messages.reload);
  useEffect(() => { reloadMessages.current = messages.reload; }, [messages.reload]);

  const items = [...older.items, ...(messages.data?.items ?? [])];
  const execution = submitted ?? [...items].reverse().find(item => item.execution_id)?.execution_id;
  const executionPath = execution ? path + "/executions/" + execution : null;
  const status = useResource(executionPath);
  const checkpoint = useResource(status.data?.continuation_required ? executionPath + "/checkpoint" : null);
  const active = status.data?.status === "running" || Boolean(execution && status.loading && !streamState?.terminal);
  const statusReload = useRef(status.reload);
  useEffect(() => { statusReload.current = status.reload; }, [status.reload]);
  const terminalId = ["completed", "failed", "cancelled", "limit_reached", "interrupted"].includes(status.data?.status) ? execution : null;
  const refreshedTerminal = useRef(null);
  useEffect(() => {
    if (terminalId && refreshedTerminal.current !== terminalId) {
      refreshedTerminal.current = terminalId;
      reloadMessages.current();
    }
  }, [terminalId]);
  const watching = status.data?.status === "running" ? execution : null;

  useEffect(() => {
    if (!watching) return;
    const controller = new AbortController();
    watchExecution(path + "/executions/" + watching, watching, controller.signal, (event, packet) => {
      if (controller.signal.aborted) return;
      const terminal = ["completed", "failed", "cancelled", "limit_reached"].includes(event);
      setStreamState({ execution: watching, label: progress[event], terminal,
        tool: packet.data.tool });
      if (terminal) {
        statusReload.current();
        reloadMessages.current();
      }
    }).catch(error => {
      if (!controller.signal.aborted) {
        setStreamState({ execution: watching, error: error.message });
      }
    });
    return () => controller.abort();
  }, [watching, path]);

  const provider = ai.data?.active_provider;
  const model = ai.data?.selection?.selected?.id;
  const providerKey = provider + "/" + model;
  const authorized = provider !== "openai" || consent === providerKey;
  const eligible = Boolean(provider && model && workspace.version && authorized && !active && !action.busy);
  const currentProgress = streamState?.execution === execution ? streamState : null;
  const displayed = new Map(items.map(item => [item.id, item]));
  const published = new Set(items.filter(item => item.status === "validated").map(item => item.execution_id));
  const versionNumber = id => workspace.versions.data?.find(item => item.id === id)?.version_number ?? id;

  function send(resume = false) {
    if (!eligible || (resume ? !checkpoint.data?.resume_available : !draft.trim())) return;
    action.run(async signal => {
      const body = { allow_cloud: provider === "openai" && authorized };
      if (!resume) Object.assign(body, { version_id: workspace.version.id, question: draft.trim() });
      const destination = resume ? executionPath + "/resume" : path + "/executions";
      const signature = JSON.stringify([destination, providerKey, body]);
      if (pendingAdmission.current?.signature !== signature) {
        pendingAdmission.current = { signature, id: crypto.randomUUID() };
      }
      body.request_id = pendingAdmission.current.id;
      const result = await workspaceRequest(destination, {
        method: "POST", body, signal,
      });
      if (signal.aborted) return;
      pendingAdmission.current = null;
      setSubmitted(result.id);
      setConsent(null);
      setStreamState(null);
      if (!resume) setDraft("");
      messages.reload();
    });
  }

  return <Panel title={row.title} description={workspace.dataset.name + " · Selected version " + (workspace.version?.version_number ?? "unavailable")}>
    <div className="mb-4 flex flex-wrap items-center gap-2">
      <Badge>{provider && model ? provider + " · " + model : "AI disconnected"}</Badge>
      <Badge>{workspace.version?.id === workspace.activeId ? "Active dataset version" : "Historical dataset version"}</Badge>
      <Button onClick={ai.reload}>Refresh AI status</Button>
      <Button disabled={active} onClick={() => setEditing(value => !value)}>Edit title</Button>
      <Button disabled={active} onClick={() => setConfirmDelete(value => !value)}>Delete conversation</Button>
    </div>
    {editing && <form className="mb-4 flex items-end gap-2" onSubmit={event => {
      event.preventDefault();
      action.run(async signal => {
        await workspaceRequest(path, { method: "PATCH", body: { title }, signal });
        setEditing(false);
        onChange();
      });
    }}><InputField label="Conversation title" value={title} maxLength={200} onChange={event => setTitle(event.target.value)} />
      <Button type="submit" disabled={!title.trim() || action.busy}>Save title</Button></form>}
    {confirmDelete && <div className="mb-4 flex flex-wrap items-center gap-2" role="group" aria-label="Confirm deletion">
      <p className="text-sm">Delete this conversation and its private messages?</p>
      <Button disabled={active || action.busy} onClick={() => action.run(async signal => {
        await workspaceRequest(path, { method: "DELETE", signal });
        onDelete();
      })}>Confirm deletion</Button>
      <Button onClick={() => setConfirmDelete(false)}>Keep conversation</Button>
    </div>}
    <ResourceState resource={messages} />
    {(older.before ?? (!older.items.length && messages.data?.before)) &&
      <Button className="mb-3" disabled={action.busy} onClick={() => action.run(async signal => {
        const page = await workspaceRequest(apiPath(path + "/messages", { before: older.before ?? messages.data.before }), { signal });
        setOlder({ items: [...page.items, ...older.items], before: page.before });
      })}>Load earlier messages</Button>}
    <div className="space-y-4" aria-label="Conversation messages">
      {!messages.loading && !displayed.size && <EmptyState icon={MessageSquareText} title="No messages" description="Ask a question about the selected dataset version." />}
      {[...displayed.values()].map(item => item.role === "user" ?
        <article key={item.id} className="ml-auto w-fit max-w-full rounded-lg border border-outline bg-selected px-4 py-3 text-[13px]">
          <p className="mb-1 text-xs font-semibold text-link">Question · Version {versionNumber(item.version_id)}</p>
          <p className="whitespace-pre-wrap break-words">{item.content}</p>
        </article> : <Result key={item.id} path={path + "/executions/" + item.execution_id}
          version={item.version_id} currentVersion={workspace.version?.id} fallback={item.content} />)}
      {status.data?.status === "completed" && !published.has(execution) &&
        <Result path={executionPath} version={status.data.version_id} currentVersion={workspace.version?.id} />}
    </div>
    {executionPath && <div className="mt-4 space-y-2 rounded-lg border border-outline p-3 text-xs">
      <p role="status">{currentProgress?.label ?? (status.data?.status === "running" ? "Execution in progress" : status.data?.status?.replaceAll("_", " "))}{currentProgress?.tool ? " · " + currentProgress.tool : ""}</p>
      {currentProgress?.error && <ErrorState>{currentProgress.error}</ErrorState>}
      <ResourceState resource={status} />
      {status.data?.error && <p>Execution ended · {status.data.error.code.replaceAll("_", " ")}. You can ask another question.</p>}
      {status.data?.provider && <p>{status.data.provider} · {status.data.model}</p>}
      {status.data?.counters && <p>{status.data.counters.model_rounds} model requests · {status.data.counters.tool_calls} tool attempts · {status.data.continuations} continuations · {status.data.counters.elapsed_seconds.toFixed(1)} s</p>}
      {status.data?.usage?.input_tokens != null || status.data?.usage?.output_tokens != null ?
        <p>Provider-reported tokens · Input {show(status.data.usage.input_tokens)} · Output {show(status.data.usage.output_tokens)}</p> :
        status.data?.estimated_input_tokens > 0 && <p>Estimated input tokens · {status.data.estimated_input_tokens}</p>}
      <Button onClick={() => { status.reload(); messages.reload(); checkpoint.reload(); }}>Refresh execution</Button>
      {active && <Button disabled={stopAction.busy || status.data?.cancellation_requested || currentProgress?.label === progress.cancellation_requested} onClick={() => stopAction.run(async signal => {
        await workspaceRequest(executionPath + "/cancel", { method: "POST", signal });
        status.reload();
      })}>Stop execution</Button>}
      {checkpoint.data && <p>{checkpoint.data.resume_available ? "Continuation deferred · Resume available" : "Resume unavailable"} · Version {versionNumber(checkpoint.data.version_id)}</p>}
      {checkpoint.data?.resume_available && <Button disabled={!eligible} onClick={() => send(true)}>Continue Response</Button>}
    </div>}
    {(action.error || stopAction.error) && <ErrorState>{(action.error ?? stopAction.error).message}</ErrorState>}
    {provider === "openai" && <label className="mt-4 flex gap-2 text-xs text-muted">
      <input type="checkbox" checked={authorized} onChange={event => setConsent(event.target.checked ? providerKey : null)} />
      Authorize this request to send relevant business data and conversation context to OpenAI.
    </label>}
    <form className="mt-5 flex items-end gap-3" onSubmit={event => { event.preventDefault(); send(); }}>
      <div className="min-w-0 flex-1"><InputField label="Ask a question" maxLength={16000} value={draft}
        onChange={event => setDraft(event.target.value)} placeholder="Ask about your business data…" /></div>
      <Button type="submit" variant="primary" disabled={!eligible || !draft.trim()}>Send</Button>
    </form>
  </Panel>;
}

function Conversations({ workspace }) {
  const base = "/agent/projects/" + workspace.projectId + "/conversations";
  const [offset, setOffset] = useState(0);
  const list = useResource(apiPath(base, { dataset_id: workspace.dataset.id, limit: 20, offset }));
  const ai = useResource("/ai/status");
  const [selection, setSelection] = useState(null);
  const create = useWorkspaceAction();
  const selected = useResource(selection ? base + "/" + selection : null);
  const rows = list.data?.items ?? [];

  return <div className="grid gap-4 lg:grid-cols-[minmax(0,0.33fr)_minmax(0,1fr)]">
    <Panel title="Conversations">
      <Button variant="primary" className="w-full" disabled={create.busy} onClick={() => create.run(async signal => {
        const row = await workspaceRequest(base, { method: "POST", body: { dataset_id: workspace.dataset.id, title: "New conversation" }, signal });
        setSelection(row.id);
        setOffset(0);
        list.reload();
      })}>New conversation</Button>
      <div className="mt-4 space-y-2">
        <ResourceState resource={list} />
        {create.error && <ErrorState>{create.error.message}</ErrorState>}
        {rows.map(row => <button type="button" key={row.id} aria-pressed={selection === row.id} onClick={() => setSelection(row.id)}
          className="w-full rounded-lg border border-outline px-3 py-2 text-left text-[13px] font-semibold hover:bg-shell aria-pressed:bg-selected">{row.title}</button>)}
      </div>
      <div className="mt-3 flex gap-2">
        {offset > 0 && <Button onClick={() => setOffset(value => value - 20)}>Previous</Button>}
        {rows.length === 20 && <Button onClick={() => setOffset(value => value + 20)}>Next</Button>}
      </div>
    </Panel>
    {selected.data ? <Conversation key={selected.data.id} base={base} row={selected.data} workspace={workspace} ai={ai}
      onChange={() => { selected.reload(); list.reload(); }} onDelete={() => { setSelection(null); list.reload(); }} /> :
      <Panel title="Conversation"><ResourceState resource={selected} /><ResourceState resource={ai} />
        {!selected.loading && <EmptyState icon={MessageSquareText} title="No conversation selected" description="Start a conversation or reopen one for this dataset." />}</Panel>}
  </div>;
}

export default function Consultant() {
  const workspace = useWorkspaceData();
  return <PreviewPage title="AI Consultant" description="Ask questions about the selected dataset version and inspect the evidence behind each finding.">
    <Panel title="Workspace context"><DatasetSelectors model={workspace} /></Panel>
    {workspace.dataset && workspace.projectId &&
      <Conversations key={workspace.projectId + "/" + workspace.dataset.id} workspace={workspace} />}
  </PreviewPage>;
}
