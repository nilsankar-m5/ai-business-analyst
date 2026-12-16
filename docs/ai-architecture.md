# AI architecture

## Approved provider boundary

The `backend/ai` package provides a Python interface for connection testing, discovery, per-model capability lookup, synchronous text generation, streaming and cleanup. It returns Pydantic models instead of Requests or SDK objects. Connect and discovery checks exercise metadata endpoints only. The backend uses session or protected OpenAI credentials through the connection manager. Flask exposes the connection actions and fixed diagnostics under /api/v1/ai. The sidebar flyout and Settings use these endpoints, while Home and the shell share the live connection indicator. See the [M9 completion evidence](../codex-evidence/03-build/M9.8-task-log.md).

~~~mermaid
flowchart LR
    UI["AI Connection panel"] --> Service["Connection service"]
    Service --> Selector["Capability-aware selector"]
    Selector --> Contract["Provider adapter contract"]
    Contract --> Local["Ollama adapter"]
    Contract -->|Explicit cloud authorization| Cloud["OpenAI adapter"]
~~~

## Implemented provider contracts

`Provider` supports `test_connection()`, `list_models()`, `get_model(model)`, `capabilities(model)`, `generate(request)`, `stream(request)`, and `close()`. Both adapters are context managers. A generation request includes the explicit model, up to 64 system, user or assistant messages, optional temperature, output-token limit, timeout, optional object-root JSON Schema, and up to 16 function definitions. At least one nonblank user message is required. The entire normalized request is capped at 128,000 UTF-8 bytes. Tools are declarations. Returned tool names, identifiers and argument strings are untrusted and have no execution side effects.

Responses include the model, content, status, normalized finish reason, elapsed seconds, token usage, tool requests, and refusal or warnings where available. Missing provider counters remain null. Explicit zero counters are preserved. When Ollama reports both input and output tokens, the adapter adds them for the total. OpenAI totals come from the API. Capabilities explicitly distinguish supported, unsupported and unknown. A context-window declaration from model metadata describes model capacity without inferring the server's actual context budget. Maximum output tokens remain unknown when metadata does not supply them.

The stream yields text or refusal deltas and one terminal response after transport cleanup. Tool requests and usage arrive with the terminal response. An interrupted or malformed stream raises a normalized error instead of returning false completion. A caller that stops reading early should close the generator, for example using `contextlib.closing`. Closing releases the client-side stream and does not guarantee remote cancellation.

### Ollama

Requests uses `GET /api/tags`, `GET /api/version`, `POST /api/show` and `POST /api/chat`. Connection readiness checks at most eight installed entries within a ten-second probe budget when no compatible model has already been identified. Discovery never downloads models. Model metadata reports family, digest where supplied, size class and quantization. Known embedding-only and cloud-backed models are unavailable for local chat. Local chat supports conversation messages, temperature, `num_predict`, native JSON schema formatting and plain function definitions. Ollama has no separate strictness toggle for this adapter. Requests for strict tools or explicitly non-strict structured output are rejected. Native stream frames use newline-delimited JSON. [Chat](https://docs.ollama.com/api/chat) · [Model details](https://docs.ollama.com/api-reference/show-model-details) · [Streaming](https://docs.ollama.com/api/streaming) · [Remote metadata fields](https://github.com/ollama/ollama/blob/main/api/types.go)

### OpenAI

The SDK authenticates through Models API listing and uses the Responses API for generation. Listed models expose documented metadata such as identifier and owner. Inference capabilities remain unknown until a later policy has verified them. The adapter uses the official endpoint, passes `store: false`, and sends optional parameters only when explicitly supplied. The adapter validates the 16-token Responses API minimum and propagates provider incompatibility as a normalized error. Structured output maps to the Responses text format and function requests map to Responses tool definitions. The SDK decodes server-sent events, and the adapter normalizes deltas, terminal status, refusals and usage. [Models list](https://developers.openai.com/api/reference/resources/models/methods/list) · [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Streaming](https://developers.openai.com/api/docs/guides/streaming-responses)

### Limits and errors

Default connect and read timeouts are 3 and 60 seconds. Connect may be configured up to 10 seconds. Read and generation budgets may be configured up to 120 seconds. In-flight IO is bounded by connect/read timeouts. The elapsed generation budget is checked as data is delivered, without assuming a hard remote cancellation deadline. The common output-token cap is 16,384. Ollama caps received response bodies at 2,000,000 bytes. OpenAI checks emitted and normalized content against the same limit after SDK decoding.

Error categories cover access, endpoint configuration, unavailable models, unsupported parameters, invalid requests and responses, resource limits, throttling, billing, connection/read timeouts and stream interruption. Provider bodies and credentials stay out of normalized diagnostic text. Retryability describes potential recovery after an error. Both adapters make zero automatic generation retries. [OpenAI error categories](https://developers.openai.com/api/docs/guides/error-codes)

## Automatic selection and connection management

`backend/ai/model_selection.py` ranks only the explicitly selected provider's catalogue. Every managed request needs conversational text support. Ollama completion alone is insufficient. The adapter examines reported chat renderers, chat templates or role/system formatting. Missing evidence stays unknown and base insertion-only formats cannot qualify as conversational. Additional streaming, structured-output and tool requirements must be marked supported. Explicit minimum context or output limits must be known. Context uses the lower known limit when both a model capacity and a serving limit are available.

Ollama enriches its installed catalogue using up to 24 metadata probes with a shared 12-second budget, and reads actual load state through `/api/ps` when available. Configured compatible preferences take precedence. The default ranks known models at or below 8B, then unknown sizes, then larger models. Within a band it prefers loaded models, smaller reported parameter counts, known Q-series quantization, greater model context, and finally lexicographic model ID. The ranking is a conservative resource policy without a hardware-fit claim. [List running Ollama models](https://docs.ollama.com/api/ps) · [Ollama model metadata](https://docs.ollama.com/api-reference/show-model-details)

OpenAI discovery supplies account availability only. The application-maintained v1 policy qualifies the exact `gpt-5.4-nano` and `gpt-5.4-mini` aliases using their documented Responses compatibility, text and advanced capabilities, and published limits. Both have a 400,000-token context and a 128,000-token model output limit, while the adapter still caps requests at 16,384 output tokens. The default prefers nano based on its lower documented input and output price, without embedding pricing in code or making paid probes. Explicit preferences can reorder compatible models. Unreviewed identifiers and snapshots receive no inferred support. [GPT-5.4 nano](https://developers.openai.com/api/docs/models/gpt-5.4-nano) · [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini)

Selection returns provider, policy revision, requirements, model or unavailable status, capability source, verified and unknown capabilities, reasoning, resource caveats and up to five alternatives. An internal override has to meet the same requirements. No model or provider is substituted during an accepted generation. A refreshed catalogue can replace the selection for later requests and exposes the new model in status.

`backend/ai/connection.py` exposes configure, save, test, connect, refresh, status, credential operations and disconnect. Disconnected, configured, testing, connecting, connected, degraded and error are process-local states. Catalogue verification separates reachability, authentication, eligibility and untested inference. The manager marks a connection inference-verified only after a managed completed response. A lock and operation revision prevent late operations from replacing newer state. Each transport operation closes its own resources. Disconnect or credential changes reject future generations until explicitly connected again. An already accepted generation has a pinned provider, model and credential snapshot and can finish.

The manager requires an explicit per-request authorization flag for OpenAI generation. Saved settings, an environment key or a successful connection check confer no authorization and start no inference. The manager has no access to datasets, evidence or conversation history. An explicit application caller supplies the messages.

## Controlled single-agent execution

~~~mermaid
flowchart TD
    Ask["User question"] --> Context["Build scoped context"]
    Context --> Reason["LLM reasoning"]
    Reason --> Tool["Structured tool request"]
    Tool --> Schema["Pydantic validation and authorization"]
    Schema --> Run["Allowlisted analytical tool"]
    Run --> Evidence["Verified evidence"]
    Evidence -->|Another bounded round if needed| Reason
    Evidence --> Interpret["LLM interpretation"]
    Reason -->|Existing evidence is sufficient| Interpret
    Interpret --> Validate["Validate response and evidence"]
    Validate --> Deliver["Deliver validated result or fallback"]
~~~

- orchestrator.py owns the run state, deadlines, budgets, cancellation and fallback.
- model_selector.py chooses provider-compatible capabilities. context_builder.py builds isolated execution context.
- providers/ normalizes provider protocols. tools/ registers explicitly approved read-only analytical operations. validation/ verifies requests, evidence and final responses.
- Pydantic v2 defines strict argument, evidence and response schemas and generates JSON Schema. Adapt schemas to each provider while retaining canonical runtime validation. Authorize dataset/version through trusted execution context and enforce allowlisted operations. Tools have no arbitrary Python, shell, filesystem or SQL access.

Proposed defaults are five rounds, ten tool calls, one transient retry and a 180-second monotonic deadline per run. Stop identical repeated calls using normalized tool name, scoped dataset/version and arguments. Count all attempts against applicable budgets, including retry and correction. Cancellation stops further scheduling, closes active connections where possible and discards late output. The [API contract](api-specification.md) defines run events. See [context and memory](context-and-memory.md) and [validation](validation-and-security.md).
