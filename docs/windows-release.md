# Windows ZIP release architecture

## Packaging contract

The planned AI Business Analyst v1.0.0 distribution is an extract-and-setup ZIP for a local Windows user. It runs Next.js and the existing Flask application under Waitress, with SQLite and managed files in the extracted folder. The root [VERSION](../VERSION) file supplies the archive and tag version in the packaging milestone, Flask's version at startup, and the frontend's version at build time. The scripts use loopback only. Core data management and analysis work with AI disconnected. Ollama installation and model selection are optional and remain a separate user action.

```text
AI-Business-Analyst-<version>-windows/
  README.txt                     User-facing install and startup guide
  VERSION
  APPLICATION.json               Shared application identity
  LICENSE                        Proprietary application license
  THIRD-PARTY-NOTICES.md          Dependency and distribution inventory
  CHANGELOG.md
  setup.bat
  start.bat
  stop.bat
  scripts/                       Windows control and process ownership helpers
  backend/                       Flask, Waitress entry point, modules and migrations
    requirements.txt
  frontend/                      Next.js source, public assets and build configuration
    package.json
    package-lock.json
    .env.example                 Optional public loopback configuration example
```

Package from an explicit allowlist. Include only the supporting release documentation and applicable license and redistribution notices identified for the final package. Exclude Git metadata, private environment files, credentials, datasets and exports, SQLite files and sidecars, all local storage, logs and caches, virtual environments, installed dependencies, generated builds, tests, evidence and design working files. The final archive, its inventory and notices, and clean-machine acceptance are later milestones. No runtime directory needs to exist in the archive.

The [application license](../LICENSE) was approved by the Engineer, whose review found no explicit mandatory open-source licensing condition. Independent verification of the complete competition terms remains unavailable. Final archive attribution review is scheduled for M15.5. The [third-party notices](../THIRD-PARTY-NOTICES.md) identify dependencies fetched during setup and review items that would apply if the archive were expanded to include installed components or a generated build. [Official GeeksforGeeks event](https://www.geeksforgeeks.org/build-with-codex)

## Prerequisites

- Windows 11 x64, a writable extracted directory and an ordinary user account. Extract the entire folder before starting setup. Paths containing spaces are supported.
- 64-bit Python **3.14.9 or later in the 3.14 line**, available through the Windows Python launcher or as `python.exe` on PATH. [Python on Windows](https://docs.python.org/3.14/using/windows.html)
- Node.js **24.22.1 or later in the 24 line** and npm **12.2.3 or later in the 12 line**, both on PATH. This release uses the tested toolchain family. [Next.js installation requirements](https://nextjs.org/docs/app/getting-started/installation)
- Access to the configured Python and npm package registries during setup. Runtime needs a local browser and free loopback TCP ports **5000** and **3000**.

## Setup, start and stop

1. Run `setup.bat` from the extracted folder. It validates prerequisite versions, creates or reuses `backend/.venv`, installs the pinned Python requirements, runs `npm ci` with the lockfile, builds Next.js, and initializes managed storage and migrations. A completion marker is written only after all steps succeed. Existing workspace data stays in place on rerun. Stop the running instance before rerunning setup. If the environment is incompatible, use a fresh extracted copy or repair that copy's virtual environment. Keep existing workspace data backed up independently.
2. Run `start.bat`. It checks the setup marker and build inputs without rebuilding, checks both ports, then starts Waitress and Next.js, each on `127.0.0.1`. It verifies that both listeners belong to the supervised instance, checks the backend version and SQLite health and obtains a successful frontend response before handing the URL to Windows' default browser. If Windows cannot open the browser, use `http://127.0.0.1:3000/`.
3. Run `stop.bat` to stop that extracted copy. The supervisor's Windows Job Object owns its descendants. Shutdown signals the supervisor and affects only that owned tree. Started services are also confined to the job during partial startup failure. The default browser, other shells, unrelated Python or Node.js processes, and Ollama remain independent. [Windows Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)

Logs and volatile launcher state are under `storage/run/`. Startup failure messages identify the relevant log. Before sharing a log, review it for local details. Shutdown can interrupt in-flight work. SQLite transactions and Waitress startup recovery cover the application persistence boundaries. Saved data and final artifacts are preserved. The scripts do not implement release upgrades or workspace migration across extracted folders.

The manual developer workflow remains separate. See the [repository README](../README.md#development-setup) for Flask development and direct Waitress commands. The application version procedure is in the [README](../README.md#application-version). Keep `APPLICATION.json`, `LICENSE` and `THIRD-PARTY-NOTICES.md` beside `VERSION` so setup can build the shared About identity and both legal pages. For the end-user workflow see [README.txt](../README.txt), the [user guide](user-guide.md) and [troubleshooting](troubleshooting.md).
