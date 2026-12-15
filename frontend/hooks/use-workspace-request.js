"use client";

import { useEffect, useRef, useState } from "react";
import { workspaceRequest } from "@/lib/api/workspace";

export function useResource(path) {
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    workspaceRequest(path, { signal: controller.signal }).then(data => {
      if (!controller.signal.aborted) setResult({ path, revision, data });
    }, error => {
      if (!controller.signal.aborted) setResult({ path, revision, error });
    });
    return () => controller.abort();
  }, [path, revision]);

  const current = result?.path === path && result?.revision === revision ? result : null;
  return { data: current?.data, error: current?.error, loading: Boolean(path && !current),
    reload: () => setRevision(value => value + 1) };
}

export function useWorkspaceAction() {
  const controller = useRef(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  useEffect(() => () => controller.current?.abort(), []);

  async function run(action) {
    if (controller.current) return;
    const active = new AbortController();
    controller.current = active;
    setBusy(true);
    setError(null);
    try {
      await action(active.signal);
    } catch (failure) {
      if (!active.signal.aborted) setError(failure);
    } finally {
      if (controller.current === active) controller.current = null;
      if (!active.signal.aborted) setBusy(false);
    }
  }

  return { busy, error, run, clearError: () => setError(null) };
}
