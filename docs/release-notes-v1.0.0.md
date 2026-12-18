# AI Business Analyst v1.0.0

AI Business Analyst helps small teams and learners turn CSV and Excel data into reproducible analyses, business insights and executive reports. Developed by Nilsankar's Lab. [Developer website](https://nilsankar.vercel.app/)

## What's included

- Dataset import, profiling, quality review and versioned cleaning that preserves the imported original.
- Descriptive statistics, KPIs, trends, period and group comparisons, correlations, outlier detection and charts with traceable evidence.
- AI Insights, Root Cause Analysis, Risk Assessment and Opportunity Discovery with locally calculated results.
- Executive reports with evidence inspection and HTML, Markdown and JSON exports. Chromium PDF generation was verified.
- An optional AI Consultant, persistent settings and conversations, and confirmed cache cleanup, Workspace Reset and Factory Reset.

Core data and analytics run on the local machine without AI. Ollama can use a separately installed local model. OpenAI requires your own credential and explicit authorization for each inference request. Authorized exchanges can send selected data to OpenAI and may incur charges.

## Installation

Use Windows 11 x64, Python 3.14.9 or a later 3.14 patch, Node.js 24.22.1 or later 24.x, npm 12.2.3 or later 12.x, and a current browser. Setup requires package registry access. Extract the entire ZIP to a writable folder. From the extracted application directory, run `setup.bat`, then `start.bat`. The app opens at `http://127.0.0.1:3000/`; keep ports 3000 and 5000 available. Run `stop.bat` when finished. See the packaged README.txt for details and try the bundled synthetic sales sample.

## Verification and limitations

Final verification received an Engineer-approved **CONDITIONAL PASS**. All 418 automated tests passed with zero failures and zero skips. ESLint, production build, dependency consistency, all twelve routes, installation of the actual ZIP and all three Housekeeping operations passed. npm and OSV returned no matches in the checked dependency scope. Live local Ollama inference succeeded on a bounded retry. OpenAI and agent safety checks used controlled tests.

The ZIP was tested in a fresh isolated directory on an existing Windows machine. Independent clean-machine testing, native print-dialog behavior and live paid OpenAI inference remain unverified. AI reliability depends on the model. Google Drive, OAuth and storage relocation remain deferred. [Final verification report](https://github.com/nilsankar-m5/ai-business-analyst/blob/main/docs/final-verification-report.md)

## License and asset integrity

Copyright © 2026 H Nilsankar Singha. All rights reserved. Original application components are available under the approved proprietary license with limited personal, educational and evaluation use. Third-party components retain their own terms. [Application license](https://github.com/nilsankar-m5/ai-business-analyst/blob/main/LICENSE) · [Third-party notices](https://github.com/nilsankar-m5/ai-business-analyst/blob/main/THIRD-PARTY-NOTICES.md)

Download `AI-Business-Analyst-v1.0.0.zip` and `SHA256SUMS.txt` together. Compare the output of `Get-FileHash -Algorithm SHA256 -LiteralPath .\AI-Business-Analyst-v1.0.0.zip` with the checksum file before extracting. Expected size is **361,290 bytes** and SHA-256 is `55c11eea7f959d49a27b5e42149bb8ecb5ec864de8dedae1303c3602a4a3949c`.

[Planned v1.0.0 release page](https://github.com/nilsankar-m5/ai-business-analyst/releases/tag/v1.0.0) (pending publication)
