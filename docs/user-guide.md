# AI Business Analyst user guide

## Install and open

Read the [package-root instructions](../README.txt) first. Windows 11 x64, Python 3.14.9 or a newer 3.14 patch, Node.js 24.22.1 or a newer 24.x release, and npm 12.2.3 or a newer 12.x release were the supported prerequisites for the isolated-directory verification. Clean-machine acceptance is pending. [Windows installation and release guide](windows-release.md)

## Work with data

1. Create a project in **Data Import** and select a CSV or XLSX file. For an Excel file with multiple sheets, discover and select a worksheet before importing.
2. Open **Data Explorer** to inspect columns, profile values, filter or sort records, and select a version.
3. Open **Data Quality** to review issues. Preview a cleaning step before confirming it. Confirmed changes create a separate version and preserve the imported original.
4. Use **Analytics Studio** for deterministic calculations, charts and evidence. Saved results reopen under their original dataset version.
5. Use **AI Insights**, **Root Cause**, **Risk Assessment** or **Opportunities** for deterministic BI. Optional AI interpretations depend on a configured provider and evidence validation. Treat scenarios as hypothetical and review supporting evidence before acting.
6. In **Reports**, select a dataset version and saved results, enter a title and objective, then generate a snapshot. Open evidence from the saved report. Download HTML, Markdown or JSON. Standalone browser printing is available, with native print-dialog acceptance still pending Engineer review.

## Optional AI

The workflow above works with AI disconnected. For Ollama, install and run it separately, make a compatible model available locally, and connect from **AI Connection**. The app does not automatically install Ollama or download models. For OpenAI, configure a key you control and read each request's authorization prompt before allowing selected context to leave the machine. OpenAI can charge for use. Paid OpenAI inference was not independently verified. Use the existing credential modes and removal control. The live model's answer may be withheld when claim validation fails.

## Workspace and backup

The installation's `storage/datasets/` contains protected originals and processed versions. The SQLite database in `storage/database/` holds workspace metadata, saved analytics, BI results, reports, conversations and preferences. Use **Settings → Local Storage** to inspect managed usage. **Settings → Housekeeping → Clear Cache** previews the eligible temporary files and requires confirmation. It preserves workspace data, preferences and AI configuration. To delete workspace data, first back up the application storage or export important reports. **Reset Workspace** removes local projects, imported copies, processed versions, saved analyses and evidence, BI results, conversations, checkpoints, saved reports and disposable scratch files. It preserves application preferences and managed AI configuration and credentials. **Factory Reset** also restores preferences, disconnects AI, removes managed credentials and clears managed runtime logs. Both leave external originals and exports, the application installation, bundled samples and Ollama models intact.

Review the scope and type `RESET` to confirm. Reset is irreversible through the app. After success it opens the empty Home workspace. If the operation fails after starting, resolve the reported issue and select **Resume** from Housekeeping. Ordinary deletion does not securely erase data from disk or backups.

Run `stop.bat` and wait for confirmation before copying the database and datasets directories together to a private backup location. Keep downloaded reports separately. Handle backup copies like the original data. Windows protected credentials are tied to the current Windows user. Reconfigure credentials when needed rather than copying protected credential files to another machine. Before restoring a backup, stop the application and keep the current workspace and backup as separate copies. There is no automated backup or restore workflow in this checkpoint.

Open **About** in the footer or **Settings → About** for the version, ownership and links to the [proprietary application license](../LICENSE) and [third-party notices](../THIRD-PARTY-NOTICES.md). [Troubleshooting](troubleshooting.md)
