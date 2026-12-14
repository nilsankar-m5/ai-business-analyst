# M2 — Figma Design System and Home Screen

Lifecycle stage: Plan

Read AGENTS.md, README.md and docs/project-requirements.md before proceeding.

## Objective

Create a local Figma development plugin that generates a professional, high-fidelity, fully editable static Home screen for AI Business Analyst.

The user has Figma Desktop with a free Starter account and has already created a blank Figma Design file named "AI Business Analyst — UI Design".

No MCP connection, Figma API credentials, paid subscription or external service integration is required.

## 1. Plugin Requirements

Create the following files:

- design/figma-plugin/manifest.json
- design/figma-plugin/code.js
- design/figma-plugin/README.md
- design/design-specification.md

Use the native Figma Plugin API and plain JavaScript.

Requirements:

- Generate native editable Figma nodes.
- Use editable text layers, frames, shapes and vector elements.
- Use reusable components and Auto Layout where appropriate.
- Load required fonts correctly before creating text.
- Use a valid development plugin manifest.
- Avoid external dependencies, network requests and build tools.
- Do not require npm installation.
- Do not use flattened screenshots as the design.
- Do not create interactive prototype connections.
- Do not modify or delete existing unrelated Figma content.
- Avoid accidental duplicate generation when the plugin is run again.
- Provide clear success or error notifications.

If a Figma-generated plugin ID or manual registration step is required, document the exact procedure rather than inventing an ID.

## 2. Design System

Use the following approved color palette:

- Main background: #0B1120
- Sidebar and header: #111827
- Cards and panels: #172033
- Primary accent: #2563EB
- Primary text: #F8FAFC
- Secondary text: #94A3B8

Proposed additional design tokens:

- Border: #263244
- Success: #22C55E
- Warning: #F59E0B
- Error: #EF4444

Typography: Inter, with a suitable available fallback if necessary.

Use a consistent spacing system, professional typography, accessible contrast and restrained corner radii.

Desktop frame: 1440 × 900 pixels.

Design style: modern, professional, dark enterprise business analytics application.

Avoid excessive gradients, decorative effects and unnecessary visual clutter.

## 3. Application Shell

Create a reusable application shell containing:

### Left sidebar

Display the application name AI Business Analyst and a sidebar collapse icon.

Navigation groups:

WORKSPACE
- Home
- Data Import
- Data Explorer
- Data Quality
- Analytics Studio

INTELLIGENCE
- AI Insights
- Root Cause
- Risk Assessment
- Opportunities
- AI Consultant

MANAGEMENT
- Reports
- Settings

Highlight Home as the active navigation item.

At the bottom of the sidebar, include an AI Connection panel displaying a disconnected status and a configuration icon.

### Top header

Include:

- Workspace breadcrumb
- Current page title or context
- Settings icon

## 4. Home Screen

The Home screen is a workspace landing page, not the analytical dashboard.

Include:

- Welcome heading
- Short description of the application
- New Analysis primary button
- Explore Sample Dataset secondary button

Workspace overview cards:

- Datasets
- Analysis Projects
- Generated Reports
- AI Connection Status

Include a Recent Projects section with an appropriate empty state.

Include a compact system status section showing:

- Local Analytics
- AI Provider
- Local Storage

All displayed statuses and values are illustrative design content, not actual runtime results.

## 5. Branding

Include a subtle footer:

An initiative of Nilsankar's Lab

Explore. Experiment. Discover.

https://nilsankar.vercel.app/

## 6. Design Quality

Ensure:

- All major elements are editable.
- Layers and components have meaningful names.
- Sidebar and header components can be reused in subsequent screens.
- Text does not overlap or overflow.
- Visual hierarchy is clear.
- Layout is consistent and spacious.
- The design remains suitable for later implementation using Next.js.

Generate only the design system and Home screen during M2.

Additional application screens will be generated in M3 after human review.

## 7. Competition Evidence

Create:

- codex-evidence/02-plan/M2-prompt.md
- codex-evidence/02-plan/M2-task-log.md

Preserve the original milestone prompt.

Document:

- Milestone objective
- Design decisions
- Plugin API usage
- Files created or modified
- Actual verification performed
- Known limitations
- Manual Figma verification requirements
- Model and configuration placeholders if not independently verifiable
- Pending Git commit reference

Do not claim that the plugin has successfully executed inside Figma unless this has actually been verified.

## 8. Restrictions

- Do not implement the Next.js frontend.
- Do not implement the Flask backend.
- Do not install dependencies.
- Do not connect external APIs.
- Do not launch Figma automatically.
- Do not create additional application screens.
- Do not modify global Git configuration.
- Do not automatically commit or push.
- Do not perform unrelated work.

Perform lightweight static verification of the generated plugin files where possible.

## 9. Completion Report

Provide:

- Milestone status
- Files created
- Design system summary
- Plugin implementation summary
- Verification performed
- Known limitations
- Exact manual instructions for importing and running the plugin in Figma Desktop

Stop after completing M2 and wait for human review.