# AI architecture

## Approved provider boundary

Implement Ollama through Requests and OpenAI through the OpenAI SDK. Both adapters expose connection testing, discovery, normalized capability lookup, execution, streaming and best-effort cancellation. Normalize provider errors, tool requests, refusals, termination reasons and usage. Keep provider stream chunks internal. Distinguish endpoint or credential health from model readiness in the AI Connection panel. Only the backend handles credentials.

~~~mermaid
flowchart LR
    UI["AI Connection panel"] --> Service["Connection service"]
    Service --> Selector["Capability-aware selector"]
    Selector --> Contract["Provider adapter contract"]
    Contract --> Local["Ollama adapter"]
    Contract -->|Explicit cloud authorization| Cloud["OpenAI adapter"]
~~~

### Proposed automatic selection policy

1. Discover models for the selected provider after a successful connection test. Intersect availability with known or verified capabilities, task requirements, context capacity and configured execution policy. A listing alone is insufficient to qualify a model.
2. Prefer the current qualified active model, then the highest-ranked recommended model for that provider and task. Display the active model and its mode. For an ambiguous top rank, offer selection from discovered candidates or explain why execution is unavailable. The UI has no free-text model name field.
3. Prefer native tools when supported. Enable a validated structured-request fallback only for compatible models. Otherwise offer interpretation of existing verified evidence. If no eligible model exists, report the capability gap and keep local analytics available.
4. Recheck discovery after reconnect or availability errors. Keep the selected provider fixed for the run. Explicit authorization is required before transmitting business data to OpenAI. The application must never silently fall back to a paid provider.

Provider model ranking data, compatibility probes, admission limits and the exact OpenAI endpoint strategy are implementation work. OpenAI adapters should account for provider schema subsets and incomplete or refused responses. See [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling) and [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses).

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
