# AI Business Analyst

**Under development · M4 System Architecture**

A Nilsankar's Lab project for the GeeksforGeeks × OpenAI Build with Codex Challenge.

*Explore. Experiment. Discover.*

AI Business Analyst is a planned local-first application for understanding business performance, investigating potential contributing factors, finding risks and opportunities, and making informed decisions from structured business data.

It is designed primarily for small business owners, startup founders, business managers and MBA students. Business analysts, data analysts, consultants and researchers are secondary users.

## Planned capabilities

- Import CSV and XLSX files, review inferred dataset information and assess data quality while preserving original files.
- Explore datasets across industries using descriptive statistics, KPIs and visualizations appropriate to the available data.
- Generate evidence-based insights, examine potential contributing factors, assess risks and opportunities, and prepare executive reports.
- Ask business questions in natural language. The AI Business Consultant will use validated results from controlled analytical tools and disclose gaps in the evidence.
- Configure Ollama or OpenAI for AI features. Core analytics will work without an AI connection.

## Technology and delivery

The selected stack is Next.js with JavaScript, a Flask REST API, Python and Pandas for analytics, and Ollama and the OpenAI API for AI. Editable static UI designs will use Figma. Project documentation uses Markdown and version control uses Git and GitHub.

The initial target is a browser-based application running locally, with no required registration, cloud hosting or external database. A runnable local package through GitHub Releases is the preferred release approach.

## Architecture and planning

- Product and design [Project requirements](docs/project-requirements.md) · [Approved Figma specification](design/design-specification.md)
- System and implementation [System architecture](docs/system-architecture.md) · [Technology stack](docs/technology-stack.md) · [API specification](docs/api-specification.md) · [Project structure](docs/project-structure.md)
- Data and analytics [Data architecture](docs/data-architecture.md) · [Analytical engine](docs/analytical-engine.md)
- AI and security [AI architecture](docs/ai-architecture.md) · [Context and memory](docs/context-and-memory.md) · [Validation and security](docs/validation-and-security.md)
- Delivery and verification [Implementation roadmap](docs/implementation-roadmap.md) · [Testing strategy](docs/testing-strategy.md) · [M4 evidence log](codex-evidence/02-plan/M4-task-log.md)

[Project website](https://nilsankar.vercel.app/) · [GitHub repository](https://github.com/nilsankar-m5/ai-business-analyst)
