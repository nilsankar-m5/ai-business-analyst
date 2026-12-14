# M1 — Project Understanding and Documentation

## Project Identity

- Project name: AI Business Analyst
- Initiative: Nilsankar's Lab
- Tagline: Explore. Experiment. Discover.
- Website: https://nilsankar.vercel.app/
- GitHub repository: https://github.com/nilsankar-m5/ai-business-analyst
- Competition: GeeksforGeeks × OpenAI Build with Codex Challenge
- Lifecycle stage: Understand
- Development methodology: Build While Learning
- Development approach: Strategic, Tactical and Operational planning.

## 1. Project Objective

Develop a local-first, AI-powered business analytics and decision support application that transforms structured business data into actionable business intelligence.

The application must help users understand business performance, investigate potential contributing factors, identify risks and opportunities, and make informed management decisions.

## 2. Target Users

Primary users:
- Small business owners
- Startup founders
- Business managers
- MBA students

Secondary users:
- Business analysts
- Data analysts
- Consultants
- Researchers

## 3. Technology Stack

- Frontend: Next.js and JavaScript
- Backend: Flask REST API
- Analytics: Python and Pandas
- Local AI provider: Ollama
- Cloud AI provider: OpenAI API
- UI design: Figma
- Version control: Git and GitHub
- Documentation: Markdown
- Optional future integrations: Google Drive API and Google OAuth 2.0

The application will initially operate locally through a web browser. No mandatory cloud hosting, user registration or external database dependency is required.

## 4. Application Modules

Workspace:
- Home
- Data Import
- Data Explorer
- Data Quality
- Analytics Studio

Intelligence:
- AI Insights
- Root Cause Analysis
- Risk Assessment
- Opportunity Analysis
- AI Business Consultant

Management:
- Executive Reports
- Settings

Additional interface:
- AI Connection configuration panel

## 5. Functional Requirements

- Import structured CSV and XLSX business datasets.
- Identify dataset structure, column types and relevant business context.
- Allow users to review and correct inferred dataset information.
- Detect missing values, duplicates, invalid values and potential outliers.
- Preserve original datasets.
- Generate appropriate descriptive statistics, KPIs and visualizations.
- Support dataset-dependent business analysis rather than restricting the application to a single industry.
- Generate evidence-based insights, potential contributing factors, risks, opportunities and recommendations.
- Allow users to ask natural-language questions about their business data.
- Support analytical tool calling through controlled Python functions.
- Validate analytical results before presenting AI-generated interpretations.
- Generate executive business reports.
- Support configurable Ollama and OpenAI providers.
- Keep core non-AI analytics functional without an AI connection.
- Introduce optional cloud integrations only after the core application is stable.

## 6. AI Engineering Requirements

The AI Business Consultant must be capable of understanding user questions, identifying relevant dataset information, selecting appropriate analytical tools, obtaining calculated results and generating grounded answers.

Proposed AI capabilities include:

- LLM API integration
- Prompt engineering
- Context engineering
- Tool calling
- Structured outputs
- Conversation context management
- Context window management
- Analytical grounding
- Output validation
- Controlled multi-step agentic workflows

Python performs deterministic calculations. AI interprets verified analytical results. Agents orchestrate analytical workflows. Humans make final business decisions.

Do not present correlation as proven causation.

When the available data is insufficient, the AI must explicitly communicate that limitation instead of inventing information.

Predictive analysis must depend on suitable data and validated statistical methods.

Do not introduce vector databases or conventional RAG unless justified by actual requirements.

## 7. UI/UX Requirements

Use a professional dark enterprise interface with a collapsible vertical sidebar, grouped navigation, top header and main workspace.

Approved color palette:

- Main background: #0B1120
- Sidebar and header: #111827
- Cards and panels: #172033
- Primary accent: #2563EB
- Primary text: #F8FAFC
- Secondary text: #94A3B8

The AI Connection panel should provide simplified provider configuration, connection status, testing and connection management.

Ollama model discovery should be considered. The final model-selection policy will be determined during tactical planning.

Use Figma for editable static UI designs. Interactive Figma prototyping is not required.

A local Figma design-generation plugin is proposed for the subsequent Plan stage. Do not implement it during this milestone.

## 8. Engineering Principles

- Accuracy and analytical integrity
- Privacy and security
- Performance and token efficiency
- Modular architecture
- Maintainability
- Visual consistency
- Clear error handling
- Reproducibility
- Meaningful automated testing
- Human oversight

Never commit API keys, access tokens, confidential datasets or credentials.

## 9. Competition Requirements

Preserve evidence across all eight lifecycle stages:

1. Understand
2. Plan
3. Build
4. Test
5. Review
6. Document
7. Ship
8. Automate

The public repository must ultimately include source code, meaningful Git commit history, AGENTS.md, tests, a Codex Evidence Pack and a runnable release or live application.

The preferred delivery approach is a runnable local application distributed through GitHub Releases with documented installation and startup instructions.

Preserve genuine evidence of Codex usage, including:

- Milestone objectives
- Actual prompts
- Actual model and reasoning settings
- Capabilities used
- Engineering decisions
- Implementation outcomes
- Review findings
- Verification and test results
- Git commit references
- Screenshots where appropriate

Never fabricate evidence, timestamps, model settings, test results or commit history.

## 10. Codex Working Instructions

- Work only within the current project directory.
- Follow milestone-based development.
- Do not implement features outside the current milestone.
- Do not automatically build or launch applications unless requested.
- Avoid unnecessary commands, repeated operations and excessive token consumption.
- Preserve existing files and Git history.
- Do not modify global Git configuration.
- Do not change GitHub authentication or repository ownership.
- Do not automatically commit or push changes.
- Clearly distinguish confirmed requirements from proposed decisions.
- Identify ambiguities and unresolved requirements without silently inventing solutions.
- Automated tests required for engineering quality and competition evidence will be implemented during appropriate milestones.

## 11. Current Milestone Deliverables

Inspect the existing project directory and create the following files:

1. AGENTS.md
   - Persistent project-specific engineering instructions.
   - Development workflow, security rules, milestone discipline and Git requirements.

2. README.md
   - Project introduction.
   - Objectives, target users, proposed capabilities and technology stack.
   - Clearly indicate that the project is currently under development.
   - Do not claim that unimplemented features are operational.

3. .gitignore
   - Appropriate exclusions for Next.js, Python, Flask, virtual environments, local datasets, generated files, credentials and environment variables.
   - Allow safe sample datasets and documentation to be version-controlled.

4. docs/project-requirements.md
   - Comprehensive project requirements based on this prompt.
   - Functional and non-functional requirements.
   - Project scope and constraints.
   - Confirmed requirements and unresolved design decisions.

5. codex-evidence/01-understand/task-log.md
   - Milestone objective.
   - Summary of the actual task performed.
   - Requirements understood.
   - Files created or modified.
   - Assumptions and unresolved decisions.
   - Verification actually performed.
   - Placeholders for model, reasoning settings and Git commit reference if these cannot be verified.

6. codex-evidence/01-understand/prompt.md
   - Preserve this actual milestone prompt for competition evidence.

## 12. Milestone Restrictions

This milestone is documentation only.

Do not:

- Initialize another Git repository.
- Create application source code.
- Install dependencies.
- Implement frontend or backend features.
- Create the Figma plugin.
- Connect external APIs.
- Build or launch applications.
- Commit or push changes.

## 13. Completion Report

After completing the task, provide a concise report containing:

- Milestone status
- Files created or modified
- Requirements understood
- Important assumptions
- Unresolved decisions
- Verification performed
- Recommended next milestone

Stop after completing M1 and wait for human review.