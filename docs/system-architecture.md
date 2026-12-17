# System architecture

AI Business Analyst is a local-first browser application from Nilsankar's Lab. Its mission is to turn structured business data into evidence-grounded business intelligence and management recommendations. It combines business intelligence, generative AI, controlled agentic workflows and decision support. People make the final business decisions.

## Approved layers

| Layer | Responsibility |
| --- | --- |
| Presentation | Next.js renders the approved workspace, intelligence and management screens. The browser sends REST requests, renders data and subscribes to AI run events. |
| Application and API | Flask owns request validation, authorization, orchestration of local services, report delivery and the API contract. The backend is a modular monolith. |
| Analytical engine | Pure Python operations over validated datasets compute profiles, quality findings, KPIs, comparisons and evidence. |
| AI orchestration | One bounded Python agent builds version-scoped context, invokes approved read-only tools, pins the active provider and model, and checks structured factual claims before publication. |
| Data and persistence | SQLite stores structured records. Filesystem storage holds protected original datasets and immutable Parquet versions, with report files, caches and logs under their own roots. |

AI Consultant reads persisted conversations and validated findings through versioned Flask REST. SSE reports progress through a process-local replay buffer. Cancellation is cooperative. A deferred PTO checkpoint supports explicit scoped resume, and live assembly reliability varies by model. Deterministic validation covers supported structured metrics. Arbitrary factual prose remains outside its coverage. See the [M10 completion evidence](../codex-evidence/03-build/M10.9-task-log.md).

~~~mermaid
flowchart LR
    UI["Presentation: Next.js"] -->|REST| API["Application: Flask"]
    API -->|AI progress and validated results| UI
    API --> Core["Deterministic analytical engine"]
    API --> AI["Python AI orchestration"]
    AI -->|Authorized analytical tools| Core
    API --> Store["SQLite and local filesystem"]
    Core -->|Dataset through storage service| Store
    AI --> Providers["Ollama or authorized OpenAI"]
~~~

Core operation requires a browser and local processes. It works without registration, internet or an AI connection. Flask serves M7 dataset profiling and quality and the M8 analytical API. Analytics Studio requests read-only calculations for an explicitly selected dataset version. Flask persists completed results and evidence in SQLite and returns chart data for rendering in the browser. AI builds on the same service and evidence contract. The browser never calls providers directly. Flask exposes local connection management and synthetic diagnostics. The shell polls local status while connection mutations refresh immediately. Diagnostic SSE sends untrusted text to the AI Connection UI. Evidence-grounded provider orchestration remains planned. Bind the application to loopback for the initial release. Google Drive API and Google OAuth 2.0 are optional after core stability.

See the [approved design](../design/design-specification.md), [technology stack](technology-stack.md), [API](api-specification.md), [security design](validation-and-security.md) and [implementation roadmap](implementation-roadmap.md).

## Shared intelligence backend in M11.1–M11.2

The BI service accepts a trusted project, dataset and immutable version separately from the business objective, context, filters and metric mappings. AI Insights is the first module. Root Cause Analysis, Risk Assessment and Opportunity Discovery share the module and result contracts. The SQLite BI snapshot records the report, calculation provenance and evidence references. The underlying calculations stay in the existing analytical evidence store.

Insights can run locally without a model. An optional authorized interpretation runs the existing orchestrator in evidence-only mode. The model receives scoped evidence, the objective and supplied business context. It cannot invoke tools from this mode. Only evidence-supported interpretation, hypothesis and recommendation sections are added to the deterministic report. The REST and browser integration remain separate milestones.

## Diagnostic, risk and opportunity modules in M11.3–M11.5

All four BI modules share the scoped executor, analytical snapshots and migration 006 repository. The shared findings contract carries optional related evidence, assessment thresholds and hypothetical scenarios. Existing AI Insights snapshots use defaults for the new fields. The optional agent receives only selected, same-version evidence and keeps the existing authorization, request budget and claim-validation boundaries. The three new modules are backend services.

## BI HTTP and browser integration in M11.6–M11.7

The four intelligence routes use the shared workspace selection and the versioned BI API. They preserve the existing navigation and responsive layouts. A workspace version change replaces the local form and result state and aborts browser reception for stale requests. Saved reports and supporting evidence are retrieved within their original immutable scope. BI permits one active generation per process and shares the agent admission lane during optional interpretation. BI uses synchronous REST and has no server-side cancellation endpoint. Closing or navigating away can stop browser reception while the server finishes the bounded request.

## Executive reports in M12.1–M12.2

The backend report service assembles selected saved analytical and BI findings under one immutable dataset version. Report creation does not run calculations or inference. A report can include a saved, validated AI interpretation when explicitly selected. Export and retrieval use the captured report snapshot. Scoped delivery routes and the Reports screen remain later integration work.

## Settings backend in M12.3

The typed settings service supplies export defaults and an optional lower limit for new uploads. It shares SQLite with the application and keeps configuration separate from the managed AI connection. The storage service inventories managed artifacts and performs confirmed cleanup of identified disposable files. Privacy and About data are backend service contracts for future frontend integration.

## Executive Reports and Settings integration in M12.4–M12.5

Reports and Settings use local versioned REST endpoints and the shared application shell. Report access is pinned to project, dataset and immutable version, including evidence and downloads. HTML export provides the standalone browser print document. Application preferences govern downloads and new imports. Chromium PDF output and print-button invocation were verified. The native print dialog awaits manual review. Local storage inventory and confirmed disposable-cache cleanup remain separate from managed AI credentials. [API endpoints](api-specification.md#executive-reports-and-settings)

## M14.4 production execution and storage

The local production launcher uses one Waitress process with eight worker threads on `127.0.0.1:5000`. Run `.venv/Scripts/python.exe production.py` from `backend`. It initializes the existing Flask application and performs dataset staging recovery before accepting traffic. Recovery shares the SQLite writer lock with imports and version saves. It removes recognized abandoned staging files and preserves final files, including files whose registration is uncertain, for explicit review. Run `.venv/Scripts/python.exe app.py` for development. The settings and health APIs read the authoritative [root VERSION file](../VERSION), which Next.js embeds at build time.

BI tools share a verified selection within one generated result and receive individual DataFrame copies. The selection is scoped to the project, dataset and immutable version and is discarded with the request. Original CSV and XLSX load paths parse the already-open verified stream and recheck its checksum before returning. [M14.4 verification](../codex-evidence/05-review/M14.4-task-log.md)
