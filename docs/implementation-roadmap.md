# Implementation roadmap

M1–M9 are complete and published. M10 implementation and verification are Engineer-approved. M10.9 records final verification and the Git publishing checkpoint. Tests and documentation accompany implementation changes.

| Milestone and lifecycle | Depends on | Acceptance criteria and completion gate |
| --- | --- | --- |
| M1 Project Understanding · Understand | Project brief | Requirements, exclusions and evidence recorded. Completed checkpoint. |
| M2 Design System · Plan | M1 | Editable Home and reusable components reviewed in Figma. Completed checkpoint. |
| M3 Complete UI/UX · Plan | M2 | Screen inventory, approved design exports and editable backup recorded. Completed checkpoint. |
| M4 System Architecture · Plan | M1–M3 | Linked architecture, contracts, test strategy and roadmap approved. Completed checkpoint. |
| M5 Environment and Application Foundation · Build | M4 approval and explicit authorization | Verify prerequisites, initialize Next.js and Python virtual environment, install approved dependencies, initialize SQLite and demonstrate frontend-to-API health. Record reproducible setup. |
| M6 Frontend Implementation · Build | M5, M3 | Reuse tokens and shared components, implement all approved routes, sidebar states and AI Connection panel. Review against Figma with fixtures. |
| M7 Data Management Engine · Build complete | M5, M6 | Import, profile and explore CSV/XLSX; detect quality issues; preview and confirm versioned cleaning. Verified preservation and isolation. [M7 evidence](../codex-evidence/03-build/M7.8-task-log.md). |
| M8 Analytical Engine · Build complete | M7 | Delivered deterministic analytics, analytical REST, version-scoped saved results and live Analytics Studio. [M8 completion evidence](../codex-evidence/03-build/M8.8-task-log.md). |
| M9 AI Provider Integration · Build complete | M5, M6 | Delivered Ollama and OpenAI adapters, automatic selection, protected credentials, managed connections and diagnostic streaming. Frontend reception can stop. Provider-side cancellation remains deferred. [M9 evidence](../codex-evidence/03-build/M9.8-task-log.md). |
| M10 Agentic AI Engine · Build complete | M8, M9 | Delivered read-only analytical tools, orchestration and token budgets, SQLite memory and PTO, claim validation, versioned Agent REST and SSE, and AI Consultant. [M10 completion evidence](../codex-evidence/03-build/M10.9-task-log.md). |
| M11 Business Intelligence Modules · Build complete | M10 | Delivered AI Insights, Root Cause Analysis, Risk Assessment and Opportunity Discovery through scoped REST and integrated workspace screens. [M11 completion evidence](../codex-evidence/03-build/M11.8-task-log.md). |
| M12 Executive Reports and Settings · Ready for Engineer publishing | M7, M11 | Generate and manage immutable reports with scoped evidence, three export formats and browser printing. Persist preferences and provide managed storage, confirmed cache cleanup and privacy information. Native print dialog review remains open. [M12 handover](../codex-evidence/03-build/M12.6-task-log.md). |
| M13 System Integration and Testing · Ready for Engineer publishing | M6–M12 | Completed the scoped data-to-report, controlled AI, resilience and production regression checks. The single live Ollama claim was withheld after validation failed. Native print-dialog acceptance remains open. [M13 handover](../codex-evidence/04-test/M13.6-task-log.md). |
| M14 Engineering Review and Refinement · Ready for Engineer publishing | M13 | Completed engineering review and verified the loopback Waitress launcher, scoped BI reuse, storage integrity and recovery, health logging, sidebar refinement and centralized versioning. Clean-machine acceptance and release notices remain in M15. [M14 handover](../codex-evidence/05-review/M14.5-task-log.md). |
| M15 Documentation and Runnable Release · Engineer handover | M14 | M15.1–M15.2 define the Windows ZIP and implement setup, startup and shutdown. M15.3–M15.4 add the package-root README.txt, user guides, proprietary license, third-party inventory and About. M15.5 verified the actual Windows release candidate in a fresh directory on the existing host. M15.6 consolidated candidate evidence for Engineer handover. M16.6 verified the published release and downloads. Independent clean-machine acceptance remains open. [Windows release architecture](windows-release.md) · [Release candidate and handover](windows-release-handover.md). |
| M15.4.1 Housekeeping · Approved | M15.4 approval | Engineer-approved license, Clear Cache, Workspace Reset and Factory Reset with confirmation, exclusive admission and restart recovery. |
| M16 Automation and Competition Submission · Automate | M15 | M16.1–M16.2 add reusable verification and packaging automation, Windows CI and the eight-stage evidence index. M16.3 verified the Windows candidate with an Engineer-approved conditional pass. M16.4–M16.5 prepared stable release materials and manual handover. M16.6 verified hosted Windows CI, the stable v1.0.0 release and both downloaded assets. Engineering delivery is complete. Competition submission remains pending. [Publication verification](../codex-evidence/07-ship/M16.6-task-log.md) [Automation](engineering-automation.md) · [Evidence index](../codex-evidence/README.md). |

~~~mermaid
flowchart LR
    M1 --> M2 --> M3 --> M4 --> M5 --> M6 --> M7 --> M8
    M6 --> M9
    M8 --> M10
    M9 --> M10
    M10 --> M11 --> M12 --> M13 --> M14 --> M15 --> M16
~~~

The competition evidence package requires a public GitHub repository, meaningful commits, AGENTS.md, automated tests, a Codex Evidence Pack and a runnable release or live application. Preserve evidence by lifecycle stage. Exclude confidential employer code, customer data and credentials. The planning estimate is approximately 3 January 2027, pending official confirmation. Review submission logistics before scheduling release and submission.

See [testing strategy](testing-strategy.md) and the [M4 evidence log](../codex-evidence/02-plan/M4-task-log.md).
