import { consumeEvents } from "./sse.mjs";

export async function watchExecution(path, id, signal, onEvent) {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.trim()?.replace(/\/+$/, "");
  if (!base) throw new Error("Configure the local API address.");
  const response = await fetch(base + path + "/events", {
    signal, cache: "no-store", credentials: "omit", headers: { Accept: "text/event-stream" },
  });
  if (!response.ok || !response.headers.get("Content-Type")?.startsWith("text/event-stream")) {
    await response.body?.cancel();
    throw new Error("Live progress is unavailable. Refresh the execution status to recover.");
  }
  await consumeEvents(response.body, onEvent, signal, id);
}
