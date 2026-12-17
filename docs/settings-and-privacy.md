# Application settings and privacy

## Persistent preferences

Migration 008 adds a single SQLite record for typed, non-secret application preferences. A new workspace uses HTML for report export, plain numeric formatting, an included report objective and the deployment upload limit. Update operations preserve omitted fields. Setting an upload override to null restores the deployment default. An override can only lower the deployment ceiling and applies to new imports and worksheet discovery. Existing artifacts remain readable under their original resource limits.

An explicit export format takes precedence over the saved default. Optional digit grouping applies to finding values and denominators in human-readable reports. JSON retains numeric values. The objective privacy preference omits the dedicated objective field from exported prose and substitutes a redaction notice in JSON. It does not change the saved snapshot or scrub unrelated content.

## Managed storage

The overview reports logical file sizes for original datasets, processed versions, the configured SQLite file and SQLite sidecars, reports, cache and logs. The sum covers those managed categories. The configured storage root and parent volume free and total capacity are reported where available. Credentials and unrelated directories are excluded. Skipped links, unsupported filesystem entries and unreadable directories are reported as partial coverage.

General cleanup applies only to files with application-generated scratch names in the managed disposable-cache directory after they have aged at least 24 hours. A preview gives a short-lived confirmation ID and identifies a bounded batch internally. Deletion requires explicit confirmation. It checks the file identity again and skips replacements, links and unreadable entries. Directory handles prevent traversal through redirected ancestors. Cleanup never accepts caller-provided file paths and never deletes protected data, reports, conversations, logs or databases. It does not remove directories. Storage relocation remains deferred.

## AI configuration and local data

Existing managed Ollama and OpenAI settings remain separate. Credentials are session-only or protected for the current Windows user with DPAPI where available. Credential removal continues through the existing managed connection. Local reports and conversations have scoped deletion mechanisms. Optional OpenAI inference requires explicit authorization for each generation. No application preference grants such authorization. Google Drive and Google OAuth remain deferred.

The About data exposes the application identity and version, Python and SQLite versions, platform family, and the Nilsankar's Lab site and tagline. It omits credentials and environment values. The Settings screen exposes these readouts and persistent preferences alongside the managed AI configuration. The cache workflow shows eligible file counts and bytes before confirmation. Google Drive, Google OAuth and storage relocation remain deferred. The configured storage location is a local display value and should be omitted from public screenshots and diagnostic evidence.
