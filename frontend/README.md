# AI Business Analyst frontend

The Next.js design system, persistent application shell and all twelve [routes](../docs/project-structure.md) remain available. Home shows live backend and SQLite health, project and dataset counts, and recent projects. Data Import supports local CSV and XLSX uploads, worksheet selection and import retries. Data Explorer shows paginated records, versions, profiles and semantic role controls. Data Quality shows findings and reviews cleaning before writing a new version.

Project, dataset and version selections carry across workspace screens and survive refresh. Analytics Studio executes local Flask analyses for that explicit dataset version. Its configuration changes with the operation, and results show observations, warnings and expandable evidence. The chart panel renders backend specifications using Recharts and accessible box and heatmap views. Saved analyses can be reopened from the selected dataset without changing its active version. Intelligence, Reports and AI Connection continue to show illustrative or disabled controls. The Nilsankar’s Lab footer opens in a separate tab.

Follow the [repository setup](../README.md#development-setup) to run Next.js and Flask. The route template starts the 0.9-second page entrance on navigation. The sidebar and header remain mounted, and reduced-motion preferences disable the entrance.

Run `npm run lint` and `npm run build` from this directory. See the [design specification](../design/design-specification.md), [API contract](../docs/api-specification.md) and [M7.6–M7.7 verification](../codex-evidence/03-build/M7.6-M7.7-task-log.md).
