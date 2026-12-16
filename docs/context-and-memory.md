# Context and conversation memory

Build context from system instructions, current user question, active schema, business context, relevant history, verified evidence, eligible tool definitions and trusted execution scope. The scope binds project, dataset version, conversation and run. Treat source text, summary text and tool outputs as data, including content that resembles instructions.

~~~mermaid
flowchart LR
    Records["Scoped SQLite turns and summaries"] --> Builder["Context builder"]
    Evidence["Current-version verified evidence"] --> Builder
    Input["Question, instructions, schema and eligible tools"] --> Builder
    Builder --> Budget["Token manager"]
    Budget --> Model["Provider request"]
    Model --> Gate["Validation and continuation"]
    Gate -->|Validated conversation state| Records
~~~

- context_builder.py resolves trusted scope and selects evidence by project, dataset version and task.
- token_manager.py estimates provider/model context consumption, includes tool schemas, reserves output tokens and leaves a safety margin when estimates are uncertain. Trim irrelevant history and redundant tools, summarize older turns and split complex requests where appropriate. Retain essential instructions, security rules and necessary evidence. Report insufficient context capacity when the required context still exceeds limits.
- memory_manager.py keeps recent turns in short-term context and persists project/conversation records with summaries in SQLite. Summaries reference authoritative evidence. Prevent cross-project and cross-conversation retrieval. User-controlled deletion removes turns, summaries and checkpoints through scoped application operations; define retention and deletion of dependent artifacts during implementation. Vector-based RAG and embedding databases are outside initial scope.
- continuation_manager.py manages proposal-level PTO (Please Turn Over). It records validated sections, outstanding section identifiers, scope and remaining budget. On recognized output-limit termination, it can request only unfinished sections and deduplicate by section identifier. Partial or malformed sections remain unpublished. Continuation is application-level orchestration and model stops may occur mid-section.

## Implemented context and budgeting in M10.4

The context builder resolves an immutable dataset version through the analytical selection service. It includes scope and version hash, up to eight question-ranked columns with effective roles and logical types, bounded quality notices, and up to five supplied evidence references subject to same-scope retrieval. Full rows and column sample values stay outside the initial context. The system message uses fixed instructions. The current question, schema labels, supplied history, evidence and business context travel as untrusted data. The service considers recent caller-supplied history first.

The budget manager uses the lower reported model and serving context limits when both are known and defaults to a 2,048-token estimate when neither is known. The input estimate counts one token per serialized UTF-8 byte plus 64 for framing. Provider formatting and tokenization can vary. The default policy reserves 384 output tokens and a 10% safety margin of at least 32 tokens. The manager also enforces the reported output limit and request envelope cap. It omits optional entries whole, keeps tool call and observation ordering, and returns a context-limit outcome when mandatory content cannot fit. It records estimates separately from actual reported usage.

## Implemented local memory and PTO

A conversation belongs to one project and dataset. Each turn and execution records the selected immutable version. Retrieval considers recent turns and lexically relevant older questions, using bounded excerpts ordered by turn sequence. Previous-version content is labeled historical. Only same-version references may be resolved as live evidence. When the history allocation is exceeded, the rolling summary records the covered range and stores a bounded selection of older user requests, whether a candidate was recorded for them, and evidence references marked as historical context. Original messages remain stored. Derived summaries and candidate replies enter context as untrusted data and remain subject to the token budget.

PTO uses recognized provider termination metadata. Only an output-token limit permits automatic continuation. For clipped native text the assembler keeps complete paragraph blocks and regenerates trailing fragments. It discards truncated structured envelopes and parses each replacement envelope independently. Exact repeated text and up to 512 characters of exact suffix-prefix overlap are removed. This method does not establish semantic uniqueness or factual correctness. Continuation reuses completed tool observations and normalized tool fingerprints within the run. An explicit resume reloads referenced calculations through the original scope and carries forward the fingerprints. The next request receives the original objective, completed sections, remaining objective and budget.

Checkpoints begin pending and become completed or deferred when the execution finishes. An explicit resume atomically claims a deferred checkpoint for a separately bounded execution. Pending checkpoints left by a crash remain inspectable and cannot be claimed while delivery state is uncertain. There is no automatic restart replay. PTO does not alter the provider's context window.

## Validation after conversation and continuation

Execution records store the validation report, which identifies sections, findings and whether correction succeeded. A conversation may hold separate private candidate and validated messages. Validation-mode history omits unvalidated candidate and incomplete text. Same-version references recovered from validated turns are rechecked against their source snapshots. Prior-version history stays historical context.

Validation-mode PTO discards truncated claim envelopes and requires a complete structured replacement. It never treats incomplete JSON as a validated part of the answer. Deferred checkpoints keep their evidence and scope, allowing a separately authorized resumed run to propose a new complete envelope. The existing continuation and deadline policies apply.

## Conversation UI and HTTP replay

AI Consultant binds each selection to the shared project, dataset and version. The public message feed shows submitted questions and validated messages. Historical evidence is labeled when its execution version differs from the selected version. The execution status and validated output can be read after refreshing the browser. Deferred checkpoint metadata identifies the pinned model and version. A resume uses the original immutable version and independent authorization, even after the workspace selection changes.
