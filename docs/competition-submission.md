# Competition submission materials

## Project description

AI Business Analyst gives small business owners, startup teams and learners a local workspace for turning spreadsheets into evidence-backed decisions. It takes CSV and XLSX data from import and quality review through repeatable calculations and executive reporting. Users can trace findings back to the exact dataset version and calculation. Core analytics work without an AI connection.

## Features and architecture

The twelve-screen application covers workspace management, descriptive analytics, business KPIs, trends, BI workflows, an optional AI Consultant, executive reports and settings. The Next.js frontend calls a loopback Flask API served by Waitress on Windows. Python performs deterministic calculations. SQLite and managed local files persist dataset versions, evidence, reports and preferences. Optional Ollama or explicitly authorized OpenAI requests can interpret retrieved evidence. The agent limits tools to the selected workspace scope and checks supported claims before presenting them.

## How Codex was used

Codex converted the brief into scoped milestones, maintained the Figma workflow and architecture records, implemented the application and release tools, and investigated defects with synthetic fixtures and browser testing. The evidence preserves actual prompts, decisions, benchmark results, failed AI and recovery cases, and Engineer approval checkpoints. The final verification recorded 418 automated passes and an Engineer-approved conditional pass for the existing Windows candidate.

## References

- [Public GitHub repository](https://github.com/nilsankar-m5/ai-business-analyst)
- [Codex Evidence Pack and judging-criteria mapping](../codex-evidence/README.md)
- [Final verification report](final-verification-report.md)
- [Engineering automation](engineering-automation.md)
- [Planned stable release](https://github.com/nilsankar-m5/ai-business-analyst/releases/tag/v1.0.0) (pending publication)

Submission remains pending. Confirm the current organizer deadline, submission fields and complete licensing terms before filing. The five evaluation criteria are mapped to actual artifacts in the Evidence Pack.
