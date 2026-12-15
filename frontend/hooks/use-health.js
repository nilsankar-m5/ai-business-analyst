"use client";

import { useEffect, useState } from "react";
import { fetchHealth } from "@/lib/api/health";

export default function useHealth() {
  const [health, setHealth] = useState({ state: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    let timer;

    async function refresh() {
      try {
        const result = await fetchHealth(controller.signal);
        if (controller.signal.aborted) return;
        setHealth(previous =>
          previous.state === result.state && previous.message === result.message ? previous : result
        );
        timer = setTimeout(refresh, 15000);
      } catch (error) {
        if (!controller.signal.aborted) {
          setHealth({ state: "unknown", message: "The health check could not be completed." });
        }
      }
    }

    void refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, []);

  return health;
}
