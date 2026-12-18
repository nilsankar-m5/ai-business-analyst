# AI Business Analyst v1.0.0 final verification

**Stable release readiness: CONDITIONAL PASS, approved by the Engineer.** The tested candidate remains valid. Independent clean-machine acceptance and native print-dialog behavior remain unverified. The verified Windows candidate remains the same 361,290-byte archive with 158 files and SHA-256 `55c11eea7f959d49a27b5e42149bb8ecb5ec864de8dedae1303c3602a4a3949c`. The automated verifier matched the frozen inventory and current packaged source bytes. [Archive inventory](../codex-evidence/06-document/M15.5-archive-inventory.txt) · [Execution log](../codex-evidence/04-test/M16.3-task-log.md)

## Automated and released application

The full Windows run passed **418 automated tests** in total: 406 backend tests, seven frontend SSE parser tests and five packaging tests, with zero skips and zero failures. ESLint, dependency consistency and the production build passed. The backend run included the real Windows link, junction and locked-file scenarios. No product source changes were required by these checks.

The actual archive was installed in a new directory with spaces on the existing Windows machine. setup.bat installed the locked dependencies and built the frontend. start.bat opened the default Chrome browser after Waitress and Next.js were ready. An occupied loopback port and a duplicate start were refused. Launch before setup and setup without Python produced actionable errors and nonzero exit codes. stop.bat released the application ports and left the unrelated synthetic process alive.

The extracted app imported its bundled sales CSV, calculated revenue mean 70 with AI disconnected, generated a report and exported HTML, Markdown and JSON. An ordinary restart preserved the dataset, report and preferences. Clear Cache removed only eligible scratch data, Workspace Reset preserved preferences, and Factory Reset restored defaults. The bundled sample, external export and installed script matched prior bytes. The full regression suite exercised confirmation expiry, replay rejection, active-operation conflicts and journal recovery. Prior browser tests covered cancel-and-reopen and cross-tab invalidation. [Housekeeping verification](../codex-evidence/06-document/M15.4.1-task-log.md)

## Production browser verification

Chrome navigated all twelve screens and confirmed route indication, sidebar expansion and collapse, About v1.0.0 and approved license text, Escape dismissal and focus return. Home fit a 390-pixel viewport without horizontal overflow, and reduced-motion emulation suppressed the page entrance animation. An intercepted Home request showed its loading state, displayed a synthetic API error, and recovered through Retry. Chromium generated a valid 50,908-byte PDF from the exported report HTML. The native print dialog was outside the headless test. Browser route coverage was supplemented by the API and regression workflows, including controlled AI Consultant coverage.

The probe initially selected Settings About instead of the footer modal and invoked controls before hydration or without focusing the trigger. Correcting those test-harness assumptions produced a passing run with no captured browser errors. No application source or ZIP changes were needed. [About screenshot](../codex-evidence/04-test/M16.3-release-about.png) · [Narrow Home screenshot](../codex-evidence/04-test/M16.3-mobile-home.png)

## Analytical accuracy and scope

A separate fixture exercised CSV and multi-sheet XLSX import, worksheet selection, invalid-file and oversize rejection, original bytes and SHA-256, non-destructive deduplication, persisted evidence, and project, dataset and version isolation. The analytical probe compared observed values with expectations calculated from the fixture.

| Verification | Result |
| --- | --- |
| Descriptive statistics | Original sum 320. Deduplicated sum 300 and mean 50 with one missing observation. True zero and unavailable values were distinguished. |
| Gross profit margin | 50% with revenue denominator 300. |
| Trend and comparison | Monthly totals 60 and 240. Increase 180, or 300%. |
| Correlation, grouping and outliers | Pearson correlation 1.0, regional sums 30 and 270, and one flagged value of 200. |
| Chart and evidence | Chart points 60 and 240. Eleven analytical results retained evidence IDs. Historical results and original CSV/XLSX bytes survived restart. |
| Business intelligence | All four deterministic BI modules generated and reopened scoped snapshots without AI interpretation. |

## AI, security and privacy

Live local Ollama discovered the installed Granite 4.2 3B model. A short probe reached its 24-token output limit without producing an answer. A bounded concise retry completed with the expected `READY` response using 22 input and two output tokens. This verifies live provider connectivity and local inference. Controlled regression covers OpenAI, agent tool calling and fallbacks, unsupported-claim rejection, evidence, conversation persistence, provider failures, PTO continuation, cancellation and cloud authorization. No paid OpenAI call was made. A successful live analytical agent run was outside the new probe.

The production launch was loopback-only. A foreign-origin write was rejected without an allow-origin response. Full regression covered credential protection and redaction, unsafe tool requests, traversal, links and dataset scope. The exact source archive passed its file policy and privacy scan. npm and OSV reported zero matching advisories in the checked frontend tree and 41 pinned Python distributions. This does not constitute host, native library or general security certification. [npm audit](https://docs.npmjs.com/cli/v11/commands/npm-audit) · [OSV batch queries](https://google.github.io/osv.dev/post-v1-querybatch/)

## Acceptance limits

- **Medium, environment coverage.** No independent clean Windows machine or VM was available. The fresh extraction used existing tools and package caches.
- **Low, print acceptance.** Chromium PDF generation passed. Native print-dialog behavior remains unverified in the available browser harness.
- **Informational, optional AI coverage.** No live paid OpenAI inference was authorized. Live local model behavior depends on the model and available output budget.
- **Informational, publication requirements.** Independent verification of complete competition licensing terms remains open. Hosted CI subsequently passed 418 tests with no failures or skips, and both published release assets passed post-publication checks. [M16.6 verification](../codex-evidence/07-ship/M16.6-task-log.md)
