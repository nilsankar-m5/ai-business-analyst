# M2 design specification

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
| Error, reserved for later states | `#EF4444` |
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
