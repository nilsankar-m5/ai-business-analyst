import { ApiError, workspaceRequest } from "./workspace";
import { consumeEvents } from "./sse.mjs";

export async function runDiagnostic({ streaming, allowCloud, signal, onEvent }) {
  const body = { allow_cloud: allowCloud };
  if (!streaming) return workspaceRequest("/ai/diagnostics", { method: "POST", body, signal });
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.trim()?.replace(/\/+$/, "");
  if (!base) throw new ApiError("Configure the local API address.", "API_UNCONFIGURED");
  let response;
  try {
    response = await fetch(base + "/ai/diagnostics/stream", {
      method: "POST", body: JSON.stringify(body), signal, credentials: "omit", cache: "no-store",
      headers: { "Content-Type": "application/json", "X-Local-Action": "1", Accept: "text/event-stream" },
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError("The local backend could not be reached.", "API_UNREACHABLE");
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new ApiError(payload?.error?.message ?? "The diagnostic request failed.", payload?.error?.code);
  }
  if (!response.headers.get("Content-Type")?.startsWith("text/event-stream")) {
    await response.body?.cancel();
    throw new ApiError("The backend returned an unexpected diagnostic response.", "INVALID_STREAM");
  }
  let final;
  await consumeEvents(response.body, (event, packet) => {
    if (event === "failed") throw new ApiError(packet.data.message, packet.data.code);
    if (event === "completed") final = packet;
    onEvent(event, packet);
  }, signal);
  return { request_id: final.request_id, response: final.data };
}
