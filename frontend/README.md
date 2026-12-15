# AI Business Analyst frontend

M6 delivers the Next.js design system, persistent application shell, and all twelve [application routes](../docs/project-structure.md). Workspace, intelligence, and Reports screens use labeled illustrative previews. Data processing, generated reports, provider connections, and cloud integrations are planned for later milestones.

Follow the [repository setup](../README.md#development-setup) to run the frontend and Flask locally. Home polls the configured Flask health endpoint and displays actual Flask and SQLite status. AI Connection opens a configuration preview with disabled provider operations. The footer’s Nilsankar’s Lab link opens in a separate tab.

App Router templates start the 0.9-second page entrance on navigation. The sidebar and header remain mounted, and reduced-motion preferences disable the entrance. Analytics Studio uses Recharts for the sample charts.

Run `npm run lint` and `npm run build` from this directory. See the [design specification](../design/design-specification.md) and [M6 verification log](../codex-evidence/03-build/M6.5-task-log.md).
