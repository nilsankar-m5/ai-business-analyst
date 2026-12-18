# API specification

Paths are relative to `/api/v1`. Pydantic validates the documented dataset requests and rejects unknown fields. IDs are opaque. A dataset and its versions resolve within the supplied project. State-changing requests require `X-Local-Action: 1`; browser origins must match the configured frontend origins.

## JSON contract

~~~json
{"success":true,"data":{},"error":null}
~~~

~~~json
{"success":false,"data":null,"error":{"code":"INVALID_REQUEST","message":"Check the request fields.","details":{"fields":[{"field":["name"],"rule":"missing"}]}}}
~~~

Responses use 200 for reads and successful updates, and 201 for project creation, import and cleaning confirmation. Dataset endpoints use 400 for malformed input, 403 for forbidden mutations, 404 for missing or out-of-scope resources, 409 for conflicts such as duplicate imports or stale and consumed previews, 413 for oversize, 415 for unsupported media, 422 for invalid data or arguments, and 500 for unexpected processing failures. The optional details are endpoint-specific. File-limit errors include `maximum_size_bytes` and `actual_size_bytes` when known. The early multipart limit reports `maximum_request_bytes` and a null actual size.

## Implemented workspace endpoints

| Method | Path | Request | Success data |
| --- | --- | --- | --- |
| GET | /health | None | Successful health reports `{application, version, backend, database}`. Database unavailability returns 503. |
| GET | /home/summary | None | `{project_count, dataset_count, recent_projects: Project[]}`, up to five recent projects |
| GET | /projects | Pagination query | Page of Project |
| POST | /projects | JSON `{name}` | Project |
| GET | /projects/{project_id} | Path ID | Project |
| GET | /projects/{project_id}/summary | Path ID | Project plus `dataset_count` |
| GET | /datasets/import/options | None | `{formats, encodings, delimiters, max_file_bytes, max_request_bytes}` |
| POST | /datasets/import/worksheets | Multipart `file` | `{worksheets: string[]}` |
| POST | /datasets/import | Multipart `file, project_id, name?, worksheet?, encoding?, delimiter?, allow_duplicate?` | `{dataset: Dataset, duplicates: Duplicate[]}` |
| GET | /datasets | `project_id` plus pagination query | Page of Dataset |
| GET | /datasets/{id} | `project_id` | Dataset |
| GET | /datasets/{id}/versions | `project_id` | Version[] |
| GET | /datasets/{id}/versions/{version_id} | `project_id` plus version path ID | Version |
| GET | /datasets/{id}/active-version | `project_id` | Active Version |
| PATCH | /datasets/{id}/active-version | JSON `{project_id, version_id}` | Updated active Version |
| GET | /datasets/{id}/preview | Version query, pagination and browse options | `{version_id, columns, rows, page, page_size, total, text_character_limit}` |
| GET | /datasets/{id}/columns | Version query | Column[] in position order |
| PATCH | /datasets/{id}/columns/role | JSON `{project_id, version_id, column, role}` | `{version_id, column, role}` |
| GET | /datasets/{id}/profile | Version query | Dataset Profile |
| GET | /datasets/{id}/profile/columns/{position} | Version query, zero-based position | `{version_id, column: ColumnProfile}` |
| GET | /datasets/{id}/quality | Version query | Quality |
| GET | /datasets/clean/options | None | `{operation_schema, roles, preview_ttl_seconds}` |
| POST | /datasets/{id}/clean | JSON preview or confirm request | Cleaning Preview or newly created Version, respectively |
| GET | /datasets/{id}/integrity | `project_id` | `{verified: boolean, sha256: string}` for the protected source |

### Request details

- Pagination uses integers `page` (default 1, range 1–250,000) and `page_size` (default 25, range 1–100). Page data is `{items, total, page, page_size}`.
- A version query is `{project_id, version_id?}`. Omit `version_id` to use the active version. Project and version IDs in request models are 32-character lowercase hex strings. Names are trimmed and limited to 160 characters. Column names are limited to 512 characters.
- Browse options are `search?` (case-insensitive literal substring across columns), `filter_column?, filter_value?` (both required together, case-insensitive exact text match, empty value matches missing cells), `sort_column?, sort_direction?` (stable, default ascending, `asc|desc`). Search and filter values allow up to 160 characters. Rows are arrays aligned to `columns` and contain JSON scalars or null. Display text is capped at 256 characters per cell. The backend loads the bounded version and applies filters before paging.
- Import accepts CSV or XLSX. `allow_duplicate` is the multipart string `true` or `false`, default `false`. A duplicate conflict has `error.details.matches`. Choose a worksheet returned by discovery if required. Supported encodings are UTF-8, UTF-8 with BOM, UTF-16, CP1252 and Latin-1. Delimiters are comma, semicolon, tab and pipe. Resend the file after choosing a worksheet or encoding, or consenting to a duplicate. The file default limit is 100,000,000 bytes inclusive. The request cap adds 1,000,000 bytes for multipart overhead.
- Role correction takes a supported role from `/datasets/clean/options` or null to clear the override.
- Preview body is `{project_id, version_id?, mode:"preview", operations, sample_size?}`. Sample size defaults to 5 and ranges from 0 to 10. Confirm body is `{project_id, mode:"confirm", operations, preview_token, confirmed:true, activate?:boolean}`. Activation defaults to false. The server publishes the tagged operation JSON schema at `/datasets/clean/options`. Both requests accept 1–20 operations and confirmation must match the reviewed operation sequence.

### Data schemas

- Project has `id, name, created_at, updated_at` strings. Dataset has `id, project_id, name, original_filename, source_format, source_sha256, source_size, worksheet, active_version_id, created_at, updated_at`. The source size is in bytes and worksheet is nullable.
- Version has `id, dataset_id, version_number, parent_version_id, storage_format, sha256, size_bytes, row_count, column_count, created_at`. Parent ID is nullable and number, size and counts are integers. A Duplicate is `{id, original_filename, source_format, worksheet, parsing_options}`. Column has `version_id, position, name, inferred_type, created_at, semantic_role`, with nullable semantic role.
- Dataset Profile has `dataset_id, dataset_name, version_id, version_number, row_count, column_count, missing_cells, missing_percentage, duplicate_rows, structure, column_type_distribution, memory_bytes, columns, definitions, limitations`. ColumnProfile has `name, position, physical_type, logical_type, observed_types, non_null_count, missing_count, missing_percentage, unique_count, cardinality, suggested_role, role_reason, corrected_role, effective_role, potential_identifier, numeric_statistics, date_range, most_frequent_values`. Undefined statistics are null and frequency entries are `{value,count}`.
- Quality has `dataset_id, version_id, row_count, column_count, issues, definitions, limitations`. Each finding is `{code, count, columns, classification, severity, rationale, recommended_action}`, where classification is `confirmed` or `potential`. Counts may overlap and potential findings require human review.
- Cleaning Preview has `dataset_id, version_id, preview_token, before, after, column_names_before, column_names_after, affected_row_count, affected_records, operations, record_preview_limits`. Before and after summaries contain `rows, columns, missing_cells, duplicate_rows`. Operations contain `kind, affected_rows`. Affected records have `row_position, before, after`, with null for an absent record and samples capped at 12 columns and 160 text characters per cell.

## Implemented analytical endpoints

| Method | Path under /api/v1 | Request | Success data |
| --- | --- | --- | --- |
| GET | /analytics/capabilities | None | Operation labels, parameters, supported methods, chart sources, execution limits and the Pydantic request JSON Schema |
| GET | /analytics/kpis | None | KPI definitions, formulas, required and optional roles, unit requirements, applicability and limitations |
| POST | /analytics/execute | Tagged analytical request as JSON and the local action header | 201 with `{request, result, version_number}` |
| GET | /analytics/results | `project_id` and optional `dataset_id, version_id, operation, page, page_size` | Page of snapshot summaries with version, status, timestamps and evidence IDs |
| GET | /analytics/results/{result_id} | `project_id` and optional `dataset_id, version_id` | `{request, result, version_number}` |
| GET | /analytics/results/{result_id}/evidence | `project_id` and optional `dataset_id, version_id` | Structured evidence including deterministic calculation content |
| GET | /analytics/results/{result_id}/chart | `project_id` and optional `dataset_id, version_id` | `{reference, specification}` for a saved chart result |

Supplied dataset and version IDs must match the saved result or the endpoint returns 404. Analytics Studio supplies both IDs from the saved-result selection, using the historical result's version even when the workspace has a newer active version. Project-only callers can continue to open known results within their project.

Every execution requires explicit `project_id, dataset_id, version_id, operation`. The operation is one of `statistics, kpi, trend, period_comparison, correlation, group_comparison, outliers, chart`. Optional typed `filters` combine with AND. For example, a regional revenue summary can send `{"operation":"statistics","kind":"numeric","columns":["revenue"],"filters":[{"column":"region","operator":"equals","value":"East"}]}` with the three scope IDs. Request JSON Schema is available from capabilities. For detailed calculation and chart source conventions see the [engine specification](analytical-engine.md).

Each completed calculation returns a saved snapshot. A valid request with missing, ambiguous or undefined inputs can return 201 with `status: "unavailable"`, a null value and relevant warning codes. Invalid requests and operation limits typically return 422. Absent or out-of-scope resources return 404, checksum failures return 409, and oversized requests or serialized results return 413. A concurrent analytical execution returns 429. Unexpected errors use a sanitized 500. Results are paged with the same page defaults as workspace lists, ordered newest first.

## Implemented AI connection endpoints

All paths below are relative to `/api/v1/ai`. JSON routes use the workspace response envelope. Mutations and diagnostics require `X-Local-Action: 1` and an approved Origin when supplied. The server sets `Cache-Control: no-store`.

| Method | Path | Request and result |
| --- | --- | --- |
| GET | /providers | Supported providers, local or cloud mode and default Ollama endpoint |
| GET | /configuration | Safe non-secret connection preferences |
| PUT | /configuration | `{provider, endpoint?, remember_openai?, persist?}`; persist defaults to true. Provider changes never connect automatically. |
| POST | /test | Probe the configured provider with no inference |
| POST | /connect | Verify availability and use automatic compatibility selection |
| POST | /disconnect | Prevent new generation on the managed connection |
| GET | /status | Configured and active provider, state, availability, authentication, selection, inference status, credential mode and last successful catalogue check |
| GET | /models | Latest model catalogue snapshot for the configured provider |
| POST | /models/refresh | Refresh discovery and selection for the configured provider |
| GET | /selection | Latest automatic selection result, or null |
| GET | /credential | OpenAI credential presence, storage mode and safe warning |
| PUT | /credential | `{api_key, remember?}`; response exposes safe credential status only |
| DELETE | /credential | Remove app-held OpenAI credentials |
| POST | /diagnostics | `{allow_cloud?, max_output_tokens?}`; JSON request ID and normalized result |
| POST | /diagnostics/stream | Same diagnostic request; UTF-8 SSE body |

Diagnostic prompts are fixed synthetic text. Clients supply neither arbitrary prompts nor a model override. Requests are capped at 4,096 bytes. The diagnostic output limit defaults to 48 and accepts 16–96 tokens, with a 60-second generation budget and one diagnostic slot per Flask process. Repeated paid or partial requests are never retried automatically. Missing OpenAI authorization is HTTP 403, invalid connection state is 409, and a busy diagnostic slot is 429. Catalogue or authentication failures during a connection probe return a structured state and problem.

### Diagnostic SSE protocol

The stream is opened by POST with Fetch, rather than by a reconnecting EventSource. Admission failures are JSON before the stream starts. Each UTF-8 event is named and carries JSON `{request_id, provider, model, data}`, followed by a blank line.

| Event | Data |
| --- | --- |
| accepted | Empty object, admitted request with pinned provider/model |
| started | Empty object, provider generation stage beginning |
| delta | `{kind, text}`, for text or refusal content |
| usage | Input, output and total tokens, nullable when unreported |
| completed | Normalized result, including the provider's final status and reason |
| failed | Redacted provider problem |

Exactly one terminal event is generated when the connection permits delivery. Provider completion may be partial or refused. The browser decodes bytes incrementally and discards the connection after a terminal event. Missing terminal frames are interruptions. Stopping reception aborts browser Fetch and can release the provider stream when the server observes closure. It does not certify inference termination. [SSE framing and UTF-8](https://html.spec.whatwg.org/multipage/server-sent-events.html) · [Flask streaming](https://flask.palletsprojects.com/en/stable/patterns/streaming/)

## Proposed later endpoints

| Method | Path | Request and result |
| --- | --- | --- |
| POST | /ai/chat | Conversation, scope, question and applicable cloud authorization → SSE |
| POST | /ai/insights | Scope, analysis mode and applicable cloud authorization → SSE |
| POST | /ai/cancel | Scoped run ID → cancellation status |
| GET | /conversations | Project and pagination → conversation summaries |
| POST | /reports/generate | Project, evidence references, sections and format → report metadata |
| GET | /reports/{id}/download | Scoped report ID → file response |
| GET | /settings | Sanitized preferences |
| PATCH | /settings | Explicit mutable settings fields → sanitized preferences |

### Proposed transport

- Downloads return authorized binary content with explicit Content-Type and safe attachment Content-Disposition. Errors before streaming use the JSON envelope.
- AI chat and insights use POST with JSON input and a response typed text/event-stream. A browser fetch client reads the response body incrementally. Before opening the stream, reject invalid scope, input or missing cloud authorization as JSON. Once open, send scoped events with run ID, sequence and sanitized payload. Proposed events are started, progress, validated_section, completed, failed and cancelled. A terminal event has exactly one outcome. Optional heartbeats carry no business data.
- POST cancellation on a separate connection. Closing a stream triggers best-effort cancellation. A dropped stream has an unknown outcome until reconciled. The proposed first iteration avoids automatic resubmission and leaves replay and reconnect semantics open. Size the Waitress worker pool and cap active AI streams to retain capacity for health and cancellation. Test these limits on Windows.

~~~mermaid
sequenceDiagram
    participant UI as Browser
    participant API as Flask API
    participant AI as Agent service
    UI->>API: POST /api/v1/ai/chat
    API->>AI: Start scoped execution
    API-->>UI: SSE started and progress
    opt User cancels
        UI->>API: POST /api/v1/ai/cancel
        API->>AI: Signal cancellation
        API-->>UI: JSON cancellation status
    end
    AI-->>API: Validated result, failure or cancellation
    API-->>UI: SSE terminal outcome
~~~

See [agent execution](ai-architecture.md), [data storage](data-architecture.md) and [browser route mapping](project-structure.md).

## Implemented Agent API in M10.8

The base path is `/api/v1/agent/projects/{project_id}/conversations`. JSON responses use the existing success/data/error envelope.

| Method | Relative path | Result |
| --- | --- | --- |
| GET, POST | Base path | List with optional dataset, limit and offset, or create for a scoped dataset |
| GET, PATCH, DELETE | `/{conversation_id}` | Read, rename or delete a conversation |
| GET | `/{conversation_id}/messages` | Ordered public messages with limit and before-sequence cursor |
| POST | `/{conversation_id}/executions` | Admit a question with a request UUID, an existing version ID and explicit cloud approval where applicable |
| GET | `/{conversation_id}/executions/{execution_id}` | Execution status, verified model identity when available, usage and counters |
| GET | `/{conversation_id}/executions/{execution_id}/events` | SSE progress with request ID and increasing sequence |
| POST | `/{conversation_id}/executions/{execution_id}/cancel` | Request cooperative cancellation |
| GET | `/{conversation_id}/executions/{execution_id}/response` | Persisted validated sections and evidence limitations |
| GET | `/{conversation_id}/executions/{execution_id}/evidence/{metric_key}` | Bounded version-scoped calculation detail for a published section |
| GET | `/{conversation_id}/executions/{execution_id}/checkpoint` | Checkpoint status and resume eligibility |
| POST | `/{conversation_id}/executions/{execution_id}/resume` | Admit a separately authorized execution with a fresh request UUID |

Admission returns 202. Repeating an admitted UUID within its scope returns the existing execution identifier. A different active execution is rejected. Mutations require the local action header. SSE sends progress and publication availability signals, with keepalive comments. Result bodies are available through REST after persistence. The progress buffer is process-local. Persisted status and evidence are available after a process restart.

## Business Intelligence API in M11.6–M11.7

| Method and path | Result |
| --- | --- |
| GET `/api/v1/bi/capabilities` | Module inputs, validation schema, and service limits |
| POST `/api/v1/bi/results` | Generate and persist an Insights, Root Cause, Risk or Opportunity report |
| GET `/api/v1/bi/results` | Page saved reports for the selected module and immutable version with `limit` and `offset` |
| GET `/api/v1/bi/results/{result_id}` | Retrieve and verify a scoped report |
| GET `/api/v1/bi/results/{result_id}/evidence/{evidence_id}` | Retrieve bounded saved calculation evidence belonging to that report |

Result routes require `project_id`, `dataset_id` and `version_id` as query parameters. Generation accepts the BI request fields and an explicit `allow_cloud` flag. The server verifies the scope, derives the provider and model from the managed connection, and enforces the local mutation header and origin checks. Missing or unavailable interpretation can fall back to persisted deterministic findings. An OpenAI request without authorization is rejected before inference. Successful generation returns 201 in the shared JSON envelope.

## Executive Reports and Settings

Paths are relative to /api/v1. Reports require project_id, dataset_id and version_id on all scoped requests, including downloads. Mutations use JSON and the existing X-Local-Action header and local origin policy. JSON responses use the shared envelope. Successful exports return an attachment with a UUID-based filename and the requested media type. The browser prints the standalone HTML export using its own print workflow. Responses use no-store.

| Method and path | Behavior |
| --- | --- |
| GET /reports/capabilities | List allowed report section identifiers and labels. |
| POST /reports | Assemble a snapshot from title, objective, optional period, sources, sections and optional inclusion of previously validated interpretation. |
| GET /reports | List the selected version's saved reports. Accepts limit (1 to 50) and offset. |
| GET /reports/{report_id} | Retrieve an immutable snapshot. |
| GET /reports/{report_id}/evidence/{evidence_id} | Return only evidence captured in the scoped report. |
| DELETE /reports/{report_id} | Delete the scoped report after explicit JSON confirmation. |
| GET /reports/{report_id}/export | Return HTML, Markdown or JSON via format, defaulting to the saved preference when omitted. |
| GET and PATCH /settings/preferences | Read or update supported preferences and return the deployment upload ceiling. |
| GET /settings/storage | Return managed area counts, sizes and disk capacity where available. |
| POST /settings/storage/cache/preview | Accept an empty JSON object and issue a time-limited confirmation ID. |
| POST /settings/storage/cache/cleanup | Use the preview confirmation_id and confirmed true to remove still-eligible cache files. Settings → Housekeeping uses these existing endpoints. |
| GET /settings/reset | Return pending operation, busy state and the completed reset revision. |
| POST /settings/reset/preview | Accept `operation` (`workspace` or `factory`) and return scope and a one-time confirmation ID valid for 120 seconds. |
| POST /settings/reset/execute | Require the matching operation, confirmation ID and exact `phrase: "RESET"`. Reject active work with 409, unsafe scope or invalid confirmation with 422, and incomplete deletion with 503. |
| GET /settings/privacy | Return local retention, deletion, credential protection and external AI policy. |
| GET /settings/about | Return application identity, version and non-sensitive runtime information. |

Missing scoped records return 404. Reports reuse the existing saved analytics and BI result lists. Settings uses the existing AI configuration endpoints. [Reporting](executive-reports.md) · [Settings and privacy](settings-and-privacy.md)
