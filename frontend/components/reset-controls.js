"use client";

import { useEffect, useRef, useState } from "react";
import { Button, ErrorState, InputField } from "@/components/ui";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { workspaceRequest } from "@/lib/api/workspace";
import { refreshAfterReset } from "@/components/datasets/workspace-context";

const operations = { workspace: "Reset Workspace", factory: "Factory Reset" };

function ResetDialog({ operation, plan, action, close, execute }) {
  const dialog = useRef(null);
  const [phrase, setPhrase] = useState("");
  useEffect(() => {
    if (!dialog.current.open) dialog.current.showModal();
  }, []);

  return <dialog ref={dialog} aria-labelledby="reset-confirmation-title"
    onCancel={event => { event.preventDefault(); if (!action.busy) close(); }}
    className="fixed inset-0 m-auto max-h-[calc(100dvh-2rem)] w-[min(calc(100vw-2rem),32rem)] space-y-3 overflow-y-auto rounded-xl border border-outline bg-panel p-5 text-foreground backdrop:bg-background/70">
    <h2 id="reset-confirmation-title" className="text-lg font-semibold">{plan.resuming ? "Resume " : ""}{operations[operation]}</h2>
    <p className="text-sm">The following data will be removed.</p>
    <ul className="list-disc space-y-1 pl-5 text-sm">{plan.scope.map(item => <li key={item}>{item}</li>)}</ul>
    <p className="text-sm text-muted">This cannot be undone in the application. Export or back up important data before starting. This confirmation expires in {plan.expires_in_seconds} seconds.</p>
    <form className="space-y-3" onSubmit={event => { event.preventDefault(); if (phrase === "RESET" && !action.busy) execute(phrase); }}>
      <InputField label="Type RESET to confirm" value={phrase} onChange={event => setPhrase(event.target.value)}
        disabled={action.busy} autoComplete="off" />
      <div className="flex flex-wrap gap-2">
        <Button autoFocus disabled={action.busy} onClick={close}>Cancel</Button>
        <Button type="submit" disabled={phrase !== "RESET" || action.busy}>{action.busy ? "Reset in progress" : "Confirm reset"}</Button>
      </div>
      {action.error && <ErrorState>{action.error.message}</ErrorState>}
    </form>
  </dialog>;
}

export default function ResetControls() {
  const status = useResource("/settings/reset");
  const preview = useWorkspaceAction();
  const action = useWorkspaceAction();
  const [confirmation, setConfirmation] = useState(null);
  const trigger = useRef(null);

  function open(operation) {
    action.clearError();
    preview.run(async signal => {
      const plan = await workspaceRequest("/settings/reset/preview", { method: "POST", body: { operation }, signal });
      if (!signal.aborted) setConfirmation({ operation, plan });
    });
  }

  function close() {
    setConfirmation(null);
    window.requestAnimationFrame(() => trigger.current?.focus());
  }

  function execute(phrase) {
    const { operation, plan } = confirmation;
    action.run(async signal => {
      try {
        await workspaceRequest("/settings/reset/execute", {
          method: "POST", body: { operation, phrase, confirmation_id: plan.confirmation_id },
        });
      } catch (error) {
        if (!signal.aborted) status.reload();
        throw error;
      }
      refreshAfterReset();
    });
  }

  return <>
    {status.data?.pending && <p role="status" className="text-sm text-muted">A reset was interrupted. Resume it before using workspace features.</p>}
    {Object.entries(operations).map(([operation, title]) => <div key={operation} className="space-y-2">
      <p className="text-sm text-muted">{operation === "workspace"
        ? "Removes projects, imported copies, processed versions, results and evidence, BI findings, conversations, memory, checkpoints, reports and disposable cache. Keeps preferences and AI configuration and credentials."
        : "Also restores default preferences, disconnects AI, removes managed credentials and clears managed logs. Keeps application files, dependencies, bundled samples, Ollama models, external source files and external exports."}</p>
      <Button disabled={!status.data || status.data.busy || preview.busy || Boolean(confirmation) || (status.data.pending && status.data.pending !== operation)}
        onClick={event => { trigger.current = event.currentTarget; open(operation); }}>{status.data?.pending === operation ? `Resume ${title}` : title}</Button>
    </div>)}
    {status.error && <p className="text-sm text-muted">Workspace and Factory Reset are unavailable.</p>}
    {preview.error && <ErrorState>{preview.error.message}</ErrorState>}
    {confirmation && <ResetDialog {...confirmation} action={action} execute={execute} close={close} />}
  </>;
}
