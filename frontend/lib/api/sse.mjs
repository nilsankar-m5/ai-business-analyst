const MAX_STREAM_BYTES = 8_000_000;
const MAX_EVENTS = 2056;
const types = new Set(["accepted", "started", "delta", "usage", "completed", "failed"]);
const agentTerminal = new Set(["completed", "failed", "limit_reached", "cancelled"]);
const agentTypes = new Set([...agentTerminal, "accepted", "context_preparing", "context_prepared", "model_started",
  "tool_requested", "tool_started", "tool_completed", "tool_failed", "evidence_collected", "checkpoint_created",
  "continuation_started", "continuation_deferred", "continuation_limit_reached", "validation_started",
  "correction_started", "validated_response_available", "cancellation_requested"]);

export async function consumeEvents(body, onEvent, signal, agentExecution = null) {
  if (!body) throw new Error("The backend returned no diagnostic stream.");
  const reader = body.getReader();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  const stop = () => { reader.cancel().catch(() => {}); };
  signal?.addEventListener("abort", stop, { once: true });
  let buffer = "", event = "", data = [], size = 0, count = 0;
  let requestId, provider, model, sequence = 0, stage = "accepted", terminal = false;

  function frame() {
    if (!event && !data.length) return;
    let packet;
    try {
      packet = JSON.parse(data.join("\n"));
    } catch {
      throw new Error("The backend sent malformed diagnostic stream data.");
    }
    if (!(agentExecution ? agentTypes : types).has(event) || !packet || typeof packet.request_id !== "string" ||
      !["ollama", "openai"].includes(packet.provider) || typeof packet.model !== "string" ||
      !packet.data || typeof packet.data !== "object" || Array.isArray(packet.data) ||
      (requestId && (packet.request_id !== requestId || packet.provider !== provider)) ||
      (agentExecution ? (packet.request_id !== agentExecution || (model && packet.model !== model) ||
        packet.data.sequence !== ++sequence || "text" in packet.data || "answer" in packet.data) :
        ((stage !== "output" && event !== stage && !(stage === "started" && event === "failed")) ||
         (stage === "output" && ["accepted", "started"].includes(event)))) || ++count > MAX_EVENTS) {
      throw new Error("The backend sent an invalid diagnostic stream event.");
    }
    requestId ??= packet.request_id;
    provider ??= packet.provider;
    model ??= packet.model;
    stage = event === "accepted" ? "started" : "output";
    terminal = agentExecution ? agentTerminal.has(event) : ["completed", "failed"].includes(event);
    onEvent(event, packet);
    event = "";
    data = [];
  }

  function readLines(done) {
    while (!terminal) {
      const ending = /\r\n|\n|\r/.exec(buffer);
      if (!ending || (!done && ending[0] === "\r" && ending.index === buffer.length - 1)) return;
      const line = buffer.slice(0, ending.index);
      buffer = buffer.slice(ending.index + ending[0].length);
      if (!line) {
        frame();
        continue;
      }
      if (line.startsWith("event:")) event = line.slice(6).replace(/^ /, "");
      if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
    }
  }

  try {
    while (!terminal) {
      signal?.throwIfAborted();
      const { value, done } = await reader.read();
      signal?.throwIfAborted();
      size += value?.byteLength ?? 0;
      if (size > MAX_STREAM_BYTES) throw new Error("The diagnostic stream exceeded its size limit.");
      try {
        buffer += decoder.decode(value, { stream: !done });
      } catch {
        throw new Error("The diagnostic stream contained invalid UTF-8.");
      }
      readLines(done);
      if (done && !terminal) throw new Error("The diagnostic stream ended before a terminal result.");
    }
  } finally {
    signal?.removeEventListener("abort", stop);
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
