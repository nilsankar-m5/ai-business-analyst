# Ship evidence — Windows v1.0.0 release candidate

M15.5 prepared and verified the source ZIP. The Engineer approved candidate preparation and reported functional verification. This record describes the original candidate. The Engineer subsequently published the same verified ZIP as the stable v1.0.0 release. [Published asset verification](M16.6-task-log.md)

- File `dist/AI-Business-Analyst-v1.0.0.zip` in the local checkout, 361,290 bytes, 158 files.
- SHA-256 `55c11eea7f959d49a27b5e42149bb8ecb5ec864de8dedae1303c3602a4a3949c`. [Per-file inventory](../06-document/M15.5-archive-inventory.txt)
- The actual archive was installed and exercised in a fresh isolated directory on an existing Windows 11 x64 host. Setup, both services, automatic browser opening, deterministic sample analysis, report exports, restart persistence and Housekeeping passed. Fresh-directory testing leaves independent clean-machine acceptance open. [Verification and screenshots](../06-document/M15.5-task-log.md)
- The Engineer-approved proprietary license covers application components. The exact source ZIP review found no directly bundled third-party dependency that required a separate license text. The dependency inventory and independent competition-terms limitation remain applicable. [License](../../LICENSE) · [Third-party notices](../../THIRD-PARTY-NOTICES.md)
- M16.1–M16.2 added verification automation and used a temporary build output. The existing candidate was preserved. [Release handover](../../docs/windows-release-handover.md) · [Automation verification](../08-automate/M16.1-M16.2-task-log.md)

No stable release, tag or competition submission was created in these stages.

M16.3 final verification received an Engineer-approved CONDITIONAL PASS. M16.4–M16.5 preserved the artifact and prepared the distribution checksum and stable release materials. [Release notes](../../docs/release-notes-v1.0.0.md) · [Final handover](M16.4-M16.5-task-log.md)
