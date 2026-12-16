"use client";

import { connectionLabel, useAiConnection } from "./ai-state";
import useHealth from "@/hooks/use-health";
import { Card, ErrorState, LoadingState, StatusIndicator } from "./ui";

const serviceStates = {
  ready: [["Online", "ready"], ["Connected", "ready"]],
  "database-error": [["Reachable", "ready"], ["Unavailable", "error"]],
  unreachable: [["Unreachable", "error"], ["Unknown", "neutral"]],
  unknown: [["Unknown", "neutral"], ["Unknown", "neutral"]],
  loading: [["Checking…", "neutral"], ["Checking…", "neutral"]],
};

export default function SystemStatus() {
  const { state, message } = useHealth();
  const [backend, database] = serviceStates[state];
  const { status, error } = useAiConnection();
  const rows = [["Local Backend", ...backend],
    ["AI Provider", connectionLabel(status, error), status?.active_provider ? "ready" : error || status?.problem ? "warning" : "neutral"],
    ["Local Database", ...database]];

  return (
    <Card title="System status" className="min-h-64">
      <div className="px-5 pt-2 pb-4">
        <dl aria-live="polite" aria-atomic="true" className="divide-y divide-outline">
          {rows.map(([label, value, tone]) => (
            <div key={label} className="flex min-h-12 flex-wrap items-center justify-between gap-x-3 gap-y-1 py-2">
              <dt className="text-[13px] font-medium">{label}</dt>
              <dd><StatusIndicator tone={tone}>{value}</StatusIndicator></dd>
            </div>
          ))}
        </dl>
        {state === "loading" && <div className="pt-2"><LoadingState>Checking local services…</LoadingState></div>}
        {message && <div className="pt-2"><ErrorState>{message}</ErrorState></div>}
      </div>
    </Card>
  );
}
