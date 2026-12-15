"use client";

import { createContext, useContext, useSyncExternalStore } from "react";

const KEY = "aba.dataset-selection";
const EVENT = "aba:dataset-selection";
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

export function WorkspaceSelection({ children }) {
  const selected = useSyncExternalStore(subscribe, getSelection, () => "");
  return <WorkspaceContext.Provider value={{ selection: parseSelection(selected), setSelection }}>
    {children}
  </WorkspaceContext.Provider>;
}

export function useWorkspaceSelection() {
  return useContext(WorkspaceContext);
}
