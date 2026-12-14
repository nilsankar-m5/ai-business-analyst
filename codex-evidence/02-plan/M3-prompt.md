# M3 — Complete UI/UX Design

Lifecycle stage: Plan

## 1. Context and Objective

M1 and M2 have been successfully completed, approved and published to GitHub.

Read the following existing project files before proceeding:

- AGENTS.md
- README.md
- docs/project-requirements.md
- design/design-specification.md
- design/figma-plugin/manifest.json
- design/figma-plugin/code.js
- design/figma-plugin/README.md
- codex-evidence/02-plan/M2-task-log.md

Inspect the approved design exports:

- design/screenshots/01-home.png
- design/screenshots/02-library.png

Extend the existing Figma development plugin to generate the remaining static UI screens for AI Business Analyst.

The existing plugin has successfully executed in Figma Desktop using a free account. Native layer editability has been manually verified.

Do not create a separate plugin or change the existing Figma plugin ID.

## 2. Preserve the Approved Design

Preserve:

- Existing approved Home screen.
- Existing reusable component library.
- Application shell.
- Sidebar navigation.
- Header.
- Typography.
- Spacing system.
- Iconography.
- Color palette.
- Branding.

Approved color palette:

- Main background: #0B1120
- Sidebar and header: #111827
- Cards and panels: #172033
- Primary accent: #2563EB
- Primary text: #F8FAFC
- Secondary text: #94A3B8

Use the existing design tokens and components wherever possible.

All main desktop screens should use 1440 × 900 frames.

Branding:

An initiative of Nilsankar's Lab

Explore. Experiment. Discover.

https://nilsankar.vercel.app/

## 3. Generate Workspace Screens

### 3.1 Data Import

Include:

- CSV and XLSX file upload area.
- Browse Files button.
- Drag-and-drop area.
- Sample dataset option.
- Imported file information.
- Dataset preview.
- Excel worksheet selection where applicable.
- Business context or dataset description.
- Continue to Data Explorer action.

### 3.2 Data Explorer

Include:

- Dataset selector.
- Dataset summary.
- Row and column counts.
- Search and filtering controls.
- Paginated data table.
- Column names and inferred data types.
- Column type correction controls.
- Column statistics.
- Continue to Data Quality action.

### 3.3 Data Quality

Include:

- Overall data quality summary.
- Missing values.
- Duplicate records.
- Invalid values.
- Data type inconsistencies.
- Potential outliers.
- Column-level quality indicators.
- Issue details.
- Suggested cleaning actions.
- Preview and confirmation controls for proposed transformations.

Do not imply that data is automatically modified without user approval.

### 3.4 Analytics Studio

Include:

- Dataset selector.
- Analysis configuration.
- Dynamic KPI cards.
- Trend analysis.
- Category comparison.
- Distribution visualization.
- Correlation visualization where applicable.
- Filters.
- Chart selection.
- Analytical findings.

The application must support different structured business datasets rather than being restricted to sales or finance.

Use an illustrative business dataset to demonstrate the interface.

## 4. Generate Intelligence Screens

### 4.1 AI Insights

Include:

- Executive summary.
- Key findings.
- Supporting metrics.
- Evidence references.
- Insight categories.
- Business implications.
- Generate or refresh insights action.

### 4.2 Root Cause

Include:

- Selected business problem.
- Observed performance changes.
- Potential contributing factors.
- Supporting analytical evidence.
- Alternative explanations.
- Recommended investigation steps.

Clearly distinguish potential contributing factors from proven causal relationships.

### 4.3 Risk Assessment

Include:

- Risk overview.
- Risk categories.
- Severity indicators.
- Risk descriptions.
- Supporting evidence.
- Potential business impact.
- Mitigation recommendations.

Avoid unsupported numerical risk probabilities.

### 4.4 Opportunities

Include:

- Identified business opportunities.
- Supporting evidence.
- Potential benefits.
- Priority indicators.
- Recommended actions.
- Implementation considerations.

### 4.5 AI Consultant

Design a professional conversational business analytics interface.

Include:

- Conversation sidebar or session context.
- Active dataset indicator.
- AI provider connection status.
- Suggested business questions.
- User and assistant messages.
- Structured analytical responses.
- Supporting data and evidence references.
- Relevant chart or table attachments.
- Message input and send button.
- New conversation action.

Demonstrate how users can ask natural-language questions about their business data.

The interface must communicate that deterministic analytics provide verified calculations while the AI interprets the results.

Include an illustrative insufficient-data response where appropriate.

Do not implement actual AI functionality during this milestone.

## 5. Generate Management Screens

### 5.1 Reports

Include:

- Executive report overview.
- Report generation controls.
- Dataset and analysis selection.
- Report section selection.
- Report preview.
- Export action.
- Existing report list.

Illustrate possible export formats without treating the final implementation format as decided.

### 5.2 Settings

Include the following settings categories:

- General
- AI Configuration
- Local Storage
- Cloud Connections
- Privacy and Security
- About

Show Ollama and OpenAI as configurable AI providers.

Google Drive integration must be presented as optional and must not be required for the core application.

Do not display actual credentials or personal information.

## 6. Additional UI States

### 6.1 AI Connection Configuration Panel

Create a compact configuration panel accessible from the sidebar AI Connection area.

Include:

- Provider selection: Ollama or OpenAI.
- Ollama endpoint field.
- OpenAI API key field with masked example content.
- Connection status.
- Test Connection.
- Save Configuration.
- Connect and Disconnect actions.

Do not introduce a manual AI model input field in this UI.

Model discovery and backend model selection remain architecture decisions for M4.

### 6.2 Collapsed Sidebar

Create a representative application screen with the collapsed sidebar state.

Include:

- Icon-only navigation.
- Expand control.
- Active navigation indicator.
- Compact AI connection indicator.
- Expanded main content area.

## 7. Figma Plugin Engineering

Extend the existing plain JavaScript plugin.

Requirements:

- Preserve the existing plugin ID.
- Generate native editable Figma nodes.
- Reuse existing components where practical.
- Use meaningful layer and frame names.
- Organize generated screens logically on the Figma canvas.
- Load required fonts correctly.
- Maintain consistent layout and spacing.
- Prevent text overflow and unintended overlapping elements.
- Avoid external dependencies.
- Avoid network requests.
- Avoid prototype animations and interactive prototype connections.

### Duplicate Prevention

Inspect the existing duplicate prevention implementation.

Extend it so that:

- Existing approved Home and component library content is preserved.
- Previously generated screens are detected individually.
- Missing screens can be generated even when the Home screen already exists.
- Repeated execution does not create duplicate screens.
- Unrelated user-created Figma content is never deleted or modified.

Perform lightweight mocked API verification where practical.

Do not claim actual Figma runtime verification unless independently performed.

## 8. Design Data and Accuracy

All displayed business data must be illustrative.

Use a consistent sample business scenario across the analytical and intelligence screens where appropriate.

Ensure that displayed metrics and example findings are internally consistent.

Clearly distinguish illustrative content from actual analytical results.

Avoid presenting AI-generated claims as verified business facts.

## 9. Documentation and Competition Evidence

Update:

- design/design-specification.md
- design/figma-plugin/README.md

Create:

- codex-evidence/02-plan/M3-prompt.md
- codex-evidence/02-plan/M3-task-log.md

Preserve the original milestone prompt.

Document:

- Milestone objective.
- Screens generated.
- Design decisions.
- Existing components reused.
- Duplicate prevention approach.
- Files modified.
- Actual verification performed.
- Known limitations.
- Manual Figma verification requirements.
- Model and configuration placeholders where not independently verifiable.
- Pending Git commit reference.

Document the manual procedure for synchronizing the updated plugin files with the existing Desktop development plugin registration.

## 10. Restrictions

- Do not implement the Next.js frontend.
- Do not implement the Flask backend.
- Do not install dependencies.
- Do not create another Figma plugin.
- Do not modify the plugin ID.
- Do not modify files outside the project repository.
- Do not launch Figma automatically.
- Do not connect external APIs.
- Do not automatically commit or push.
- Do not perform unrelated work.
- Do not fabricate verification results.

Perform lightweight static verification and relevant mocked API tests only.

## 11. Completion Report

Provide:

- Milestone implementation status.
- Complete list of screens implemented.
- Files created or modified.
- Component reuse summary.
- Duplicate prevention verification.
- Actual tests performed and results.
- Known limitations.
- Manual instructions for executing the updated plugin in Figma Desktop.

Stop after completing M3 and wait for human review.