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

Proposed PTO default is at most one continuation, within the same deadline, token/cost policy and run limits. Cloud continuations require coverage under the user's explicit cloud budget/authorization. When the stop reason is unavailable, the checkpoint is stale or the budget is exhausted, return accepted sections with an explicit limitation. Never promote summaries or unvalidated partial output to analytical evidence.
