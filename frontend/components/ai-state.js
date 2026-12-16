"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { workspaceRequest } from "@/lib/api/workspace";

const Context = createContext(null);
const root = "/ai";
export const providerNames = { ollama: "Ollama", openai: "OpenAI" };

export function connectionLabel(status, error) {
  if (error) return "Backend unavailable";
  if (!status) return "Checking connection";
  if (status.state === "connected" && status.active_provider) return `${providerNames[status.active_provider]} connected`;
  return ({ disconnected: "Disconnected", configured: "Configured", testing: "Testing…",
    connecting: "Connecting…", degraded: "Degraded", error: "Connection error" })[status.state] ?? "Unknown";
}

export function AiConnectionState({ children }) {
  const [snapshot, setSnapshot] = useState({ status: null, settings: null, error: null });
  const [busy, setBusy] = useState("");
  const operation = useRef(null);
  const polling = useRef(null);
  const mounted = useRef(false);

  const reload = useCallback(async () => {
    if (operation.current || polling.current) return;
    const controller = new AbortController();
    polling.current = controller;
    const options = { signal: controller.signal };
    try {
      const [status, settings] = await Promise.all([
        workspaceRequest(root + "/status", options),
        workspaceRequest(root + "/configuration", options),
      ]);
      if (!controller.signal.aborted && mounted.current) setSnapshot({ status, settings, error: null });
    } catch (error) {
      if (!controller.signal.aborted && mounted.current) setSnapshot({ status: null, settings: null, error });
    } finally {
      if (polling.current === controller) polling.current = null;
    }
  }, []);

  useEffect(() => {
    mounted.current = true;
    const initial = setTimeout(reload, 0);
    const timer = setInterval(reload, 5000);
    window.addEventListener("focus", reload);
    return () => {
      mounted.current = false;
      polling.current?.abort();
      polling.current = null;
      operation.current?.abort();
      clearTimeout(initial);
      clearInterval(timer);
      window.removeEventListener("focus", reload);
    };
  }, [reload]);

  async function run(label, action) {
    if (operation.current) return;
    const controller = new AbortController();
    operation.current = controller;
    polling.current?.abort();
    polling.current = null;
    setBusy(label);
    const request = (path, options = {}) =>
      workspaceRequest(root + path, { ...options, signal: controller.signal });
    try {
      return await action(request);
    } finally {
      operation.current = null;
      if (mounted.current) {
        setBusy("");
        reload();
      }
    }
  }

  return <Context.Provider value={{ ...snapshot, busy, run, reload }}>{children}</Context.Provider>;
}

export function useAiConnection() {
  return useContext(Context);
}
