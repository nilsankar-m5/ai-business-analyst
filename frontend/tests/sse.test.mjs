import assert from "node:assert/strict";
import test from "node:test";
import { consumeEvents } from "../lib/api/sse.mjs";

const utf8 = new TextEncoder();
function frame(event, data = {}, id = "fixture") {
  return `event: ${event}\r\ndata: ${JSON.stringify({ request_id: id, provider: "ollama", model: "fixture", data })}\r\n\r\n`;
}

function body(chunks) {
  return new ReadableStream({ start(controller) {
    for (const chunk of chunks) controller.enqueue(chunk);
    controller.close();
  } });
}

test("handles mixed byte boundaries, Unicode and several frames per chunk", async () => {
  const bytes = utf8.encode(frame("accepted") + frame("started") + frame("delta", { text: "résumé ✓" }) +
    frame("usage", { total_tokens: 4 }) + frame("completed"));
  const events = [];
  await consumeEvents(body([...bytes.slice(0, -70)].map(byte => Uint8Array.of(byte)).concat(bytes.slice(-70))),
    (type, data) => events.push([type, data]));
  assert.deepEqual(events.map(([type]) => type), ["accepted", "started", "delta", "usage", "completed"]);
  assert.equal(events[2][1].data.text, "résumé ✓");
});

test("handles a terminal error frame and closes reception", async () => {
  let cancelled = false;
  const stream = new ReadableStream({
    start(controller) { controller.enqueue(utf8.encode(frame("accepted") + frame("started") + frame("failed", { code: "read_timeout" }))); },
    cancel() { cancelled = true; },
  });
  await consumeEvents(stream, (type, packet) => {
    if (type === "failed") assert.equal(packet.data.code, "read_timeout");
  });
  assert.equal(cancelled, true);
});

test("rejects incomplete frames and mismatched request identifiers", async () => {
  await assert.rejects(consumeEvents(body([utf8.encode(frame("accepted") + frame("started"))]), () => {}), /before a terminal/);
  await assert.rejects(
    consumeEvents(body([utf8.encode(frame("accepted") + frame("started", {}, "unrelated"))]), () => {}),
    /invalid diagnostic stream event/,
  );
  await assert.rejects(consumeEvents(body([utf8.encode("event: accepted\ndata: {\n\n")]), () => {}), /malformed/);
  await assert.rejects(consumeEvents(body([Uint8Array.of(0xff)]), () => {}), /invalid UTF-8/);
});

test("aborting interrupts a pending read and cancels the stream", async () => {
  let cancelled = false;
  const controller = new AbortController();
  const stream = new ReadableStream({ cancel() { cancelled = true; } });
  const task = consumeEvents(stream, () => {}, controller.signal);
  controller.abort();
  await assert.rejects(task, { name: "AbortError" });
  assert.equal(cancelled, true);
});
