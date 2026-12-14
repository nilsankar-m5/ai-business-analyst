# AI Business Analyst project requirements

**M1 Understand · Nilsankar's Lab**

## Status and scope

This document records the requirements for the planned application. It covers the local workflow from dataset import through executive reporting and defines the evidence and delivery expectations. M1 delivers documentation. Application code, provider connections, Figma automation, dependency installation, testing of application behavior and release work belong to later milestones.

## Confirmed requirements

The project objective is to turn structured business data into evidence-based decision support across industries. Primary audiences are small business owners, startup founders, business managers and MBA students. Secondary audiences are business analysts, data analysts, consultants and researchers.

The initial application runs locally through a web browser without mandatory cloud hosting, registration or an external database. The selected stack is Next.js and JavaScript, Flask REST, Python and Pandas, Ollama, OpenAI API, Figma, Git and GitHub, and Markdown.

## Application Modules

Workspace:
- Home
- Data Import
- Data Explorer
- Data Quality
- Analytics Studio

Intelligence:
- AI Insights
- Root Cause Analysis
- Risk Assessment
- Opportunity Analysis
- AI Business Consultant

Management:
- Executive Reports
- Settings

Additional interface:
- AI Connection configuration panel

## Functional Requirements

- Import structured CSV and XLSX business datasets.
- Identify dataset structure, column types and relevant business context.
- Allow users to review and correct inferred dataset information.
- Detect missing values, duplicates, invalid values and potential outliers.
- Preserve original datasets.
- Generate appropriate descriptive statistics, KPIs and visualizations.
- Support dataset-dependent business analysis rather than restricting the application to a single industry.
- Generate evidence-based insights, potential contributing factors, risks, opportunities and recommendations.
- Allow users to ask natural-language questions about their business data.
- Support analytical tool calling through controlled Python functions.
- Validate analytical results before presenting AI-generated interpretations.
- Generate executive business reports.
- Support configurable Ollama and OpenAI providers.
- Keep core non-AI analytics functional without an AI connection.
- Introduce optional cloud integrations only after the core application is stable.

## AI Engineering Requirements

The AI Business Consultant must be capable of understanding user questions, identifying relevant dataset information, selecting appropriate analytical tools, obtaining calculated results and generating grounded answers.

Proposed AI capabilities include:

- LLM API integration
- Prompt engineering
- Context engineering
- Tool calling
- Structured outputs
- Conversation context management
- Context window management
- Analytical grounding
- Output validation
- Controlled multi-step agentic workflows

Python performs deterministic calculations. AI interprets verified analytical results. Agents orchestrate analytical workflows. Humans make final business decisions.

Do not present correlation as proven causation.

When the available data is insufficient, the AI must explicitly communicate that limitation instead of inventing information.

Predictive analysis must depend on suitable data and validated statistical methods.

Do not introduce vector databases or conventional RAG unless justified by actual requirements.

## UI/UX Requirements

Use a professional dark enterprise interface with a collapsible vertical sidebar, grouped navigation, top header and main workspace.

Approved color palette:

- Main background: #0B1120
- Sidebar and header: #111827
- Cards and panels: #172033
- Primary accent: #2563EB
- Primary text: #F8FAFC
- Secondary text: #94A3B8

The AI Connection panel should provide simplified provider configuration, connection status, testing and connection management.

Ollama model discovery should be considered. The final model-selection policy will be determined during tactical planning.

Use Figma for editable static UI designs. Interactive Figma prototyping is not required.

A local Figma design-generation plugin is proposed for the subsequent Plan stage. Do not implement it during this milestone.

## Engineering Principles

- Accuracy and analytical integrity
- Privacy and security
- Performance and token efficiency
- Modular architecture
- Maintainability
- Visual consistency
- Clear error handling
- Reproducibility
- Meaningful automated testing
- Human oversight

Never commit API keys, access tokens, confidential datasets or credentials.


## Non-functional requirements

- **Analytical integrity** — Keep deterministic calculations in Python. Verify results before interpretation, preserve source data, describe uncertainty and keep final decisions with users.
- **Privacy and security** — Support local operation, control the available analytical tools and keep credentials and confidential datasets out of Git and evidence.
- **Performance and token efficiency** — Manage context and avoid unnecessary data processing or model input. Set measurable budgets during planning.
- **Maintainability and reproducibility** — Use modular boundaries, meaningful automated tests, explicit errors, documented setup and verifiable evidence.
- **Usability and resilience** — Apply a consistent interface, let users correct inferred metadata, show provider connection state and keep non-AI analytics available without a provider.

## Proposals and unresolved decisions

| Area | Status and decision to resolve |
| --- | --- |
| Local data lifecycle | Decide dataset size limits, handling of multiple Excel sheets and CSV variants, storage, retention and treatment of derived data. Original datasets must be preserved. |
| Analytics | Define how business context, metrics and KPI candidates are selected, when analyses have sufficient data, and what constitutes validated predictive analysis. |
| AI orchestration | Decide approved tools, request and response schemas, result validation, conversation retention and limits for multi-step workflows. Listed AI techniques are proposed capabilities. |
| Provider behavior | Consider Ollama discovery. Determine model selection, connection test behavior, OpenAI data disclosure and configuration storage in planning. |
| Reporting | Define report contents, supported output formats and how reports reference evidence. |
| Design workflow | Editable static Figma designs are required. A local Figma design-generation plugin is proposed for Plan and excluded from M1. |
| Optional cloud | Google Drive API and OAuth 2.0 are future candidates, subject to core stability. |
| Packaging | A local GitHub Releases package is preferred. Decide supported platforms, package format and installation and verification steps. |
| Competition | Task brief is the source for M1. Verify current submission logistics separately before release planning. |

## Evidence and delivery


Preserve evidence across all eight lifecycle stages:

1. Understand
2. Plan
3. Build
4. Test
5. Review
6. Document
7. Ship
8. Automate

The public repository must ultimately include source code, meaningful Git commit history, AGENTS.md, tests, a Codex Evidence Pack and a runnable release or live application.

The preferred delivery approach is a runnable local application distributed through GitHub Releases with documented installation and startup instructions.

Preserve genuine evidence of Codex usage, including:

- Milestone objectives
- Actual prompts
- Actual model and reasoning settings
- Capabilities used
- Engineering decisions
- Implementation outcomes
- Review findings
- Verification and test results
- Git commit references
- Screenshots where appropriate

Never fabricate evidence, timestamps, model settings, test results or commit history.

