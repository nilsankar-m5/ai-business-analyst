"use client";

import { useEffect, useId, useRef, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { Plug, X } from "lucide-react";
import { Button, ErrorState, IconTile, InputField, LoadingState, StatusIndicator } from "./ui";
import { motionTransition } from "@/lib/motion-config";
import { useResource } from "@/hooks/use-workspace-request";
import { runDiagnostic } from "@/lib/api/ai-diagnostic";
import { connectionLabel, providerNames, useAiConnection } from "./ai-state";

const defaultEndpoint = "http://localhost:11434";

function ConnectionDetails({ provider, status, credential }) {
  if (status?.provider !== provider && !credential) return null;
  const current = status?.provider === provider ? status : null;
  const selection = current?.selection;
  return (
    <div className="space-y-2 rounded-lg border border-outline bg-shell p-3 text-xs leading-5">
      {current && <>
        <p><span className="font-semibold">Provider availability</span> · {current.reachable === null ? "Unverified" : current.reachable ? "Reachable" : "Unavailable"}</p>
        {provider === "openai" && <p><span className="font-semibold">Authentication</span> · {current.authenticated === null ? "Unverified" : current.authenticated ? "Verified" : "Failed"}</p>}
        {current.reachable && <p><span className="font-semibold">{provider === "ollama" ? "Installed models" : "Accessible models"}</span> · {current.model_count}</p>}
        <p><span className="font-semibold">Inference</span> · {current.inference === "verified" ? "Verified" : "Untested"}</p>
        {current.last_verified_at && <p className="text-muted">Catalogue checked {new Date(current.last_verified_at).toLocaleString()}</p>}
        {current.problem && <ErrorState>{current.problem.message}</ErrorState>}
        {selection && <>
          <p className="break-all"><span className="font-semibold">Automatic model</span> · {selection.selected?.id ?? "No compatible model"}</p>
          <p className="text-muted">{selection.rationale}</p>
          {selection.verified_capabilities.length > 0 && <p className="text-muted">Verified capabilities · {selection.verified_capabilities.map(value => value.replaceAll("_", " ")).join(", ")}</p>}
          {selection.unknown_capabilities.length > 0 && <p className="text-muted">Unknown capabilities · {selection.unknown_capabilities.map(value => value.replaceAll("_", " ")).join(", ")}</p>}
        </>}
      </>}
      {provider === "openai" && credential && <>
        <p><span className="font-semibold">API credential</span> · {({ none: "Not configured", session: "Session only",
          protected: "Windows DPAPI protected", environment: "Environment" })[credential.mode]}</p>
        {credential.warning && <p className="text-warning">{credential.warning}</p>}
      </>}
    </div>
  );
}

function Diagnostics({ provider, status, reload, locked }) {
  const requestRef = useRef(null);
  const [authorizeCloud, setAuthorizeCloud] = useState(false);
  const [running, setRunning] = useState(false);
  const [text, setText] = useState("");
  const [usage, setUsage] = useState(null);
  const [outcome, setOutcome] = useState("");
  const [error, setError] = useState("");
  useEffect(() => () => {
    const active = requestRef.current;
    requestRef.current = null;
    active?.abort();
  }, []);

  async function run(streaming) {
    if (requestRef.current || locked || (provider === "openai" && !authorizeCloud)) return;
    const controller = new AbortController();
    requestRef.current = controller;
    setAuthorizeCloud(false);
    setRunning(true);
    setText("");
    setUsage(null);
    setError("");
    setOutcome("");
    try {
      const result = await runDiagnostic({ streaming, allowCloud: authorizeCloud, signal: controller.signal,
        onEvent(event, packet) {
          if (controller.signal.aborted) return;
          if (event === "delta" && typeof packet.data.text === "string") setText(current => current + packet.data.text);
          if (event === "usage") setUsage(packet.data);
        } });
      if (!controller.signal.aborted) {
        setText(result.response.refusal || result.response.content);
        setUsage(result.response.usage);
        setOutcome(`${result.response.status} · ${result.response.finish_reason.replaceAll("_", " ")}`);
      }
    } catch (failure) {
      if (requestRef.current === controller) {
        if (controller.signal.aborted) setOutcome("Reception stopped. Provider termination is unconfirmed.");
        else setError(failure.message);
      }
    } finally {
      if (requestRef.current === controller) {
        requestRef.current = null;
        setRunning(false);
        reload();
      }
    }
  }
  const disallowed = running || locked || (provider === "openai" && !authorizeCloud)
    || status.state !== "connected";
  return (
    <details className="rounded-lg border border-outline p-3">
      <summary className="cursor-pointer text-sm font-semibold">Diagnostic generation</summary>
      <div className="mt-3 space-y-3">
        <p className="text-xs text-muted">Sends a fixed synthetic prompt asking for the word READY.</p>
        {provider === "openai" && <label className="flex items-start gap-2 text-xs">
          <input type="checkbox" checked={authorizeCloud} disabled={running} onChange={event => setAuthorizeCloud(event.target.checked)} />
          Authorize this OpenAI diagnostic. API usage may incur charges.
        </label>}
        <div className="flex flex-wrap gap-2">
          <Button disabled={disallowed} onClick={() => run(false)}>Run diagnostic</Button>
          <Button disabled={disallowed || status.selection?.selected?.capabilities.streaming !== "supported"} onClick={() => run(true)}>Stream diagnostic</Button>
          {running && <Button onClick={() => requestRef.current?.abort()}>Stop reception</Button>}
        </div>
        {running && <LoadingState>Running diagnostic…</LoadingState>}
        {text && <pre aria-label="Diagnostic output" className="max-h-40 overflow-auto rounded bg-shell p-2 text-xs wrap-anywhere whitespace-pre-wrap">{text}</pre>}
        {usage && <p className="text-xs text-muted">Tokens · {usage.input_tokens ?? "—"} input · {usage.output_tokens ?? "—"} output · {usage.total_tokens ?? "—"} total</p>}
        {outcome && <p role="status" className="text-xs">{outcome}</p>}
        {error && <ErrorState>{error}</ErrorState>}
      </div>
    </details>
  );
}

function ConfigurationForm({ initialProvider, settings, status, busy, run, reload }) {
  const id = useId();
  const [provider, setProvider] = useState(initialProvider ?? settings.provider ?? "ollama");
  const [endpoint, setEndpoint] = useState(settings.ollama.endpoint === "http://127.0.0.1:11434" ? defaultEndpoint : settings.ollama.endpoint);
  const [apiKey, setApiKey] = useState("");
  const [remember, setRemember] = useState(settings.remember_openai);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const credentialResource = useResource(provider === "openai" ? "/ai/credential" : null);
  const sameProvider = status.provider === provider;
  const credential = (sameProvider ? status.credential : null) ?? credentialResource.data;

  function select(value) {
    setProvider(value);
    setApiKey("");
    setError("");
    setNotice("");
  }

  async function invoke(action) {
    setError("");
    setNotice("");
    try {
      await run(action, async request => {
        if (action === "Remove Remembered Credential") {
          await request("/credential", { method: "DELETE" });
          setApiKey("");
          setNotice("OpenAI credential removed.");
          credentialResource.reload();
          return;
        }
        if (action === "Replace Credential") {
          const saved = await request("/credential", { method: "PUT", body: { api_key: apiKey, remember } });
          setApiKey("");
          credentialResource.reload();
          setNotice(saved.warning || "OpenAI credential saved.");
          return;
        }
        const operations = { "Test Connection": "/test", Connect: "/connect", Disconnect: "/disconnect", "Refresh Models": "/models/refresh" };
        if (["Test Connection", "Save Configuration", "Connect"].includes(action)) {
          await request("/configuration", { method: "PUT", body: {
            provider, ...(provider === "ollama" ? { endpoint: endpoint.trim() } : { remember_openai: remember }),
            persist: action === "Save Configuration",
          } });
          if (provider === "openai" && apiKey) {
            const stored = await request("/credential", { method: "PUT", body: { api_key: apiKey, remember } });
            setApiKey("");
            credentialResource.reload();
            if (stored.warning) setNotice(stored.warning);
          }
        }
        if (operations[action]) {
          const result = await request(operations[action], { method: "POST" });
          if (result.problem) setError(result.problem.message);
        } else {
          setNotice("Configuration saved.");
        }
      });
    } catch (failure) {
      setError(failure.message);
    }
  }

  const action = (label, disabled = false, variant) => (
    <Button disabled={Boolean(busy) || disabled} variant={variant} onClick={() => invoke(label)}>{label}</Button>
  );
  return (
    <div className="space-y-4">
      <StatusIndicator tone={status.active_provider === provider ? "ready" : status.problem ? "warning" : "neutral"}>
        {busy === "Test Connection" ? "Testing…" : busy === "Connect" ? "Connecting…" : sameProvider ? connectionLabel(status) : "Provider draft"}
      </StatusIndicator>
      <fieldset disabled={Boolean(busy)}>
        <legend className="mb-2 text-xs font-medium text-muted">Provider</legend>
        <div className="grid grid-cols-2 gap-3">
          {Object.entries(providerNames).map(([value, name]) => (
            <label key={value} className="cursor-pointer rounded-lg border border-outline bg-shell px-2 py-2.5 text-center text-[13px] font-semibold transition-colors motion-reduce:transition-none has-checked:border-link has-checked:bg-selected has-focus-visible:outline-2 has-focus-visible:outline-link hover:bg-selected">
              <input className="sr-only" type="radio" name={`${id}-provider`} checked={provider === value} onChange={() => select(value)} />
              {name}
            </label>
          ))}
        </div>
      </fieldset>
      {provider === "ollama" ? <InputField label="Ollama endpoint" type="url" disabled={Boolean(busy)} value={endpoint}
        onChange={event => setEndpoint(event.target.value)} maxLength={256} description="Local inference through a loopback server." /> : <>
        <InputField label="OpenAI API key" type="password" autoComplete="off" spellCheck={false}
          disabled={Boolean(busy)} maxLength={1024} value={apiKey} placeholder="••••••••••••"
          onChange={event => setApiKey(event.target.value)} description="Cloud inference may incur charges. Connecting does not authorize business-data transmission." />
        <label className="flex items-start gap-2 text-xs font-medium">
          <input type="checkbox" checked={remember} disabled={Boolean(busy)} onChange={event => setRemember(event.target.checked)} />
          Remember API Key
        </label>
        <p className="text-xs text-muted">Windows DPAPI protects remembered credentials for the current Windows user. Session-only keys require re-entry after a backend restart.</p>
        <div className="flex flex-wrap gap-2">
          {action("Replace Credential", !apiKey)}
          {action("Remove Remembered Credential", !credential?.configured && !credential?.warning)}
        </div>
      </>}
      <ConnectionDetails provider={provider} status={status} credential={credential} />
      <div className="grid grid-cols-1 gap-2 min-[360px]:grid-cols-2">
        {action("Test Connection", provider === "ollama" && !endpoint.trim())}
        {action("Save Configuration", provider === "ollama" && !endpoint.trim(), "primary")}
        {action("Connect", provider === "ollama" && !endpoint.trim())}
        {action("Disconnect", !sameProvider || !["connected", "degraded", "error"].includes(status.state))}
        {action("Refresh Models", !sameProvider)}
      </div>
      {busy && <LoadingState>{busy} in progress…</LoadingState>}
      {error && error !== status.problem?.message && <ErrorState>{error}</ErrorState>}
      {notice && <p role="status" className="text-xs text-muted">{notice}</p>}
      {sameProvider && status.selection?.selected && <Diagnostics
        key={status.selection?.selected?.id} {...{ provider, status, reload }} locked={Boolean(busy)} />}
    </div>
  );
}

export function AiConfiguration({ initialProvider }) {
  const state = useAiConnection();
  if (state.error) return <div className="space-y-2">
    <ErrorState>{state.error.message}</ErrorState><Button onClick={state.reload}>Retry connection status</Button>
  </div>;
  if (!state.settings || !state.status) return <LoadingState>Loading AI connection…</LoadingState>;
  return <ConfigurationForm {...state} initialProvider={initialProvider} />;
}

export default function AiConnection({ onClose }) {
  const id = useId();
  const dialog = useRef(null);
  const reduced = useReducedMotion();
  useEffect(() => {
    const element = dialog.current;
    if (!element.open) element.showModal();
  }, []);
  return (
    <motion.dialog ref={dialog} id="ai-connection-panel" aria-labelledby={`${id}-title`} onClose={onClose}
      initial={{ x: reduced ? 0 : -40, opacity: reduced ? 1 : 0 }} animate={{ x: 0, opacity: 1 }}
      transition={motionTransition("connection", reduced)}
      className="fixed inset-y-0 left-0 m-auto ml-3 max-h-[calc(100dvh-1.5rem)] w-[min(calc(100vw-1.5rem),30rem)] max-w-none overflow-y-auto rounded-[10px] border border-outline bg-panel p-0 text-foreground backdrop:bg-background/70 sm:ml-20 lg:ml-[calc(var(--sidebar-width)+1rem)]">
      <div className="space-y-5 p-5">
        <header className="flex items-center gap-3">
          <IconTile icon={Plug} className="size-9" />
          <h2 id={`${id}-title`} className="min-w-0 flex-1 text-lg font-semibold">AI Connection</h2>
          <Button variant="icon" aria-label="Close AI Connection" autoFocus onClick={() => dialog.current.close()}>
            <X size={16} aria-hidden="true" />
          </Button>
        </header>
        <AiConfiguration />
      </div>
    </motion.dialog>
  );
}
