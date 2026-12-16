const MAX_STREAM_BYTES = 8_000_000;
const MAX_EVENTS = 2056;
const types = new Set(["accepted", "started", "delta", "usage", "completed", "failed"]);

export async function consumeEvents(body, onEvent, signal) {
  if (!body) throw new Error("The backend returned no diagnostic stream.");
  const reader = body.getReader();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  const stop = () => { reader.cancel().catch(() => {}); };
  signal?.addEventListener("abort", stop, { once: true });
  let buffer = "", event = "", data = [], size = 0, count = 0;
  let requestId, provider, stage = "accepted", terminal = false;

  function frame() {
    if (!event && !data.length) return;
    let packet;
    try {
      packet = JSON.parse(data.join("\n"));
    } catch {
      throw new Error("The backend sent malformed diagnostic stream data.");
    }
    if (!types.has(event) || !packet || typeof packet.request_id !== "string" ||
      !["ollama", "openai"].includes(packet.provider) || typeof packet.model !== "string" ||
      !packet.data || typeof packet.data !== "object" || Array.isArray(packet.data) ||
      (requestId && (packet.request_id !== requestId || packet.provider !== provider)) ||
      (stage !== "output" && event !== stage && !(stage === "started" && event === "failed")) ||
      (stage === "output" && ["accepted", "started"].includes(event)) || ++count > MAX_EVENTS) {
      throw new Error("The backend sent an invalid diagnostic stream event.");
    }
    requestId ??= packet.request_id;
    provider ??= packet.provider;
    stage = event === "accepted" ? "started" : "output";
    terminal = ["completed", "failed"].includes(event);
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
