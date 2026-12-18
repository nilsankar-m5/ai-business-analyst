# Engineering automation

Run commands from the repository root. On Windows, use Python 3.14.9 x64, Node.js 24.22.1 x64 and npm 12.2.3, matching [CI](../.github/workflows/engineering.yml). Use an isolated backend virtual environment. For local verification, replace `python` below with the path to that environment's interpreter if it is not active.

```powershell
python -m pip install --requirement backend/requirements.txt
npm ci --prefix frontend
python scripts/engineering_checks.py all
python -m unittest discover -s scripts -p test_package_windows.py
```

The runner also accepts any subset of `dependencies frontend-dependencies backend lint sse build`. It stops at the first failed check and returns its failure code. Tests use synthetic data. The build uses the loopback API URL and does not start services. The dependency checks verify the installed Python set and npm tree. They do not audit CVEs. The workflow triggers on relevant pushes to main, pull requests and manual dispatch. It uses read-only repository access and caches registry downloads. It does not require AI credentials, models or services. GitHub-hosted execution remains unverified at M16.2.

## Build and verify a source ZIP

Choose a new directory under an existing output parent. Creation refuses existing directories and writes only a new ZIP, deterministic per-file inventory and SHA256SUMS.txt. It does not run setup or deploy. The package specification is the [explicit path allowlist](../scripts/windows-package-files.txt) derived from the M15 candidate. Update it deliberately when distributable paths change. Sensitive-path and content checks complement manual sample and notice review. Reproducible compression is verified for repeated builds using the same toolchain.

```powershell
python scripts/package_windows.py create dist/candidate-check
python scripts/package_windows.py verify dist/candidate-check/AI-Business-Analyst-v1.0.0.zip --inventory dist/candidate-check/AI-Business-Analyst-v1.0.0.inventory.txt --checksums dist/candidate-check/SHA256SUMS.txt
```

Use the current version in the filenames. The verifier checks every entry against current allowlisted source bytes, confirms exact paths and rejects missing entries, duplicates, redirects and unexpected files. Verify historical archives from the matching source snapshot. Use `--expected-sha256` for a known hash, such as the verified v1.0.0 candidate in the [Ship record](../codex-evidence/07-ship/windows-release-candidate.md). SHA-256 detects byte changes. Preserve a trusted checksum separately from the artifact.

Actions are pinned to full commit hashes from the official [checkout](https://github.com/actions/checkout/releases/tag/v4.2.2), [setup-python](https://github.com/actions/setup-python/releases/tag/v5.6.0) and [setup-node](https://github.com/actions/setup-node/releases/tag/v4.4.0) releases.

## Verify the hosted workflow after the Engineer pushes

1. Open the repository's [Engineering checks workflow](https://github.com/nilsankar-m5/ai-business-analyst/actions/workflows/engineering.yml). Select the push or pull request run for the Engineer's actual commit. With the workflow present on the default branch, **Run workflow** can trigger a new run manually.
2. Confirm the run's commit SHA and Windows job. Inspect dependency installation, backend regression, frontend lint, SSE tests, production build and source archive checks. Record the actual test counts, skipped tests, and conclusion from the run.
3. Record the run URL and commit SHA alongside the local [verification report](final-verification-report.md). If the run fails, retain the failed run URL and resolve the failing check before treating hosted CI as verified.

[GitHub workflow run history](https://docs.github.com/en/actions/how-tos/monitor-workflows/view-workflow-run-history) · [Manual workflow execution](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
