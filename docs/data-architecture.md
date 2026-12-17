# Data architecture

## Implemented in M7.1–M7.3

The application never modifies the user's source file or the protected imported copy. The importer reads the caller's binary stream, writes an exclusive staging copy while calculating SHA-256, validates and parses the staged copy, and publishes the preserved CSV/XLSX under a generated dataset ID. Transformations must operate on a working DataFrame. Explicitly confirmed frames can be saved as new Apache Parquet versions. Earlier versions remain addressable, and activation is explicit.

~~~mermaid
flowchart LR
    Input["CSV or XLSX stream"] --> Stage["Bounded staging and SHA-256"]
    Stage --> Parse["Validate and parse into a working DataFrame"]
    Parse --> Publish["Publish source and register initial version"]
    Publish --> Work["Independent working DataFrame"]
    Work --> Confirm["Explicit user confirmation"]
    Confirm --> Version["New Parquet version"]
~~~

## Schema and scope

| Table | Responsibility |
| --- | --- |
| schema_migrations | Applied migration versions and timestamps |
| projects | Project IDs, names and creation/update timestamps |
| datasets | Project membership, original filename, source key, size, checksum, resolved parse settings, worksheet and active version |
| dataset_versions | Immutable artifact keys, ordinal, parent, checksum, size, format, dimensions and creation time |
| dataset_columns | Version-scoped column position, name, inferred type and creation time |

The sqlite3 runner executes migration statements and records their versions in one writer transaction. Startup reuses the current database and leaves existing rows intact. Every connection enables foreign keys, and initialization retains WAL. A deferred composite foreign key restricts the active version to its dataset. The parent version foreign key restricts a derived version to a same-dataset parent. Repositories use parameterized SQL and scope lookups by project. Additional future entities include analysis results, conversations, messages, reports and settings.

## Validation and configured defaults

| Limit | Default |
| --- | --- |
| Source file bytes | 100,000,000 (100 MB decimal), inclusive |
| Multipart overhead allowance for the future endpoint | 1,000,000 bytes, separate from the file limit |
| XLSX archive expansion | 128,000,000 bytes, up to 2,048 ZIP members, and a 250:1 per-member ratio |
| Data rows and columns | 250,000 data rows and 512 columns. XLSX coordinates also check the header row. |
| Working memory estimate | 128,000,000 bytes |

Override limits through ImportLimits. CSV defaults to UTF-8 with optional BOM and recognizes BOM-marked UTF-16. Explicit encoding overrides include CP1252 and Latin-1. Delimiters are comma, semicolon, tab and pipe. Invalid inputs receive structured validation errors. The importer requires unique non-empty headers and at least one data row. XLSX validation checks archive contents and worksheet dimensions before opening the workbook. It uses cached cell values only, disables external links, and requires explicit selection for worksheets when more than one is available. Formula cells without cached values can be blank.

## Storage, integrity and recovery

- Protected sources are stored in storage/datasets/original/<dataset_id>/source.csv or source.xlsx. Parquet versions use storage/datasets/processed/<dataset_id>/<version_id>.parquet. Display filenames never define paths. The service rejects traversal, symbolic links and junctions in managed artifact paths.
- Source checks read through a read-only stream. Working DataFrames are independent objects. Parquet reads verify SHA-256 and check metadata before decoding. Identical uploads are reported within the project, with a separate same-parse flag covering format and resolved options. The caller explicitly opts in to a separate import.
- Publication syncs staged file contents and uses an atomic same-directory rename with an existence guard under the SQLite writer lock. SQLite metadata commits after file publication. Failure rolls back metadata and removes the unpublished artifact. The recovery operation acquires the same lock and cleans only recognized unregistered artifacts and staging files, preserving committed artifacts and unrelated files. An interrupted write may leave temporary artifacts until recovery runs.
- The lock spans staging and parsing in this implementation. The production launcher runs the staging-only recovery mode before accepting traffic. It preserves registered artifacts and all final files, including unregistered final files that need a separate disposition. Original CSV and XLSX files are parsed through the verified stream and checked again before the parsed result is returned. Memory caps bound observed structures and estimates. Concurrency tuning, retention and quotas remain open.

## Profiling, quality and cleaning in M7.4–M7.5

DatasetQuality loads the scoped source version through the verified storage service. Profiles include actual dimensions, estimated memory, null/blank and exact-duplicate counts, physical/logical types, distinct counts, bounded category frequencies, finite-only statistics and UTC date ranges. Standard deviation uses the sample definition and quartiles use linear interpolation. Undefined statistics are null. Roles are suggested from name tokens or observed structure and can be corrected per version through semantic_role. A correction does not rewrite the artifact and does not propagate automatically to derived versions.

Quality issues report a count, affected column when applicable, severity, rationale and recommended action. Exact repeated rows are counted after the first occurrence. Blank and whitespace-only strings count as missing. Text case variants use trimmed case-folding. Mixed types, duplicate identifiers, constant columns and outliers are context-dependent; the outlier rule uses 1.5-IQR fences on at least four finite values and requires positive IQR. Type expectations based only on inferred roles may produce potential issues. Counts can overlap. No quality score is calculated.

Cleaning accepts an ordered Pydantic-validated batch of one to twenty operations. The service supports row deduplication and missing-value removal, constant fill, mean/median/mode imputation, trimming, case changes, replacement, type conversion, column rename and column removal. Invalid types, ambiguous mode, lossy integer conversions and operations that empty the result are rejected. Preview returns before/after counts and a bounded sample with zero-based source row positions. Samples contain at most ten rows and twelve columns with text truncated to 160 characters.

A signed 15-minute preview binds project, dataset, source version and checksum, current active version and canonical operations. Explicit confirmation recomputes the working result. The writer transaction rechecks the active version, rejects replay and commits the new Parquet version, parent, transformation metadata and optional activation together. The backend never overwrites the protected source or existing versions. A shared preview secret is necessary to carry previews across service instances; instance-generated secrets are the default.

HTTP import, profile, quality and cleaning are implemented. Dataset and version deletion remain future work. An analytical cache would require project, dataset, version, role metadata, method revision and normalized arguments. See [API contracts](api-specification.md) and [security](validation-and-security.md).

## REST and browser integration in M7.6–M7.7

Home aggregates real SQLite counts and recent projects. Workspace screens share opaque project, dataset and version IDs across navigation and persist the selection in the browser. Selectors currently display up to the first 100 projects and datasets. Explorer loads page-sized results and bounded display text. Pandas loads the bounded source or Parquet version in Flask before applying record search, filtering and sorting.

Set `DATASET_MAX_FILE_BYTES` before startup to override the 100,000,000-byte default. Flask advertises both file and request caps. Discovery, encoding fallback and duplicate decisions resend the selected file and require no pending upload session. Worksheet discovery and import continue to use the existing XLSX safety limits.

`CLEANING_PREVIEW_TTL_SECONDS` defaults to 900 and accepts 1–3,600. A single Flask or threaded Waitress process shares one secret across requests. A restart or request to another process invalidates outstanding previews and requires a new review. Successful confirmation recomputes the transformation from its checked source version and creates a traceable Parquet child version. The active pointer changes only by explicit request. Integrity verification rehashes the protected import.

See the [implemented API contract](api-specification.md) and [local API safeguards](validation-and-security.md).

## Analytical result lifecycle

Migration 003 adds `analytical_results` and indexes for project, dataset, version and operation queries. Composite foreign keys bind each snapshot to its project-owned dataset, exact dataset version and verified version checksum. A successful synchronous API execution inserts the validated request and result/evidence JSON in one transaction. The snapshot contains bounded derived values and chart data where applicable. It does not store an entire source dataset.

Complete, partial and unavailable calculations are saved so users can reopen the exact evidence and warnings. Rejected requests, failed executions and oversized outputs leave no row. Activating a different version leaves previous results associated with the original version. Reopening a result reads its snapshot and does not recalculate it. Execution always recomputes using current version-scoped role metadata. Result caching is deferred because role corrections can change relevant inputs without changing artifact bytes.

The existing application provides no deletion UI or API for datasets or analytical snapshots. Foreign keys restrict deletion of referenced data. There is no automatic cleanup. A future explicit deletion policy must account for dependent evidence and chart snapshots.

## Local AI preferences and credentials

Migration 004 adds a singleton `ai_connection_preferences` row. It holds the provider, loopback endpoint and bounded timeouts, credential storage preference, per-provider model preference lists and selection policy revision as validated JSON. No credential, connection status, catalogue, selected model or inference observation is persisted there. On reconstruction the manager reports configured or disconnected. A fresh connection check is required to create an active connection. REST diagnostic output is transient and is not written to SQLite.

The default credential path is the ignored local `storage/credentials/openai.dpapi` file. This file stores only an atomically published Windows current-user DPAPI blob. Session-only and explicitly supplied environment credentials are kept in the credential service's memory. See the [credential lifecycle](validation-and-security.md#ai-credential-lifecycle).

## Conversation memory in migration 005

The migration adds conversations, ordered messages, rolling summaries, agent executions and continuation checkpoints. Conversation ownership is bound to the project and dataset. Execution and message references also carry the immutable version. Foreign keys and the message version guard enforce these relationships. SQLite write transactions protect execution creation with the user turn, outcome persistence, and single-claim continuation lineage.

Conversation deletion cascades to the private messages, summary, execution and checkpoint records. Source datasets and analytical results have independent lifecycles. Messages and checkpoints store scoped evidence references and never duplicate the saved analytical calculations.

## Executive report persistence in migration 007

SQLite stores typed report snapshots keyed by project, dataset and version. Composite foreign keys bind each snapshot to the owning dataset and recorded version checksum. The snapshot copies report findings and bounded evidence metadata. It retains source IDs as provenance so historical reports remain readable if an analytical source record disappears. A missing or inaccessible source at generation is marked unavailable. A deleted report does not cascade to dataset artifacts, BI results or analytical results. HTML, Markdown and JSON are rendered as in-memory attachment payloads.

## Application preferences and managed storage in M12.3

Migration 008 stores ordinary application preferences separately from AI preferences and credential storage. Managed storage reports the six configured data areas and excludes credential artifacts. Previewed cleanup is scoped to stale disposable scratch files and requires explicit confirmation. [Settings and privacy specification](settings-and-privacy.md).
