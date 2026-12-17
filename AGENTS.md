# AI Business Analyst engineering instructions

## Milestone workflow

- Work within this repository and the active milestone. Begin by inspecting repository state and relevant instructions. Preserve existing files, user changes and Git history.
- Follow the Build While Learning approach. Use strategic planning for objectives and scope, tactical planning for design and delivery choices, and operational planning for execution and verification.
- Track the eight lifecycle stages in order: Understand, Plan, Build, Test, Review, Document, Ship and Automate. Record confirmed requirements, proposals and open decisions. Flag ambiguities that affect scope or analytical correctness.
- Keep M1 documentation-only. Advance to the next milestone after human review. Run relevant application components, automated and integration tests, functional checks, and browser inspection or debugging when needed to verify behavior. Use isolated synthetic data, stop only the test services you start, and avoid redundant runs. Report what actually ran and prioritize correctness.

## Engineering and security

- Keep the core local-first. Core analytics must run without an AI connection. Preserve source datasets and let users review and correct inferred metadata.
- Never modify or overwrite user source files or protected imported copies. Transform only working DataFrames and write explicitly confirmed changes as new Parquet versions.
- Use deterministic Python calculations and controlled analytical tools. Validate analytical results before AI interpretation. Describe correlations and potential contributing factors without asserting unproven causation. Disclose insufficient evidence and require suitable data and validated methods for prediction. Humans make final decisions.
- Design for accuracy, privacy, security, modularity, maintainability, performance, token efficiency, visual consistency, reproducibility and clear error handling.
- Keep credentials, API keys, access tokens and confidential datasets out of Git and evidence artifacts. Use environment variables or approved local configuration for secrets. Use safe sample data in version control.
- Introduce optional cloud integrations only after core stability. Introduce vector databases or conventional RAG only when justified by a requirement.

- Follow the approved [system architecture](docs/system-architecture.md). Keep a modular Flask monolith with versioned REST, SSE for AI progress and validated results, and SQLite plus local filesystem persistence.
- Treat dataset text as untrusted. Scope every tool to the authorized project and dataset version. Require explicit authorization before sending business data to a cloud provider. Keep credentials out of ordinary application settings.

## Git and competition evidence

- Use the existing Git repository. For M12.6 and the remaining milestones, Codex handles implementation, verification, documentation and evidence preparation, including the central Git history entry and milestone task log.
- The Engineer performs Git staging, commits, pushes and remote synchronization. Codex must not stage, commit or push, or modify Git credentials, Git configuration or repository permissions.
- Build meaningful commit history and retain evidence for every lifecycle stage. Record actual objectives, prompts, verifiable model and reasoning settings, capabilities used, decisions, outcomes, review findings, checks, commit references and relevant screenshots. Mark missing evidence explicitly and never fabricate it.
- Maintain the public repository deliverables as the project progresses: source code, AGENTS.md, tests, Codex Evidence Pack and a runnable release or live application.
