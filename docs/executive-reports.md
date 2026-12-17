# Executive reports

The report service accepts a trusted project, dataset and immutable dataset-version scope. The request supplies a title, objective, optional reporting period, selected sections, and up to twelve saved analytical or BI result IDs. The reporting period describes the report and leaves each calculation's original periods and filters intact.

## Snapshot schema 1.0

The snapshot records the report identifier, dataset-version SHA-256, UTC creation time, source identifiers and status, sections, typed findings, evidence references, methodology, assumptions and limitations. The section inventory includes Executive Summary, Business Performance and KPIs, Root Cause Analysis, Risk Assessment, Opportunity Discovery, Management Recommendations, Methodology and Supporting Evidence. Selected sections without a supported finding or evidence carry an explicit insufficiency message.

The service reuses stored analytical and BI snapshots. Supported standalone calculations include selected descriptive metrics, registered KPIs, trend and period changes, group observations, saved pairwise associations and outlier counts. Chart-only results do not produce report claims. Observations with the same metric, value, scope and dimensions are consolidated. Distinct filters, periods, methods and units stay visible. BI findings keep their labels, related evidence, risk thresholds, and hypothetical scenarios. Previously validated AI-assisted interpretations and recommendations require explicit inclusion and remain labeled.

Migration 007 persists the immutable snapshot. Saved report reads, deletion, evidence inspection and export enforce all three scope identifiers. Evidence metadata is captured when generating the report. Reopening uses that snapshot even after a new dataset version or after a selected analytical record becomes unavailable. Snapshots are limited to two megabytes.

## Export

The service renders self-contained HTML, Markdown and JSON as bytes. Export filenames use the report UUID. HTML includes the Nilsankar's Lab name and tagline, a restrictive content security policy and print styles. Markdown escapes report-supplied syntax and HTML. JSON uses structured escaped values. Evidence metadata, methodology, assumptions and limitations appear in all formats. Raw dataset rows, separate chart files and local artifact paths are excluded. Recognizable secrets and private paths in report text are redacted.

The Reports screen lists saved analytical and BI results and saved reports for the selected dataset version. Open a saved report to inspect evidence or download an export. Prepare print loads the standalone HTML in a script-disabled frame. Print / Save as PDF opens the browser print workflow using that document. The saved default determines download format until overridden in the screen. Printing always uses HTML and delegates Save as PDF to the browser. Chromium generated a PDF from the standalone report and the print-button invocation was verified. The native print dialog awaits manual review.
