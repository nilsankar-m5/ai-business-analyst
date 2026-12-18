AI Business Analyst
An application from Nilsankar's Lab
Explore. Experiment. Discover.

AI Business Analyst helps you import CSV and Excel files, check their
quality, explore your data, run analyses and prepare reports. You can
use these features without connecting an AI provider.

BEFORE YOU START

Use Windows 11 on a 64-bit Intel or AMD PC. Install these prerequisites
and make them available in Command Prompt:

  - 64-bit Python 3.14.9 or a later 3.14 update.
  - Node.js 24.22.1 or a later 24.x version.
  - npm 12.2.3 or a later 12.x version.
  - A current browser.

Setup needs internet access to install software packages. It does not
need an administrator account, an AI model or a paid account. These
instructions were exercised in a new folder on an existing Windows 11
machine. Clean-machine release acceptance is still pending.

INSTALL

1. In File Explorer, right-click the ZIP and choose Extract All.
2. Extract everything to a folder you can write to, such as a folder
   under Documents. Keep the extracted files together. Do not run the
   scripts from inside the ZIP.
3. Open Command Prompt in the extracted folder and run setup.bat.
   Wait for "Setup complete". Leave the window open so you can see any
   error messages. Setup can be run again after stopping the app.
4. Run start.bat. It waits for the app to be ready and opens your
   default browser. If the browser does not open, visit:
   http://127.0.0.1:3000/
5. When finished, run stop.bat in the same folder. Closing a browser
   tab does not stop the app. Wait for active imports and analyses to
   finish before stopping. Saved data stays in the folder.

USE THE APP

Open Data Import, create or select a project and choose a CSV or XLSX
file. Select a worksheet when asked. Explore the imported data or use
Data Quality to preview changes. Confirm changes to create a new
version. Run an analysis in Analytics Studio. Open Reports to assemble
and export saved findings.

For practice, import data/samples/synthetic-sales.csv. It has six
fictional sales rows. Descriptive Statistics on revenue should show
a mean of 70.

AI is optional. To use Ollama, install and start it separately and
make a suitable local model available. Open AI Connection, choose
Ollama, confirm its local address and connect. To use OpenAI, use your
own API key in AI Connection. OpenAI may charge for use; requests that
send data require explicit authorization. Paid OpenAI inference was
not independently verified for this planned release. Never put an API
key in a shared file or screenshot.

YOUR DATA

Use Settings > Housekeeping to clear disposable cache or reset the
application. Export or back up your data before a reset. Workspace Reset
retains preferences and AI configuration. Factory Reset also restores
defaults, disconnects AI, removes managed credentials and clears logs.
Both resets preserve external source files and exports.

The application stores its workspace in the storage folder beside
these instructions. It preserves imported originals. SQLite stores
projects, saved results, reports and preferences. The application is
local-first. Optional authorized OpenAI requests can send selected data
to OpenAI.

To back up your workspace, run stop.bat and wait for confirmation.
Copy the managed database and datasets folders inside storage to a
private backup location. Save any exports you downloaded separately.
Keep credentials, logs and test data out of shared backups. See the
user guide for restoration cautions.

IF SOMETHING GOES WRONG

- A prerequisite is missing: install the requested version, open a new
  Command Prompt and run setup.bat again.
- Setup fails while downloading: check your internet connection and
  registry access, then retry setup.bat. Keep the storage folder.
- Startup says setup is incomplete: run setup.bat in the same folder.
- Port 3000 or 5000 is busy: stop a previous instance using its own
  stop.bat. If another program uses the port, close it only if safe.
- The browser cannot connect: wait for the startup confirmation,
  reopen the local address, and inspect backend.log and frontend.log
  in storage/run if startup fails.
- An Ollama model is missing: start Ollama and make a compatible model
  available, or continue with the app's core tools without AI.

COPYRIGHT AND TERMS

Copyright © 2026 H Nilsankar Singha. All rights reserved.
The original application is distributed under a proprietary license.
See LICENSE and THIRD-PARTY-NOTICES.md. Third-party components have
their own terms. The VERSION file identifies the application version.
Official website: https://nilsankar.vercel.app/
