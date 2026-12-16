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

## M10.1 agent contracts and execution state

The M10.1 foundation in `backend/ai/agent` contains two modules. `contracts.py` defines user input, trusted execution context, read-only tool declarations, tool proposals and results, evidence references, terminal responses and normalized errors. `state.py` defines immutable run snapshots, counters, budgets, transitions and sequenced UTC events. These foundational modules do not invoke providers or analytical services.

Application code must resolve the project, dataset, immutable dataset version, optional conversation, provider and model before creating an execution context. It must assign a request ID and establish cloud authorization outside model input. A model-supplied tool proposal carries only a call ID, name and bounded JSON arguments. The application must keep the trusted scope separate when dispatching to the allowlisted executor. Tool-specific argument validation, read-only dispatch and evidence retrieval belong to that executor. Neither arbitrary Python or shell execution nor unrestricted filesystem access is an agent capability.

| Phase | Valid next phases during normal execution |
| --- | --- |
| Pending | Preparing context |
| Preparing context | Requesting model |
| Requesting model | Executing tool or validating response |
| Executing tool | Processing evidence |
| Processing evidence | Requesting model or validating response |
| Validating response | Requesting model for correction, or completed |

Any nonterminal phase may record failure, a limit outcome or cancellation. Terminal snapshots reject transitions and counter updates. Failure and limit outcomes carry normalized diagnostics with fixed messages. Cancellation records a state only. Every accepted transition increments the event sequence and snapshots current counters.

Initial configurable defaults are five model rounds, ten tool calls, one transient retry and 180 seconds overall. Counters increase monotonically and remaining budget saturates at zero. M10.1 represents over-limit observations without triggering termination. The future orchestrator owns elapsed time measurement and enforcement.

Evidence references derive from existing analytical results. Their result association, scope IDs and SHA-256 are checked structurally. Completed responses require an answer and scoped evidence or a declared evidence shortfall. Syntactic and scope checks do not verify that a factual claim follows from evidence. The future evidence validator must resolve references, verify integrity and validate claims before approved publication.

## M10.2 analytical tool registry and executor

`tool_registry.py` registers ten read-only operations through the existing provider tool schema. Each declaration supplies its name, purpose, argument model, required inputs, operation and result contract. Argument models reuse M8 request fields and constraints. M7 profiling and quality requests support the same typed filters. The registry omits project, dataset and version fields from model-facing arguments. Chart sources accept only compatible source operations and inherit scope and filters from their outer request.

| Registered tool | Existing capability |
| --- | --- |
| `profile_dataset` | M7 dataset profile |
| `assess_data_quality` | M7 quality rules |
| `descriptive_statistics` | M8 descriptive analytics |
| `business_kpi` | M8 KPI registry |
| `historical_trend` | M8 UTC trend analysis |
| `period_comparison` | M8 period comparison |
| `correlation` | M8 pairwise correlation |
| `group_comparison` | M8 grouped aggregates and KPIs |
| `outlier_detection` | M8 potential outlier detection |
| `chart_data` | M8 chart data |

`ToolExecutor.execute(context, call)` validates the allowlisted tool and its arguments before accessing the dataset. It binds trusted project, dataset and version IDs for each request and uses existing storage checks, analytical limits and deterministic services. Invalid scope, limits, and unavailable evidence become fixed diagnostic messages. Dataset text and tool arguments remain data. There are no tool paths for Python, shell, arbitrary SQL or dataset writes.

The executor records analytical evidence snapshots under the original version. It returns inline calculation data up to 32,000 UTF-8 bytes or a structured summary and evidence reference when data is larger. The caller can retrieve a saved result using `get_evidence(context, reference)`, which checks scope, result/evidence IDs and the integrity reference. A full artifact above the existing 2,000,000-byte snapshot cap returns an explicit limitation with no reference. Agent snapshots are marked separately from the Analytics Studio history. The executor neither selects tools autonomously nor verifies claims against evidence.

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

## Implemented orchestration in M10.3 and M10.4

The diagram above describes the full target. The in-process service pins the connected provider and model, prepares version-scoped context, and drives the existing lifecycle and analytical executor. OpenAI Responses uses call IDs on tool outputs. Ollama chat uses the tool name and preserves a call ID when supplied. Models with verified structured-output support can use a validated tool-or-answer envelope if native calling is unavailable. The service offers up to three registered tools based on question relevance and available context. [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling) · [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling)

Defaults are five generation rounds, ten tool attempts, one transient retry and a 180-second monotonic deadline. Each generation invocation consumes a round, including a retry. Each inspected proposal consumes a tool attempt, including unknown, invalid and repeated calls. Only an explicit retryable rate-limit rejection qualifies for automatic retry. Provider timeouts stay within the remaining deadline and adapter request limit. Cooperative cancellation stops local scheduling and discards late output. Synchronous calculations and upstream inference have no confirmed hard cancellation.

The run returns lifecycle transitions, ordered activity, token estimates, reported usage and scoped evidence references. The answer is an unvalidated candidate. SSE and final claim validation remain future milestones.

## Persistent runs and PTO in M10.5 and M10.6

Conversation-scoped requests can persist through `ConversationMemory`. The orchestrator loads bounded memory before context fitting and writes candidate outcomes with evidence references. The original analytical executor and provider pin remain active. Standalone requests keep the existing stateless path.

A provider-reported output limit can trigger up to two automatic PTO requests. Each uses the same model, execution deadline, model-round and tool-attempt budgets, and retry counter. Each passes through the current cloud authorization gate. Provider interruptions, unknown finish reasons and context overflow can create deferred checkpoints. They do not trigger an automatic generation. Explicit resume of a deferred checkpoint requires a fresh, authorized execution ID, the same provider, model and immutable scope, verified evidence, and an atomic claim. Healthy completion stores a candidate for later validation.

## Evidence validation in M10.7

The default agent run validates its answer before publication. The model proposes a structured claim envelope. Tool outputs include scoped metric keys, and the validator rebuilds those metrics from saved analytical snapshots. The output uses typed validated sections with evidence and validation findings. Unchecked candidate text is retained only as private candidate memory when a conversation exists.

One corrective generation may run when factual evidence exists and the original budgets permit another request. It receives the question, typed findings and a bounded set of eligible metrics. It keeps the provider and model pin, cloud authorization, deadline, token policy and round counter. It cannot dispatch tools or retry. If correction fails, the service returns the already verified sections with a limitation, or an insufficient-evidence result. The explicit candidate-only path remains available for internal orchestration diagnostics.

## Agent HTTP integration in M10.8

The Flask blueprint shares the existing managed AI connection with the connection panel. Admission resolves the conversation and selected dataset version and pins the active provider and model. It permits one analytical execution at a time in the local process and supplies a bounded replay of progress activity. A terminal progress event follows result persistence. The UI retrieves validated findings from a separate endpoint. Raw reasoning, candidate answers and partial claim fragments remain outside the stream.

The Agent API reserves up to 1,024 output tokens per request, subject to the existing context and output caps. It narrows tool offers to relevant schemas and avoids replaying identical calculation snapshots from conversation memory. For Ollama models that advertise thinking, it requests concise generation with `think: false`. Existing model selection preferences and overall round, tool and time limits remain in effect. [Ollama thinking controls](https://docs.ollama.com/capabilities/thinking).

## Evidence-only interpretation in M11.1–M11.2

BI submits at most five selected scoped evidence references to the existing orchestrator. The evidence-only run omits dataset profiling and conversation history from model context, offers no analytical tools, and uses the same pinned connection, token policy and factual validator. It allows up to two model requests, zero tool attempts and a 45-second overall deadline. Cloud permission must be present in the trusted execution context. If approved interpretation sections cannot be generated and verified, the complete deterministic result remains available with a limitation.
