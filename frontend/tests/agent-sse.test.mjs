import { test } from "node:test";
import assert from "node:assert/strict";
import { consumeEvents } from "../lib/api/sse.mjs";

const event = (kind, sequence, id = "current", fields = {}) =>
  "event: " + kind + "\ndata: " + JSON.stringify({ request_id: id, provider: "ollama", model: "synthetic",
    data: { sequence, ...fields } }) + "\n\n";

function stream(text) {
  const bytes = new TextEncoder().encode(text);
  return new ReadableStream({ start(controller) {
    for (const byte of bytes) controller.enqueue(Uint8Array.of(byte));
    controller.close();
  } });
}

test("agent progress decodes fragmented UTF-8 and stops at a terminal event", async () => {
  const kinds = [];
  await consumeEvents(stream(event("accepted", 1) + ": ping\n\n" +
    event("tool_started", 2, "current", { tool: "métrique" }) + event("completed", 3)),
  (kind, packet) => kinds.push([kind, packet.data.tool]), undefined, "current");
  assert.deepEqual(kinds, [["accepted", undefined], ["tool_started", "métrique"], ["completed", undefined]]);
});

test("agent progress rejects stale execution, sequence, malformed data and content frames", async () => {
  for (const input of [event("accepted", 1, "other"), event("accepted", 2),
    "event: accepted\ndata: [\n\n", event("accepted", 1, "current", { answer: "unchecked" }),
    event("delta", 1, "current", { text: "unchecked" })]) {
    await assert.rejects(consumeEvents(stream(input), () => assert.fail("Unexpected event"), undefined, "current"));
  }
});

test("agent progress distinguishes interrupted reception", async () => {
  await assert.rejects(consumeEvents(stream(event("accepted", 1)), () => {}, undefined, "current"), /terminal/);
});
