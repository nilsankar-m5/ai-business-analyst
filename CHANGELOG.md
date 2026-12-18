# Changelog

This project uses [Semantic Versioning](https://semver.org/).

## [1.0.0] — Planned

The initial release awaits clean-machine Windows acceptance, release component inventory and redistribution notices in M15. The repository-root [VERSION](VERSION) is the authoritative application version. [Version update procedure](README.md#application-version)

### Added

- Local CSV and XLSX import, profiling, data quality checks and versioned cleaning.
- Deterministic statistics, KPIs, trends, comparisons, charts and saved analytical evidence.
- Optional Ollama and explicitly authorized OpenAI connections, with a version-scoped AI Consultant and validated findings.
- Four business intelligence workflows, executive reports, and HTML, Markdown and JSON exports with browser printing.
- Persistent application settings, managed storage overview and confirmed disposable-cache cleanup under Settings → Housekeeping. Workspace and Factory Reset use typed confirmation and durable recovery for managed data.
- Engineer-approved proprietary application license, available from About alongside the third-party notices.
- A Windows-compatible loopback Waitress launcher and consistent application version display.

### Fixed

- Saved analytical result lookups enforce supplied dataset and version identifiers.
- BI execution reuses a verified dataset selection, with separate working copies per calculation.
- Original CSV and XLSX parsing uses the same stream as checksum verification. Production startup recovers abandoned staging files under the writer lock.
- Health diagnostics log the failure type without private exception details.
- Sidebar controls expose native tooltips and visible keyboard focus while preserving the 0.9-second route animation and reduced-motion support.
