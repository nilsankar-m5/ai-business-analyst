# Proposed API specification

All paths below are relative to /api/v1. Flask owns request and response schemas using Pydantic v2. IDs are opaque. Project-scoped operations resolve the project from validated request context and check ownership and dataset version on the server.

## JSON and status contract

~~~json
{"success":true,"data":{"status":"ok"},"error":null}
~~~

~~~json
{"success":false,"data":null,"error":{"code":"STALE_DATASET_VERSION","message":"Refresh the dataset before proceeding.","request_id":"req-example"}}
~~~

Use 200 for successful reads/actions, 201 for new records, 202 for accepted cancellation, 400 for malformed input, 401/403 for invalid scope credentials or prohibited operations and 404 for missing resources. Scoped ID lookups may return 404 to avoid disclosing existence. Use 409 for version conflicts, 413 for oversized uploads, 415 for unsupported media, 422 for well-formed invalid arguments, 429 for admission limits and 502/503/504 for upstream failure, unavailable service or timeout as applicable. Return sanitized contract errors.

| Method | Path | Request and result |
| --- | --- | --- |
| GET | /health | Local API readiness and schema status, independent of AI |
| GET | /projects | Paginated local projects |
| POST | /projects | Name and metadata → project |
| POST | /datasets/import | Multipart file, project ID, optional worksheet and import options → dataset or worksheet-selection outcome |
| GET | /datasets | Project scope and pagination → dataset summaries |
| GET | /datasets/{id}/preview | Version, page, page size and typed filters → stable rows and column schema |
| GET | /datasets/{id}/profile | Version → profile and inferred/corrected metadata |
| GET | /datasets/{id}/quality | Version and issue filters → quality measurements |
| POST | /datasets/{id}/clean | Version, operation list, preview or confirm mode, and review token on confirmation → proposed impact or new version |
| POST | /analytics/execute | Dataset ID, version, operation and arguments → structured evidence and series |
| POST | /ai/connect | Provider and provider-specific configuration → masked connection status and selected model readiness |
| POST | /ai/test | Provider and temporary or saved configuration → connection diagnostics without sending business data |
| GET | /ai/status | Provider, connection state, active model and eligible capabilities |
| POST | /ai/disconnect | Disconnect selected provider and clear active connection |
| POST | /ai/chat | Conversation, scope, question and applicable cloud authorization → SSE |
| POST | /ai/insights | Scope, analysis mode and applicable cloud authorization → SSE |
| POST | /ai/cancel | Scoped run ID → cancellation status |
| GET | /conversations | Project and pagination → conversation summaries |
| POST | /reports/generate | Project, evidence references, sections and format → report metadata |
| GET | /reports/{id}/download | Scoped report ID → file response |
| GET | /settings | Sanitized preferences |
| PATCH | /settings | Explicit mutable settings fields → sanitized preferences |

Additional routes for dataset metadata correction, conversation detail/deletion, report listing and optional model choice from discovered candidates are proposed contract gaps to resolve before their implementing milestones. Schema details and idempotency keys are likewise subject to implementation review.

## Transport contracts

- Uploads use multipart/form-data. Apply content validation and size limits before publishing an import. Return JSON results and errors.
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
