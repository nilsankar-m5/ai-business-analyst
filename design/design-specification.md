# AI Business Analyst design specification

The Home screen is the starting point for an empty analysis workspace. It gives users one primary action, **New Analysis**, and a secondary path through **Explore Sample Dataset**. Counts and system states are illustrative.

## Design tokens

| Role | Value |
| --- | --- |
| Main background | `#0B1120` |
| Sidebar and header | `#111827` |
| Cards and panels | `#172033` |
| Primary action | `#2563EB` |
| Primary text | `#F8FAFC` |
| Secondary text | `#94A3B8` |
| Border | `#263244` |
| Success | `#22C55E` |
| Warning | `#F59E0B` |
| Error | `#EF4444` |
| Selected and icon tile surface | `#1C3053` |
| Link and selected icon | `#93C5FD` |
| Primary button text | `#FFFFFF` |

Inter is the preferred family, with Roboto and Arial as fallbacks. The welcome heading is 36/46 px, section headings 18/24 px, body text 15/22 px and dense labels 12–13/16–18 px. Navigation group labels use 10/16 px Semi Bold with letter spacing. The layout uses a 4 px spacing basis with 8, 16, 24 and 32 px increments. Controls and panels use 6–10 px radii. Status colors accompany explicit text labels.

## Desktop composition

- **Shell** — A 248 px sidebar and 64 px header surround the workspace. The sidebar groups Workspace, Intelligence and Management links, highlights Home and shows AI Connection as Disconnected. The header displays Workspace › Home and a settings control.
- **Welcome** — A large heading, a one-line product description and two horizontally arranged action buttons.
- **Workspace overview** — Four 270 px cards with 16 px gutters. Datasets, Analysis Projects and Generated Reports each show zero. AI Connection Status shows Disconnected.
- **Recent Projects and System status** — A 724 px empty-state panel sits beside a 388 px system status panel. Local Analytics is Ready, AI Provider is Disconnected and Local Storage is Available.
- **Footer** — Nilsankar's Lab attribution, the initiative tagline and the website address.

## Editable structure

The generator creates a Home frame and a component-library frame on the active page. The library contains Sidebar, Header and both button masters. Auto Layout organizes navigation groups and rows, the breadcrumb, button contents, overview cards and the empty state. Content and icons use native editable text, frames, ellipses and vectors. The screen uses a fixed desktop composition with static labels, controls and statuses. The color and typography definitions in the plugin source correspond to the tokens above.

## M3 screen inventory

| Group | Screen or state | Design emphasis |
| --- | --- | --- |
| Workspace | Data Import | Local CSV/XLSX drop zone, imported workbook and worksheet, preview and business context |
| Workspace | Data Explorer | Dataset summary, search, depot filter, paginated typed table, column profile and type correction |
| Workspace | Data Quality | Quality indicators, issue details, suggested actions and preview/confirmation for a derived copy |
| Workspace | Analytics Studio | Dataset-driven controls, KPIs, monthly comparison, depot breakdown, hours distribution and sample scatter plot |
| Intelligence | AI Insights | Executive summary, categorized findings, implications and evidence |
| Intelligence | Root Cause | Observed change, possible explanations and an investigation plan |
| Intelligence | Risk Assessment | Qualitative severity, supporting observations, impacts and mitigations |
| Intelligence | Opportunities | Prioritized pilot ideas, supporting observations and implementation considerations |
| Intelligence | AI Consultant | Session context, example provider status, suggested questions, chat, evidence table and an insufficient-data response |
| Management | Reports | Report controls, sections, preview, export affordance and report list |
| Management | Settings | General, AI Configuration, Local Storage, Cloud Connections, Privacy and Security, and About |
| States | AI Connection | Sidebar flyout with provider selection, endpoint, masked key, testing, saving and connection controls |
| States | Analytics Studio · Collapsed Sidebar | Icon-only navigation, expand control, selection, compact connection indicator and wider charts |

The expanded shell uses instances of the approved Sidebar and Header. New instances override breadcrumb, selection colors and contextual connection state. The sample dataset button uses the existing secondary master. The collapsed rail uses the same navigation names, icons and tokens in a 72 px layout. It shares the header construction and common footer. Branding follows the approved Home.

## Illustrative data and evidence

Service Operations shows closed work orders across two service depots. Raw import contains 204 rows and six columns. E0 covers the source schema and raw quality checks. Four exact repeat rows can be removed in a reviewed derived copy, yielding the 200 unique orders shown in analytics. Eight raw rows lack service type. Three raw Hours cells fail numeric parsing and are also counted as type inconsistencies. Two raw Hours values are flagged for review. May’s 100 unique orders have valid numeric hours for E3. The sample preserves recorded SLA outcomes independently of Hours. The five displayed May rows illustrate a scatter plot and provide insufficient evidence for a correlation estimate or causal interpretation.

| Evidence | April | May |
| --- | --- | --- |
| E1 · Overall SLA attainment | 90 / 100 · 90% | 78 / 100 · 78% |
| E2 · North | 46 / 50 · 92% | 34 / 50 · 68% |
| E2 · South | 44 / 50 · 88% | 44 / 50 · 88% |
| E3 · Hours distribution | — | 20 under 12 h, 50 from 12 to under 24 h, 24 from 24 to under 48 h, 6 at 48 h or more |

North explains the location of the 12-order change in late orders. The example has no staffing or dispatch timestamps to test a causal explanation. Controls and states illustrate intended behavior. Google Drive is optional future work. Export formats and AI model discovery or selection remain open architecture decisions.

## Generation and preservation

The plugin reads the existing M2 page markers and assigns one role to each M3 frame. It verifies each role independently and creates only missing frames. A full M3 run groups new frames by Workspace, Intelligence, Management and States. Regenerated screens are placed to the right of existing content. If generation fails, the plugin removes frames created during that run. A run on an empty page also creates the original Home and library.
