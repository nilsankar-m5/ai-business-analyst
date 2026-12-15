# Data architecture

## Ingestion and versions

Validate upload size, file extension and parseable contents. Treat filenames as display metadata and generate internal storage keys. CSV handling must detect or request delimiter and encoding when uncertain. XLSX imports validate workbook structure and identify the selected sheet. Bound archive expansion and parsing work. Read cell values as data, skip executable content and report unavailable formula values. Profile column names, inferred types, nulls and examples. Users can correct column types and supply business context. Preview records with a stable order, explicit version and bounded pagination.

~~~mermaid
flowchart LR
    Upload["CSV or XLSX upload"] --> Validate["Validate and stage"]
    Validate --> Original["Immutable original file"]
    Original --> Profile["Infer schema and profile"]
    Profile --> Records["SQLite metadata and schema"]
    Records --> Preview["Versioned page preview"]
    Preview --> Review["User reviews schema and cleaning"]
    Review -->|Explicit confirmation| Derived["New derived dataset version"]
    Derived --> Records
~~~

Cleaning preview calculates impact without publishing a version. Confirmation binds to the exact source version and reviewed operations. Apply validated operations to a derived file and record parent, transformation parameters, checksum and schema revision. A metadata correction that affects calculations also advances analytical version identity. Stage artifacts, publish via same-volume atomic rename, and finalize metadata with short transactions. Because the filesystem and SQLite lack a joint transaction, hide incomplete records and reconcile staged/orphan files after failure. Retried confirmation should resolve to the same committed operation. Keep the original bytes intact.

## Proposed records and storage

| Entity | Responsibility |
| --- | --- |
| projects | Owner/workspace scope and project metadata |
| datasets | Project membership, original file key, active version and import metadata |
| dataset_versions | Proposed supporting table for immutable version and artifact lineage |
| dataset_columns | Versioned names, inferred and corrected types, units and semantic roles |
| analysis_results | Versioned evidence and references to derived artifacts |
| conversations | Project scope, dataset context and summary metadata |
| messages | Conversation-scoped turns and evidence references |
| reports | Project scope, version, artifact key and generation status |
| settings | Non-secret preferences and credential references where appropriate |

Use sqlite3 repositories with parameterized queries, transactions, foreign keys enabled per connection, migrations and indexes on ownership, version and list filters. Every lookup resolves project and dataset ownership at the service boundary. Limit access to managed paths. Files under runtime storage include originals, processed datasets, reports, caches and logs. Exclude them, confidential inputs and credentials from Git. Credential persistence is an implementation decision. See [security](validation-and-security.md).

Materialize DataFrames in memory when needed, subject to size and resource limits. Cache deterministic outputs by project, dataset, version, schema revision, operation version and normalized arguments. Stale results may be retained for historical reports but cannot ground a current-version answer. Size limits, supported dialects, processed file format, retention and cache eviction are implementation decisions. See the [sqlite3 reference](https://docs.python.org/3/library/sqlite3.html).
