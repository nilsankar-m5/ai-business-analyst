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
