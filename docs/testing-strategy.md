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
