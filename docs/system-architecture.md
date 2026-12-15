# System architecture

AI Business Analyst is a local-first browser application from Nilsankar's Lab. Its mission is to turn structured business data into evidence-grounded business intelligence and management recommendations. It combines business intelligence, generative AI, controlled agentic workflows and decision support. People make the final business decisions.

## Approved layers

| Layer | Responsibility |
| --- | --- |
| Presentation | Next.js renders the approved workspace, intelligence and management screens. The browser sends REST requests, renders data and subscribes to AI run events. |
| Application and API | Flask owns request validation, authorization, orchestration of local services, report delivery and the API contract. The backend is a modular monolith. |
| Analytical engine | Pure Python operations over validated datasets compute profiles, quality findings, KPIs, comparisons and evidence. |
| AI orchestration | One controlled Python agent builds context, invokes approved read-only tools, directs provider calls and validates interpretations. |
| Data and persistence | SQLite stores structured records. Filesystem storage holds protected original datasets and immutable Parquet versions, with report files, caches and logs under their own roots. |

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

Core operation requires a browser and local processes. It works without registration, internet or an AI connection. Read-only analytics is callable directly from Flask. AI builds on the same service and evidence contract. The browser never calls providers directly. Bind the application to loopback for the initial release. Google Drive API and Google OAuth 2.0 are optional after core stability.

See the [approved design](../design/design-specification.md), [technology stack](technology-stack.md), [API](api-specification.md), [security design](validation-and-security.md) and [implementation roadmap](implementation-roadmap.md).
