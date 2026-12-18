# Windows troubleshooting

| What you see | What to do |
| --- | --- |
| Python, Node.js or npm is missing or unsupported | Install a supported version, reopen Command Prompt and retry. Check the [installation prerequisites](windows-release.md#prerequisites). |
| Clear Cache reports skipped files | A file changed or could not be accessed after preview. Review the result and preview again if needed. Keep protected files in place. |
| A reset is blocked by active work | Wait for imports, analytics, reports, or AI jobs and streams to finish. Cancel an AI job if appropriate, wait for it to stop, and retry with a current confirmation. |
| A reset needs recovery | Close software holding managed files open or restore storage access. Open Settings → Housekeeping and select **Resume** or restart the application to retry recovery. Do not edit the database or the reset journal manually. |
| A second backend cannot start | Stop the first application instance before opening the same managed storage in another Flask or Waitress process. |
| Package downloads fail during setup | Check internet and configured package registry access. Run `setup.bat` again. Preserve the `storage` folder. |
| Setup reports that the app is running | Run `stop.bat` in that extracted folder, wait for confirmation and rerun setup. |
| Startup reports that setup is incomplete | Run `setup.bat` from the same extracted directory. If the package moved to another location, use a freshly extracted copy and keep the prior workspace backed up. |
| Port 3000 or 5000 is unavailable | Stop the instance that owns it using its own `stop.bat`, or close the unrelated application only if safe. The startup script leaves existing port owners alone. |
| The browser did not open | After the startup readiness message, open `http://127.0.0.1:3000/` manually. |
| The app does not become ready | Open `storage/run/backend.log`, `frontend.log` or `supervisor.log` in the extracted directory. Keep logs private unless you have reviewed them for sensitive details. |
| A CSV or worksheet is rejected | Confirm the file is CSV or XLSX and within the import limit. For XLSX, discover and select a worksheet. For CSV, choose encoding or delimiter explicitly when prompted. |
| AI is unavailable | You can still import, inspect and analyze data and create reports without AI. For Ollama, verify it is running locally and has a supported model. For OpenAI, review the provider status and explicit authorization prompt. |
| A prior request is interrupted on shutdown | Restart and reopen saved results. An in-flight request can be lost when stopping. Historical snapshots and confirmed dataset versions stay in the workspace. |

For startup, shutdown and backup instructions see the [user guide](user-guide.md).
