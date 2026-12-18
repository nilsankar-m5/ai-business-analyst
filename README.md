# AI Business Analyst

**Under development · M11 Business Intelligence verified and Engineer-approved**

A Nilsankar's Lab project for the GeeksforGeeks × OpenAI Build with Codex Challenge.

*Explore. Experiment. Discover.*

AI Business Analyst is a planned local-first application for understanding business performance, investigating potential contributing factors, finding risks and opportunities, and making informed decisions from structured business data.

It is designed primarily for small business owners, startup founders, business managers and MBA students. Business analysts, data analysts, consultants and researchers are secondary users.

## Current implementation

The local frontend includes all twelve application routes. Home shows live Flask and SQLite health and project and dataset counts. The workspace imports CSV and XLSX files, browses protected datasets and their versions, and lets users review profiles, quality findings and proposed cleaning. Confirmed cleaning writes a new version with optional activation and preserves the source checksum. Generated reports and cloud storage integrations remain planned. See the [M7 verification and approval](codex-evidence/03-build/M7.8-task-log.md).

The backend analytical engine calculates descriptive statistics, business KPIs, historical trends, period and group comparisons, correlations, and potential outliers for explicit dataset versions. It also prepares chart-ready data. It returns structured evidence and runs locally without an AI provider. Analytics Studio runs these operations on imported datasets, renders backend chart specifications, and reopens saved analyses with their original dataset version and evidence. See the [M8 verification and approval](codex-evidence/03-build/M8.8-task-log.md).

The AI Connection panel and Settings configure Ollama or OpenAI, select a compatible model and optionally remember an OpenAI key with Windows DPAPI. Home and the sidebar show live connection state. A fixed synthetic diagnostic supports JSON or streaming output. Every OpenAI diagnostic and Consultant request needs separate authorization. Data management and analytics run independently of the AI connection. See the [M9 verification and approval](codex-evidence/03-build/M9.8-task-log.md).

AI Consultant runs scoped analytical tools, persists local conversations, streams execution progress, and presents validated findings with supporting evidence. See the [M10 verification and completion evidence](codex-evidence/03-build/M10.9-task-log.md).

AI Insights summarizes observed performance and data quality. Root Cause Analysis examines changes, related segments and associations that warrant investigation. Risk Assessment applies explicit thresholds to observed signals. Opportunity Discovery compares groups and can illustrate hypothetical gap closure. Each module saves evidence-backed findings for the selected dataset version. Deterministic BI works offline, and optional AI interpretation requires a managed connection. See the [M11 verification evidence](codex-evidence/03-build/M11.8-task-log.md).

Reports assembles immutable executive snapshots from saved analytical and BI results for a selected dataset version. It supports evidence inspection, HTML, Markdown and JSON downloads, and browser printing. Settings manages persistent report and upload preferences, local storage inventory, and confirmed disposable-cache cleanup. [Executive report documentation](docs/executive-reports.md) · [Settings and privacy documentation](docs/settings-and-privacy.md) · [M12 verification and handover](codex-evidence/03-build/M12.6-task-log.md)

## Planned capabilities

- Explore datasets across industries using descriptive statistics, KPIs and visualizations appropriate to the available data.
- Generate evidence-based insights, examine potential contributing factors, assess risks and opportunities, and prepare executive reports.

## Technology and delivery

The selected stack is Next.js with JavaScript, a Flask REST API, Python and Pandas for analytics, and Ollama and the OpenAI API for AI. Editable static UI designs will use Figma. Project documentation uses Markdown and version control uses Git and GitHub.

The initial target is a browser-based application running locally, with no required registration, cloud hosting or external database. A runnable local package through GitHub Releases is the preferred release approach.

## Development setup

For the planned Windows ZIP release, see [README.txt](README.txt), the [Windows installation guide](docs/windows-release.md), the [user guide](docs/user-guide.md) and [troubleshooting](docs/troubleshooting.md). The release workflow uses `setup.bat`, `start.bat` and `stop.bat`.

Settings → Housekeeping provides Clear Cache, Workspace Reset and Factory Reset. Back up or export important data before confirming an irreversible reset. [Housekeeping and local data](docs/user-guide.md#workspace-and-backup)

Copyright © 2026 H Nilsankar Singha. All rights reserved. The Engineer approved the [proprietary application license](LICENSE) and found no explicit mandatory open-source condition in the competition requirements reviewed. Independent verification of the complete competition terms remains unavailable. [Third-party notices and dependency inventory](THIRD-PARTY-NOTICES.md)

Use Windows PowerShell with Node.js 24.22.1, npm 12.2.3 and Python 3.14.9, the versions verified for this checkpoint.

In a terminal at the repository root, create the backend virtual environment and start Flask.

~~~powershell
Set-Location backend
py -3.14 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe app.py
~~~

Flask listens at http://127.0.0.1:5000. Startup initializes the runtime storage directories and SQLite database under the repository's ignored storage directory. The diagnostic endpoint is http://127.0.0.1:5000/api/v1/health.

For a production-mode local run, start Waitress from `backend` with `.venv/Scripts/python.exe production.py` and start the built frontend with `npm run start` from `frontend`. Waitress listens on `127.0.0.1:5000`. The Flask command above remains the development entry point. [Waitress deployment guidance](https://flask.palletsprojects.com/en/stable/deploying/waitress/)

In a second terminal at the repository root, configure and start the frontend.

~~~powershell
Set-Location frontend
npm ci
Copy-Item .env.example .env.local
npm run dev
~~~

Copy the template only when creating a new local configuration. Open http://127.0.0.1:3000 to open the workspace. Home shows the backend and database status. The API base URL is public browser configuration and should contain only the loopback URL. Runtime datasets, databases, secrets and private environment files stay local.

For verification, run `.venv/Scripts/python.exe -m pytest -q` from backend and `npm run lint` from frontend. Run `npm run build` with the Next.js development server stopped. See the [M5 verification log](codex-evidence/03-build/M5-task-log.md).


## Architecture and planning

- Product and design [Project requirements](docs/project-requirements.md) · [Approved Figma specification](design/design-specification.md)
- System and implementation [System architecture](docs/system-architecture.md) · [Technology stack](docs/technology-stack.md) · [API specification](docs/api-specification.md) · [Project structure](docs/project-structure.md)
- Data and analytics [Data architecture](docs/data-architecture.md) · [Analytical engine](docs/analytical-engine.md)
- AI and security [AI architecture](docs/ai-architecture.md) · [Context and memory](docs/context-and-memory.md) · [Validation and security](docs/validation-and-security.md)
- Delivery and verification [Implementation roadmap](docs/implementation-roadmap.md) · [Testing strategy](docs/testing-strategy.md) · [M4 evidence log](codex-evidence/02-plan/M4-task-log.md)

[Project website](https://nilsankar.vercel.app/) · [GitHub repository](https://github.com/nilsankar-m5/ai-business-analyst)

### AI Consultant

Import a dataset, select its version and connect an eligible AI model through **AI Connection**. Open **AI Consultant** to create or reopen a dataset conversation, ask a question, watch analytical progress and inspect supporting evidence. Findings are presented after evidence validation. Conversations and completed runs are stored locally. A deferred response can offer **Continue Response** when its original model is connected. OpenAI requests require fresh approval before transmitting relevant business context.

## System integration verification

M13 verified isolated data-to-report workflows, historical evidence, controlled AI, restart persistence, API outage recovery and request isolation. The fresh production build and Chrome smoke checks included the saved analytical result scope correction. The live Ollama claim was withheld after validation failed, and native print-dialog acceptance remains open. [M13 verification and handover](codex-evidence/04-test/M13.6-task-log.md)

## Application version

See the repository-root [VERSION](VERSION) file for the planned application release version. Flask reads it on startup. Next.js embeds it in the footer and Settings About at build time, so both display it with a `v` prefix without a backend connection. Health and the About API return the same source value. The frontend package manifest's version identifies that internal package.

For a future release, update `VERSION` according to Semantic Versioning, add the corresponding [changelog entry](CHANGELOG.md), restart the backend, and rebuild the frontend. Derive the release tag and package metadata from the same file, then verify the footer, Settings and both API endpoints agree. The first release remains pending M15 acceptance.

The Windows production launcher, scoped BI reuse, storage recovery and version displays were verified in M14. The planned v1.0.0 still awaits clean-machine Windows acceptance and release inventory and notices. [M14 findings and Git handover](codex-evidence/05-review/M14.5-task-log.md)
