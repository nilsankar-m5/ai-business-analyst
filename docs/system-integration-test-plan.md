# M13 system integration test plan

## Objective and baseline

Verify that the assembled local application preserves data, calculations and authorization across boundaries and after restart. Use synthetic fixtures and isolated runtime roots. Prior milestones verified service and route behavior, 392 backend tests with one restricted filesystem-link skip passed separately on Windows, seven SSE parser tests, Chrome workflows and the frontend production build. The M13 checks establish which behaviors also work in a continuous end-to-end flow. [Architecture](system-architecture.md) · [Roadmap](implementation-roadmap.md) · [M7 evidence](../codex-evidence/03-build/M7.8-task-log.md) · [M8 evidence](../codex-evidence/03-build/M8.8-task-log.md) · [M12 evidence](../codex-evidence/03-build/M12.6-task-log.md)

## Dependencies and coverage

| Boundary | Previously verified | Integration question and failure scenario |
| --- | --- | --- |
| Next.js workspace → Flask REST | Health, route navigation, shared selectors, local origin policy | Is selected scope consistent across screens and after refresh? Check resource failure, stale responses and loading during a held request. |
| Flask → SQLite migrations and repositories | Migration replay, foreign keys, transactional writes | Do sequential migrations initialize an empty workspace and leave persisted active versions, results and historical evidence readable after stop and restart? |
| Import → managed files → quality | CSV/XLSX, worksheets, limits, duplicate consent, profiling, preview and activation | Can an imported dataset be profiled, cleaned and reanalyzed while both protected sources and historical versions survive? Reject excessive inputs, stale previews and cross-scope IDs. |
| Analytics Studio → analytical engine → saved evidence | Eight operations, calculation contracts, evidence persistence and chart renderers | Compare fixture outputs against hand-calculated values. Require typed filters, units and period boundaries, distinguish zero from undefined, and reopen historical results with exact evidence binding. |
| Managed AI provider → Agentic AI | Mocked adapters, cloud consent, validated claims, scoped tools, memory/PTO and SSE | Later harness should exercise disconnected states, provider failure, interruption, restart, cooperative cancellation and evidence-only publication. Avoid sending confidential data and require explicit cloud permission. |
| Analytical evidence → Business Intelligence → Executive Reports | Deterministic findings, optional validated interpretation, snapshot assembly and export | Later verify that one dataset version feeds BI then a saved report, stale and foreign findings remain excluded, and exports preserve provenance. Cover insufficient data and provider fallback. |
| Settings → imports, exports and cache | Preference persistence, safe confirmed cleanup, protected cache and links, Chromium PDF rendering | Later test settings after restart, live effects on a report and import, scope-safe cleanup and disclosure boundaries. Native print-dialog review remains open. |

## Execution and acceptance

The table records the original planned coverage. The execution summary below records the scope and outcome of the approved milestone briefs.

| Stage | Planned workflow | Acceptance |
| --- | --- | --- |
| M13.1 | Map boundaries, reusable checks, cross-module gaps and failure cases. | Each boundary has evidence, a proposed scenario and a measurable expected outcome. |
| M13.2 | Start isolated services. Import a duplicate-bearing CSV and a two-sheet XLSX, run quality and confirmed cleaning, then run eight operations over historical and active scopes. Restart services and check the five workspace routes in Chrome. | Fresh schema and local health succeed with AI disconnected. Matching expected values, warnings, filters and evidence. Original hashes and bytes match, state survives restart, and wrong scopes and stale tokens are rejected. |
| M13.3 | Exercise provider management, Agentic AI, evidence validation, SSE, memory and PTO using controlled responses. | Provider failures are sanitized. Authorization, scoped tools and bounded runs hold. Reopened conversations expose only validated results and recover according to documented semantics. |
| M13.4 | Run the analytical evidence → BI → Executive Reports path and test preferences and managed cleanup. | Deterministic findings remain available without AI. Report snapshots, all formats and evidence agree. Only eligible cache entries are removed after confirmation. Record native print-dialog result if executed. |
| M13.5 | Verify isolation, privacy, recovery, bounded workloads and representative accessibility behavior. | No protected writes or credential disclosures, controlled error responses, expected recovery, and measured timings on documented synthetic inputs. Disposition any accessibility or resource-limit findings. |
| M13.6 | Consolidate executed scenarios, affected regression results, release risks, Engineer review and evidence. | Each mandatory acceptance check passes or carries an explicit disposition. Outstanding blockers are listed before M14. Engineer owns Git staging, commits, pushes and synchronization. |

For any defect, record the reproducer, expected and observed behavior, cause, correction, regression coverage and final outcome. Keep providers disconnected unless a later brief authorizes a controlled test. Stop only processes started for verification. Preserve the Engineer’s data and credentials.

## M13.3 execution results

Chrome exercised the shared AI connection state, all four disconnected BI modules and AI Consultant with controlled responses. Saved BI results and supporting evidence reopened under their historical version after another version became active. The focused provider, agent, claim and BI regression passed 203 tests, and seven SSE parser tests passed. The controlled Consultant published mean revenue of 150. The single live Granite question also calculated 150, and claim validation withheld publication after a unit mismatch. The safe fallback was displayed. Synthetic originals passed byte and SHA-256 checks. The subsequent comprehensive production build passed during M13.4–M13.5. [M13.3 evidence](../codex-evidence/04-test/M13.3-task-log.md)

## M13.4–M13.5 execution results

The production-mode workflow verified a synthetic import through saved analytics and BI, historical executive report and evidence, three exports, standalone print invocation, persistent preferences and confirmed disposable-cache cleanup. After a deliberate API outage, Chrome recovered through Retry, and restarted services retained the project, active dataset version, saved results, conversation, report and preferences. Wrong scopes, malformed inputs, unsupported and oversized uploads, replayed confirmation, duplicate submission and a delayed stale response were exercised. Original source and protected cache bytes remained intact. The fresh production build, 392 backend tests and seven SSE tests passed. The restricted filesystem-link skip had previously passed on Windows. The native browser print dialog remains an Engineer acceptance item. [M13.4–M13.5 evidence](../codex-evidence/04-test/M13.4-M13.5-task-log.md)

## Final scenario disposition

| Status | Outcome |
| --- | --- |
| Passed in M13 | Local health and migrations, CSV/XLSX ingestion, quality and versioning, analytical values and evidence scope, controlled AI and PTO recovery, all four BI modules, report generation and exports, settings and safe cleanup, persistence, outage recovery, duplicate submission and stale response protection. |
| Live claim validation failed | Ollama Granite calculated the expected mean of 150.0. The initial candidate was malformed and its correction supplied a mismatched unit. The application withheld the claim and showed insufficient evidence. |
| Skipped in the restricted suite | One filesystem-link case. The same case previously passed separately on Windows during M12. |
| Previously verified | Chromium generated PDF in M12. M13 verified the standalone report and print-button invocation. |
| Pending or deferred | Native print-dialog acceptance awaits the Engineer. Paid OpenAI inference was outside the run. Google Drive, Google OAuth and storage relocation remain deferred. The approved regression covered representative workloads and browser checks. A dedicated performance or accessibility audit was outside that run. |

The full M13.5 regression passed 392 backend tests and seven SSE parser tests, along with ESLint, dependency checks, whitespace validation, a fresh production build and a production Chrome smoke test. M13.6 reviewed the existing evidence and prepared the Engineer's Git handover. [Consolidated M13 evidence](../codex-evidence/04-test/M13.6-task-log.md)
