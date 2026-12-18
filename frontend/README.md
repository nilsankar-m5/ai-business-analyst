# AI Business Analyst frontend

The Next.js design system, persistent application shell and all twelve [routes](../docs/project-structure.md) remain available. Home shows live backend and SQLite health, project and dataset counts, and recent projects. Data Import supports local CSV and XLSX uploads, worksheet selection and import retries. Data Explorer shows paginated records, versions, profiles and semantic role controls. Data Quality shows findings and reviews cleaning before writing a new version.

Project, dataset and version selections carry across workspace screens and survive refresh. Analytics Studio executes local Flask analyses for that explicit dataset version. Its configuration changes with the operation, and results show observations, warnings and expandable evidence. The chart panel renders backend specifications using Recharts and accessible box and heatmap views. Saved analyses can be reopened from the selected dataset without changing its active version. AI Insights, Root Cause, Risk Assessment and Opportunities generate and reopen scoped BI reports with expandable evidence. Reports generates and reopens immutable snapshots from saved analytics and BI results for the selected dataset version. It supports evidence inspection, confirmed report deletion, HTML, Markdown and JSON downloads, and printing the standalone report through the browser. Settings also persists export and upload preferences and provides managed storage, confirmed disposable-cache cleanup, privacy and About views. The AI Connection flyout and Settings use the same backend state as the sidebar and Home. They support Ollama and OpenAI, credential modes, automatic model selection and fixed JSON/SSE diagnostics. OpenAI diagnostics need explicit authorization each time. The Nilsankar’s Lab footer opens in a separate tab.

Follow the [repository setup](../README.md#development-setup) to run Next.js and Flask. The route template starts the 0.9-second page entrance on navigation. The sidebar and header remain mounted, and reduced-motion preferences disable the entrance.

Run `npm run lint` and `npm run build` from this directory. See the [design specification](../design/design-specification.md), [API contract](../docs/api-specification.md) and [M7.6–M7.7 verification](../codex-evidence/03-build/M7.6-M7.7-task-log.md).

## AI Consultant

The Consultant uses the shared workspace selection and managed AI connection. Conversation and message history are loaded from the local API. The browser subscribes to scoped execution progress and fetches validated findings and evidence separately. Use **Stop execution** to request a cooperative stop. Closing or changing routes ends browser reception. Refresh an execution after a network interruption and use **Continue Response** only when a deferred checkpoint is eligible.

## Integration verification

The M13 production smoke test covered initialization, health connectivity, navigation, report exports, persisted preferences, API outage recovery and stale report responses. Analytics Studio uses the saved row's original dataset version when reopening historical evidence. Browser print invocation passed. Native print-dialog acceptance remains open. [M13 verification and handover](../codex-evidence/04-test/M13.6-task-log.md)

## Production mode and application version

With frontend dependencies and loopback configuration in place, run `npm run build` and `npm run start` from `frontend`. Start the production API from `backend` with `.venv/Scripts/python.exe production.py`. The separate development commands remain `npm run dev` and `.venv/Scripts/python.exe app.py`. [Root setup instructions](../README.md#development-setup)

Next.js embeds the authoritative [root VERSION file](../VERSION) at build time. The footer and Settings About display it even while the backend is unavailable. When the version changes, rebuild the frontend and restart Flask to refresh health and About API responses. The planned v1.0.0 remains pending M15 acceptance. [M14 handover](../codex-evidence/05-review/M14.5-task-log.md)

## Engineering checks

Run the shared [engineering automation commands](../docs/engineering-automation.md) for local lint, SSE tests and production build. The [Codex Evidence Pack](../codex-evidence/README.md) links the development and release verification records.
