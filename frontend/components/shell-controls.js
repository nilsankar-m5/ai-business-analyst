"use client";

import { createContext, useContext } from "react";

export const ShellControlsContext = createContext(null);

export function useShellControls() {
  return useContext(ShellControlsContext);
}
