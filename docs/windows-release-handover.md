# Windows v1.0.0 release handover

The Engineer published the stable Windows v1.0.0 release. The public downloads match the verified candidate. The Engineer-approved CONDITIONAL PASS and its limitations remain in effect.

## Candidate and install

- Archive in the local checkout at `dist/AI-Business-Analyst-v1.0.0.zip`. The `dist/` directory is ignored.
- Size 361,290 bytes across 158 files under one application directory.
- SHA-256 `55c11eea7f959d49a27b5e42149bb8ecb5ec864de8dedae1303c3602a4a3949c`. [Per-file inventory](../codex-evidence/06-document/M15.5-archive-inventory.txt)
- Tested Windows 11 x64 build 26300, Python 3.14.9, Node.js 24.22.1, npm 12.2.3 and Chrome 158.0.8127.108. The supported prerequisite ranges are in the [Windows release architecture](windows-release.md).

Extract the entire ZIP to a writable local directory. In the extracted application directory, follow [README.txt](../README.txt) and run `setup.bat`. It needs package registry access and builds the production frontend locally. Run `start.bat` with loopback ports 3000 and 5000 available. It checks both services before opening the default browser. Run `stop.bat` from the same directory when finished. Ollama and OpenAI are optional for the core workflow. [User guide](user-guide.md) · [Troubleshooting](troubleshooting.md)

## Scope and verification

The actual ZIP was installed in a fresh isolated directory containing spaces on the existing Windows host. Dependencies, the production build and SQLite setup completed. Waitress, Next.js, automatic Chrome opening, About and v1.0.0 were verified. The bundled six-row sample produced a mean revenue of 70 without AI. HTML, Markdown and JSON report exports passed, and ordinary restart preserved the dataset, saved report and preference. [Release verification and screenshots](../codex-evidence/06-document/M15.5-task-log.md)

Clear Cache, Workspace Reset and Factory Reset passed on the extracted package. Workspace Reset preserved preferences and Factory Reset restored defaults. The sample, an external export and the installed launcher retained their original bytes. The earlier 68-test Windows regression covered confirmation expiry and replay, concurrent and active operations, real hard links and junctions, locked files, protected credentials and interrupted reset recovery. Recovery resumes deletion after access is restored. File deletion does not provide forensic erasure. [Housekeeping verification](../codex-evidence/06-document/M15.4.1-task-log.md)

The Engineer approved the proprietary license. The exact archive review found no directly redistributed third-party component requiring a separate accompanying license text. Third-party dependencies retain their own terms and are fetched during setup. The review excludes future bundles with prebuilt assets or dependencies. Independent verification of the complete competition terms remains unavailable. [License](../LICENSE) · [Third-party notices](../THIRD-PARTY-NOTICES.md)

## Acceptance still open

- Engineer manual testing, including clean-machine Windows acceptance. Registry tooling could reuse caches on the tested host.
- Native browser print-dialog acceptance. Paid OpenAI inference was outside release verification.
- Competition submission. Stable publication and public asset verification are complete. [M16.6 evidence](../codex-evidence/07-ship/M16.6-task-log.md)

The packaged README and other payload files were kept intact so the verified candidate can be handed over as-is. Repository-only handover updates do not require regeneration. [Consolidated evidence](../codex-evidence/06-document/M15.6-task-log.md)

## Published GitHub release

| Field | Value |
| --- | --- |
| Tag | `v1.0.0` |
| Title | AI Business Analyst v1.0.0 |
| Release type | Stable and latest, published 2026-12-18 at 05:48:11 UTC |
| Platform | Windows 11 x64 |
| Developer | Nilsankar's Lab |
| Copyright holder | H Nilsankar Singha |
| Website | [Nilsankar's Lab](https://nilsankar.vercel.app/) |
| Assets | `dist/AI-Business-Analyst-v1.0.0.zip` and `dist/SHA256SUMS.txt`, both ignored |
| Release body | [Prepared release notes](release-notes-v1.0.0.md) |
| Published URL | [GitHub v1.0.0 release](https://github.com/nilsankar-m5/ai-business-analyst/releases/tag/v1.0.0) |

The Engineer approved M16.3's CONDITIONAL PASS. The package and all 158 source payload files are unchanged. The packaged README.md, README.txt and CHANGELOG.md remain the verified M15 snapshot. Their planning-era status wording is superseded by the release notes and this handover. [Final verification](final-verification-report.md) · [Competition submission materials](competition-submission.md)
