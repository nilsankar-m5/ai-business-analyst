"use client";

import { createContext, useContext, useEffect, useSyncExternalStore } from "react";

import { workspaceRequest } from "@/lib/api/workspace";

const KEY = "aba.dataset-selection";
const EVENT = "aba:dataset-selection";
const RESET = "aba.workspace-reset";
const WorkspaceContext = createContext(null);
const empty = {};

function subscribe(callback) {
  window.addEventListener(EVENT, callback);
  window.addEventListener("storage", callback);
  return () => {
    window.removeEventListener(EVENT, callback);
    window.removeEventListener("storage", callback);
  };
}

let memorySelection = "";

function getSelection() {
  try {
    return window.localStorage.getItem(KEY) ?? "";
  } catch {
    return memorySelection;
  }
}

function setSelection(selection) {
  const encoded = JSON.stringify(selection);
  memorySelection = encoded;
  try {
    window.localStorage.setItem(KEY, encoded);
  } catch {
    // The current tab still works when browser storage is unavailable.
  }
  window.dispatchEvent(new Event(EVENT));
}

function parseSelection(value) {
  try {
    const selection = JSON.parse(value);
    return Object.fromEntries(["projectId", "datasetId", "versionId"].filter(
      name => typeof selection?.[name] === "string" && /^[a-f0-9]{32}$/.test(selection[name])
    ).map(name => [name, selection[name]]));
  } catch {
    return empty;
  }
}

export function refreshAfterReset() {
  setSelection(empty);
  try {
    window.localStorage.setItem(RESET, window.crypto.randomUUID());
  } catch {
    // Current-tab refresh still clears the entire React workspace.
  }
  window.location.replace("/");
}

export function WorkspaceSelection({ children }) {
  useEffect(() => {
    let revision = null;
    let checking = false;
    const controller = new AbortController();

    async function checkRevision() {
      if (checking || document.hidden) return;
      checking = true;
      try {
        const status = await workspaceRequest("/settings/reset", { signal: controller.signal });
        if (controller.signal.aborted || status.revision == null) return;
        if (revision != null && revision !== status.revision) {
          setSelection(empty);
          window.location.replace("/");
        }
        revision = status.revision;
      } catch {
        // The regular workspace requests already surface API outages.
      } finally {
        checking = false;
      }
    }

    function onStorage(event) {
      if (event.key === RESET) window.location.replace("/");
    }
    function onRestore(event) {
      if (event.persisted) window.location.reload();
    }
    window.addEventListener("storage", onStorage);
    window.addEventListener("pageshow", onRestore);
    window.addEventListener("focus", checkRevision);
    const interval = window.setInterval(checkRevision, 5000);
    checkRevision();
    return () => {
      controller.abort();
      window.clearInterval(interval);
      window.removeEventListener("focus", checkRevision);
      window.removeEventListener("storage", onStorage);
      window.removeEventListener("pageshow", onRestore);
    };
  }, []);
  const selected = useSyncExternalStore(subscribe, getSelection, () => "");
  return <WorkspaceContext.Provider value={{ selection: parseSelection(selected), setSelection }}>
    {children}
  </WorkspaceContext.Provider>;
}

export function useWorkspaceSelection() {
  return useContext(WorkspaceContext);
}
