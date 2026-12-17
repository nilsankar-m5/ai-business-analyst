# Testing strategy

This plan defines future acceptance checks. M4 is limited to static documentation verification.

## Automated checks planned

Use Pytest, deterministic fixtures, temporary directories and isolated SQLite databases. Inject mocked providers, clocks and transport failures. Use fixture datasets with hand-calculated expected results and known missing values. Gate merges on relevant reproducible checks, with the integrated suite required in M13.

| Type | Scenarios and expected behavior |
| --- | --- |
| Unit · ingestion | Valid CSV/XLSX, delimiters, worksheet choices and stable pagination. Reject malformed files, unsupported types, invalid required metadata and oversized content. Report missing and malformed cells. |
| Unit · analytics | Hand-check KPIs, denominators, periods, trends, grouping, numerical tolerance and units. Invalid requests yield typed errors. Insufficient sample and zero denominators yield explicit limitations. |
| Unit · schema and evidence | Reject invalid Pydantic payloads, fabricated evidence IDs, unsupported values and inconsistent datasets, filters or stale versions. |
| Integration · data | Confirm import, original checksum preservation, correction, preview and approved cleaning, version lineage, stale cache handling and rollback after interrupted writes. |
| Integration · API and AI | Verify JSON contracts, multipart uploads, scoped downloads, SSE event order, terminal outcomes, provider connection failures, cancellation, timeouts and offline analytics. |
| AI validation | Exercise unsupported causal claims, prompt injection in dataset text, unauthorized tools, repeated identical calls, round/tool limits and corrective regeneration. Failed validation delivers verified analytical fallback. |
| AI context | Test context overflow, preserved instructions, isolated retrieval, summary authority, deletion and PTO continuation. Include mid-section cutoff, unsupported finish signals, exhausted budgets and no unexpected cloud retry. |
| Security | Test cross-project object IDs, traversal, invalid origins, provider endpoint controls, cloud consent, secret redaction and credential protection in logs, settings and exports. |
| Performance | Benchmark import, profiling, paging, analytical execution, memory pressure, cancellation latency and parallel SSE worker capacity. Record hardware and fixture sizes. Establish measurable thresholds during implementation. |

## M7.4–M7.5 backend verification

The synthetic backend workflow imports a dataset, asserts profiling and quality results, previews transformations, confirms a new Parquet version, reopens and profiles that version, and verifies the original SHA-256. Tests also inject publication failure and stale or replayed confirmations while using isolated SQLite and storage. See the [M7.4–M7.5 log](../codex-evidence/03-build/M7.4-M7.5-task-log.md).

## Manual acceptance

- Run the Windows release on a clean environment with documented prerequisites. Verify setup, startup, health and offline core workflows.
- Compare approved Figma states with browser layout, keyboard focus, workspace navigation, collapsed sidebar, data and AI Connection flows.
- With explicit approval, use safe fixture data for live provider checks. Verify the discovered active model, connection failure behavior, cloud authorization, cost limits and cancellation.
- Review report provenance and uncertainty disclosure. Confirm exported files reopen and private runtime content is excluded from the release.
- Record platform, version, fixture, outcome and relevant screenshots. Keep live verification and mocked results separately identified.

See the [roadmap](implementation-roadmap.md), [API specification](api-specification.md) and [security design](validation-and-security.md).

## M8.1–M8.3 backend verification

The full backend suite passed 115 tests including the 73-test M7 baseline. The analytics integration test imports synthetic CSV through M7, verifies independently computed statistics and gross margin, inspects an unavailable KPI and reproducible evidence, activates a separate child version, and checks the original bytes and checksum. See the [execution log](../codex-evidence/03-build/M8.1-M8.3-task-log.md).

## M8.4–M8.5 backend verification

All 149 backend tests passed, including the 115-test baseline. The isolated import workflow verified time buckets, period changes, pairwise correlation, group metrics, potential outliers and chart evidence. It compared repeat results, loaded an explicit original version after activating a separate child, and matched the protected source SHA-256. See the [execution log](../codex-evidence/03-build/M8.4-M8.5-task-log.md).

## M8.6–M8.7 integration verification

The complete backend suite passed 155 tests. ESLint and one production build passed. Isolated Chrome verification covered dataset import, all seven analytical operations, all eight chart types, evidence, historical versions, refresh, Flask restart and retry, and reduced motion. See the [execution log and synthetic screenshots](../codex-evidence/03-build/M8.6-M8.7-task-log.md).

## M9.1–M9.3 provider verification

The complete backend suite passed 208 tests, including the 155-test M8 baseline. The OpenAI SDK used an HTTP mock with synthetic credentials and no cloud traffic. Ollama mocks cover endpoint policy, capability metadata, payloads, NDJSON segmentation and interrupted streams. The existing live Ollama service also completed one small non-streamed request and one small streamed request with an installed text model. See the [execution log](../codex-evidence/03-build/M9.1-M9.3-task-log.md).

## M9.4–M9.5 verification

The complete backend suite passed 233 tests, including the 208-test baseline. It exercised actual Windows DPAPI protection and recovery with a synthetic credential, injected replacement failures, checked deterministic model requirements and ranks, and verified lifecycle isolation and mocked OpenAI model listing. The corrected live managed Ollama check selected `llama3.2:3b`, returned READY, and preserved the name/digest inventory across disconnect. See the [execution evidence](../codex-evidence/03-build/M9.4-M9.5-task-log.md).

## M9.6–M9.7 AI REST and browser verification

The full backend suite passed 249 tests, and all four frontend SSE parser tests passed. Dependency consistency, ESLint and the production build passed. Chrome exercised real Ollama through JSON and SSE, mocked OpenAI, credential retention and removal, frontend reception interruption, Flask restart, and core analytics while disconnected. See the [execution evidence and screenshots](../codex-evidence/03-build/M9.6-M9.7-task-log.md).

## M10.1 agent contract verification

Fifteen focused contract and state tests passed. The complete backend suite passed 264 tests, including the 249-test baseline. The tests cover trusted scope, normalized errors, transitions, terminal-state protection, counter and budget representation, evidence references and JSON round trips. See the [execution evidence](../codex-evidence/03-build/M10.1-task-log.md).

## M10.2 analytical tool verification

The complete backend suite passed 293 tests, including the 264-test baseline. Tests exercise all ten registered tools, scope and argument validation, in-scope evidence retrieval, unchanged workspace history, response limits, normalized failures and preserved source integrity. Synthetic executor calculations were compared directly with the analytical engine. See the [execution evidence](../codex-evidence/03-build/M10.2-task-log.md).

## M10.3 and M10.4 orchestration verification

Focused tests exercise native and structured tool workflows, provider message order, usage and budget estimates, context trust and source integrity, scope and evidence retrieval, oversized observations, limits, retry and cancellation boundaries. Mocked cloud generation verifies the connection authorization and pinning rules. Live Ollama results are recorded separately. [M10.3–M10.4 execution evidence](../codex-evidence/03-build/M10.3-M10.4-task-log.md).

## M10.5 and M10.6 memory and continuation verification

Synthetic tests exercise migration replay, scoped message and summary persistence, rollback, historical version handling, deletion and evidence survival. Deterministic mocked PTO tests cover clipped native text, truncated structured envelopes, repeat detection, tool-attempt protection, interrupted or unknown termination, timeout and cancellation, cloud authorization, and recovery of deferred checkpoints after reopening SQLite. A separate bounded live Ollama experiment verifies provider-reported output exhaustion and the corresponding checkpoint and continuation boundaries. [Execution evidence](../codex-evidence/03-build/M10.5-M10.6-task-log.md).

## M10.7 claim-validation verification

Synthetic tests cover saved evidence identity, project and immutable-version scope, checksum, revision, metric selection, periods, filters, units, denominators and numerical rounding. Orchestration tests exercise unsupported claims, safe fallback, a single corrective request, cloud authorization, separation of candidate and validated memory, and complete claim validation after PTO. The live Ollama outcome is recorded separately from the mocked tests. [Execution evidence](../codex-evidence/03-build/M10.7-task-log.md).

## M10.8 agent integration verification

Backend tests exercise lifecycle, admission, single-execution limits, publication, evidence scope, cancellation and resume. Browser parser tests cover fragmented UTF-8, request identity, sequence, malformed events, unexpected content and interruption. Isolated browser runs exercise the workspace routes, a controlled analytical provider, and the existing local Ollama service. [M10.8 execution evidence](../codex-evidence/03-build/M10.8-task-log.md).

## Shared BI and AI Insights verification

M11.1–M11.2 tests use isolated SQLite and synthetic financial and non-financial datasets. They cover result and evidence retrieval, immutable versions, cross-project isolation, checksum verification, explicit and ambiguous mappings, missing data, temporal and group values, anomalies, bounded authorized interpretation, unsupported claims and provider failure. The live Ollama result is recorded separately from successful mocked interpretation. [M11.1–M11.2 verification evidence](../codex-evidence/03-build/M11.1-M11.2-task-log.md).

## M11.3–M11.5 BI verification

Synthetic verification covers reconciled additive change, non-additive segment movements, unavailable comparisons, Pearson association, direction and threshold handling, and hypothetical benchmarking in both metric directions. Shared tests cover historical AI Insights snapshots, result and evidence ownership, source integrity, safe provider failure and cloud authorization. Mocked model responses verify bounded interpretation without relying on live output. [Execution evidence](../codex-evidence/03-build/M11.3-M11.5-task-log.md).

## M11.6–M11.7 BI integration verification

Route tests cover all four modules, versioned lookup and paging, evidence ownership, invalid and empty inputs, thresholds, both scenario directions, AI admission, explicit cloud consent, and graceful interpretation failure. Chrome verification uses a separate Flask runtime, temporary dataset storage and a synthetic import. The live Ollama experiment is recorded separately from mocked interpretation. [Execution evidence](../codex-evidence/03-build/M11.6-M11.7-task-log.md).

M11.8 carried forward the 373 passing backend tests, seven SSE parser tests, frontend production build and Chrome verification of all four BI screens. Mocked interpretation passed. Live Ollama exhausted its output reservation and returned the deterministic fallback. See the [M11 completion record](../codex-evidence/03-build/M11.8-task-log.md).

## M12.1–M12.2 report verification

Synthetic tests cover selection and consolidation, value and evidence consistency, missing inputs, semantic deduplication, incompatible scopes and periods, archive reopening, scoped deletion, opt-in validated interpretation and escaped exports. The source dataset checksum remains protected. HTML print styles are covered through backend output checks. Browser print and PDF rendering belong to the frontend integration. [Execution evidence](../codex-evidence/03-build/M12.1-M12.2-task-log.md).

## M12.3 settings and storage verification

Synthetic fixtures verify preference defaults, rollback-safe updates, database reopening, export formatting and privacy, upload enforcement, storage accounting, stale-cache confirmation, traversal and link defenses, source integrity and managed credential compatibility. [Execution evidence](../codex-evidence/03-build/M12.3-task-log.md).

## Executive Reports and Settings integration

REST contract tests use synthetic data and temporary storage. They cover scoped report and evidence access, immutable snapshots, downloads, confirmed deletion, persisted preferences, upload enforcement, and confirmed cache cleanup. Service regression tests cover redirected filesystem entries, credential separation and source integrity. Chrome verification uses isolated local services and a synthetic workspace. The M12 run exercised report creation, evidence inspection, saved report reopening, attachment downloads, print-button invocation, preference refresh and managed cleanup. Chromium produced a PDF from the standalone document. The native print dialog awaits manual review. [M12.6 verification summary](../codex-evidence/03-build/M12.6-task-log.md).

## M13 system integration

Use the [system integration test plan](system-integration-test-plan.md) to sequence scenarios and distinguish prior milestone results from new checks. The M13.2 verification uses a synthetic CSV and a two-sheet XLSX. It exercises initialization, import, profile and quality, confirmed version creation, eight analytical operations, scope rejection, restart and Chrome navigation. [M13.1–M13.2 evidence](../codex-evidence/04-test/M13.1-M13.2-task-log.md)

M13.6 carried forward the full M13.5 regression with 392 backend passes and one restricted filesystem-link skip previously passed on Windows, seven SSE parser passes, ESLint, dependency and whitespace checks, and a fresh build with production Chrome. Controlled provider validation, PTO and checkpoint recovery passed. The live Ollama calculation matched the expected mean and the claim was withheld. [Consolidated results and acceptance items](../codex-evidence/04-test/M13.6-task-log.md)

## M14.4 focused production checks

Use isolated storage and the Waitress launcher to verify loopback binding, health, CORS, a representative saved analysis, and SSE progress through completion and cancellation. Keep an SSE connection open while exercising health and the cancellation endpoint. Check startup recovery using known staging and preserved final artifacts. Confirm independent BI evidence equality and frame-load counts with the 10,000-row synthetic fixture. Verify version displays and sidebar controls using the production frontend, including reduced motion and backend outage. [M14.4 task log](../codex-evidence/05-review/M14.4-task-log.md)

The final M14.4 regression returned 396 backend passes and one restricted filesystem-link skip that passed separately on Windows. Seven frontend SSE tests, ESLint, dependency and whitespace checks, the fresh production build and production Chrome passed. Waitress served health, CORS and representative REST requests and maintained SSE delivery while a separate request cancelled a controlled run. M14.5 reused these results. Peak memory, concurrency and cold-start performance remain unmeasured. [M14 handover](../codex-evidence/05-review/M14.5-task-log.md)
