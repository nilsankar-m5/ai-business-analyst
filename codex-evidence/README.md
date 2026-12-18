# Codex Evidence Pack

AI Business Analyst turns local CSV and XLSX data into reproducible profiles, analysis, and executive reports. Deterministic calculations and evidence are usable without an AI provider. The project distinguishes approved requirements, independent verification and pending release acceptance. [Project requirements](../docs/project-requirements.md) · [Repository history](git-history.md)

| Lifecycle stage | Records and decisions |
| --- | --- |
| **1. Understand** | [M1 prompt](01-understand/prompt.md) and [execution log](01-understand/task-log.md) record the problem, users, competition scope and local-first constraints. |
| **2. Plan** | [M2 design system](02-plan/M2-task-log.md), [M3 Figma screen implementation](02-plan/M3-task-log.md) and [M4 technical planning](02-plan/M4-task-log.md) record decisions from requirements to UI and architecture. [Figma specifications](../design/design-specification.md) · [Design exports](../design/exports) · [Figma screenshots](../design/screenshots) · [System architecture](../docs/system-architecture.md) |
| **3. Build** | [M5 foundation](03-build/M5-task-log.md), [M6 frontend](03-build/M6.5-task-log.md), [M7 data](03-build/M7.8-task-log.md), [M8 analytics](03-build/M8.8-task-log.md), [M9 AI providers](03-build/M9.8-task-log.md), [M10 AI engine](03-build/M10.9-task-log.md), [M11 BI](03-build/M11.8-task-log.md) and [M12 reports and settings](03-build/M12.6-task-log.md). [Build prompts, logs and screenshots](03-build) |
| **4. Test** | [M13 integration handover](04-test/M13.6-task-log.md) consolidates data integrity, integration and failure recovery. [M16.3 final verification](../docs/final-verification-report.md) · [M16.3 execution](04-test/M16.3-task-log.md) · [Test plan](../docs/system-integration-test-plan.md) · [Execution records and screenshots](04-test) |
| **5. Review** | [M14 engineering review](../docs/engineering-review.md) and [handover](05-review/M14.5-task-log.md) record findings, corrections and one paired 10,000-row synthetic benchmark. [Review artifacts](05-review) |
| **6. Document** | [M15 documentation and handover](06-document/M15.6-task-log.md) consolidates architecture, launchers, licensing, About, Housekeeping and verification. [README.txt](../README.txt) · [User guide](../docs/user-guide.md) · [Documentation evidence](06-document) |
| **7. Ship** | [Windows v1.0.0 candidate record](07-ship/windows-release-candidate.md) identifies the original candidate and its verified inventory. [Published release and downloaded asset verification](07-ship/M16.6-task-log.md) [Stable preparation and Git handover](07-ship/M16.4-M16.5-task-log.md) · [Release notes](../docs/release-notes-v1.0.0.md) |
| **8. Automate** | [M16.1–M16.2 prompt](08-automate/M16.1-M16.2-prompt.md), [implementation and verification log](08-automate/M16.1-M16.2-task-log.md), [command guide](../docs/engineering-automation.md) and [CI workflow](../.github/workflows/engineering.yml). |

## Review paths

- **Strategic** decisions prioritized a local-first, evidence-backed business workflow and optional AI. [Requirements](../docs/project-requirements.md)
- **Tactical** decisions turned those constraints into editable Figma screens and a Next.js/Flask/SQLite architecture with scoped analytical tools. [Figma generation](02-plan/M3-task-log.md) · [Architecture planning](02-plan/M4-task-log.md)
- **Operational** decisions used isolated synthetic fixtures, staged integration and documented recovery. Examples include [transition correction](03-build/M6.4.1-task-log.md), [historical evidence scope correction](04-test/M13.6-task-log.md), [writer-lock and file-integrity corrections](05-review/M14.4-task-log.md), and [recoverable Housekeeping](06-document/M15.4.1-task-log.md).
- **Privacy and analytical integrity** are documented in [security guidance](../docs/validation-and-security.md), [settings and privacy](../docs/settings-and-privacy.md) and the [agent claim validation record](03-build/M10.7-task-log.md). See the controlled and failed live cases in the [M13 AI results](04-test/M13.3-task-log.md).
- **Execution provenance** is recorded in each linked phase directory, including prompt files, task logs, screenshots and model or reasoning settings where observed. Some historical settings, durations and execution details are explicitly unavailable. [Central commit evidence](git-history.md)
- **Known limits** include native print-dialog acceptance, independent clean-machine acceptance, model-dependent live AI reliability, paid OpenAI inference, and deferred Google Drive, OAuth and storage relocation. Track final acceptance through the [release handover](../docs/windows-release-handover.md).

## Evaluation evidence

These weights come from the criteria supplied by the Engineer. This mapping documents evidence for review.

| Criterion | Supporting evidence |
| --- | --- |
| Lifecycle execution — 30 points | The eight stages above trace the original brief to reviewed implementation, runnable candidate and repeatable automation. See [roadmap](../docs/implementation-roadmap.md) and [Git history](git-history.md). |
| Codex fit — 25 points | Retained prompts, tool-assisted UI and backend checks, correction logs, and Engineer review boundaries. See [Figma iteration](02-plan/M3-task-log.md), [live agent verification](03-build/M10.8-task-log.md) and [automation log](08-automate/M16.1-M16.2-task-log.md). |
| Reasoning discipline — 20 points | Deterministic scoped evidence, withholding unsupported claims, isolated recovery checks and an explicitly bounded performance measurement. See [claim validation](03-build/M10.7-task-log.md), [integration](04-test/M13.6-task-log.md) and [review benchmark](05-review/M14.4-task-log.md). |
| Engineering craft — 15 points | Versioned data, original-byte integrity, recoverable deletion and reproducible verification commands. See [test plan](../docs/system-integration-test-plan.md), [Housekeeping](06-document/M15.4.1-task-log.md) and [engineering automation](../docs/engineering-automation.md). |
| Problem fit — 10 points | A business user can import, profile, analyze and export an evidence-backed report locally. See [user guide](../docs/user-guide.md) and [actual candidate verification](06-document/M15.5-task-log.md). |

The Engineer approved the final verification conditional pass. Hosted Windows CI passed 418 tests with zero failures and zero skips. The Engineer published the stable v1.0.0 release, and both public downloads were verified. Competition submission remains pending. [M16.6 completion](07-ship/M16.6-task-log.md) [Submission-ready materials](../docs/competition-submission.md) Preserve the public GitHub repository, meaningful commits, AGENTS.md, automated tests, this evidence pack and the runnable release for submission. Confirm current organizer instructions, any required submission links and the deadline before the Engineer submits. Complete competition licensing terms remain independently unverified. No judging score or result is recorded.
