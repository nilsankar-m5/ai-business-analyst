"use client";

import { useEffect, useId, useRef, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { Plug, X } from "lucide-react";
import { Button, IconTile, InputField, StatusIndicator } from "./ui";
import { motionTransition } from "@/lib/motion-config";

export const providers = ["Ollama", "OpenAI"];

export function ProviderFields({ provider, endpoint, onEndpointChange }) {
  return provider === "Ollama" ? (
    <InputField
      label="Ollama endpoint"
      type="url"
      value={endpoint}
      onChange={event => onEndpointChange(event.target.value)}
      description="Local server address for the configuration preview."
    />
  ) : (
    <InputField
      label="OpenAI API key"
      type="password"
      autoComplete="off"
      spellCheck={false}
      placeholder="••••••••••••"
      description="Use dummy text for review. The field clears when you switch providers or close the panel."
    />
  );
}

export default function AiConnection({ initialProvider, onClose }) {
  const id = useId();
  const dialog = useRef(null);
  const [provider, setProvider] = useState(initialProvider);
  const [endpoint, setEndpoint] = useState("http://localhost:11434");
  const reduced = useReducedMotion();

  useEffect(() => {
    const element = dialog.current;
    if (!element.open) element.showModal();
  }, []);

  return (
    <motion.dialog
      ref={dialog}
      id="ai-connection-panel"
      aria-labelledby={`${id}-title`}
      aria-describedby={`${id}-availability`}
      onClose={onClose}
      initial={{ x: reduced ? 0 : -40, opacity: reduced ? 1 : 0 }}
      animate={{ x: 0, opacity: 1 }}
      transition={motionTransition("connection", reduced)}
      className="fixed inset-y-0 left-0 m-auto ml-3 max-h-[calc(100dvh-1.5rem)] w-[min(calc(100vw-1.5rem),30rem)] max-w-none overflow-y-auto rounded-[10px] border border-outline bg-panel p-0 text-foreground backdrop:bg-background/70 sm:ml-20 lg:ml-[calc(var(--sidebar-width)+1rem)]"
    >
      <div className="space-y-5 p-5">
        <header className="flex items-start gap-3">
          <IconTile icon={Plug} className="size-9" />
          <div className="min-w-0 flex-1">
            <h2 id={`${id}-title`} className="text-lg leading-6 font-semibold">AI Connection</h2>
            <StatusIndicator tone="warning">Provider setup unavailable</StatusIndicator>
          </div>
          <Button variant="icon" aria-label="Close AI Connection" autoFocus onClick={() => dialog.current.close()}>
            <X size={16} aria-hidden="true" />
          </Button>
        </header>

        <fieldset>
          <legend className="mb-2 text-xs font-medium text-muted">Provider</legend>
          <div className="grid grid-cols-2 gap-3">
            {providers.map(value => (
              <label key={value} className="cursor-pointer rounded-lg border border-outline bg-shell px-2 py-2.5 text-center text-[13px] font-semibold transition-colors motion-reduce:transition-none has-checked:border-link has-checked:bg-selected has-focus-visible:outline-2 has-focus-visible:outline-link hover:bg-selected">
                <input className="sr-only" type="radio" name={`${id}-provider`} checked={provider === value} onChange={() => setProvider(value)} />
                {value}
              </label>
            ))}
          </div>
        </fieldset>

        <ProviderFields key={provider} provider={provider} endpoint={endpoint} onEndpointChange={setEndpoint} />

        <div className="grid grid-cols-1 gap-3 min-[360px]:grid-cols-2">
          <Button disabled>Test Connection</Button>
          <Button variant="primary" disabled>Save Configuration</Button>
          <Button disabled>Connect</Button>
          <Button disabled>Disconnect</Button>
        </div>
        <p id={`${id}-availability`} className="text-xs leading-[18px] text-muted">
          Connection actions and automatic model discovery require the M9 provider integration.
        </p>
      </div>
    </motion.dialog>
  );
}
