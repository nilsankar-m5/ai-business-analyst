# M4 — System Architecture and Technical Planning

## 1. Objective

Complete Milestone M4 of the AI Business Analyst project by documenting the approved system architecture, technology stack, technical specifications, security architecture, testing strategy and implementation roadmap.

This is a documentation-only milestone.

Read the existing AGENTS.md, README.md, project requirements, design specifications, repository structure and Codex evidence before making changes.

Preserve all completed M1, M2 and M3 deliverables.

## 2. Execution Restrictions

- Do not initialize the frontend or backend.
- Do not install dependencies or software.
- Do not create application source code.
- Do not modify the approved Figma designs, plugin or screenshots.
- Do not launch or build the application.
- Do not perform Git commits or pushes.
- Do not introduce unapproved frameworks or architectural changes.
- Do not fabricate execution results, model information or test evidence.
- Avoid unnecessary operations and token consumption.

The Engineer and Consultant will manually perform environment setup and application initialization during M5.

## 3. Project Identity

Project: AI Business Analyst

Brand: Nilsankar's Lab

Tagline: Explore. Experiment. Discover.

Website: https://nilsankar.vercel.app/

Category:
- Business Intelligence
- Generative AI
- Agentic AI
- Decision Support System

Mission: Transform structured business data into actionable, evidence-grounded business intelligence and management recommendations.

## 4. M4.1 — Overall System Architecture

Document the approved five-layer architecture:

1. Presentation layer
2. Application and API layer
3. Analytical engine
4. AI orchestration layer
5. Data and persistence layer

Approved frontend:
- Next.js App Router
- React
- JavaScript
- Tailwind CSS
- Recharts
- Lucide React

Approved backend:
- Python
- Flask
- Flask-CORS
- Pandas
- NumPy
- Openpyxl
- Pydantic v2
- Python sqlite3
- Requests
- OpenAI SDK
- python-dotenv
- Pytest
- Waitress for Windows-compatible release deployment

Architecture principles:
- Local-first browser application.
- Modular monolithic backend.
- REST API communication.
- Server-Sent Events for AI execution progress and validated response delivery.
- Independent deterministic analytics.
- Custom Python AI orchestration.
- Provider-independent LLM integration.
- SQLite and local filesystem persistence.
- No mandatory cloud service, registration or internet connection for core analytics.

Do not introduce Django, PostgreSQL, MongoDB, Redis, LangChain, vector databases, Docker, Kubernetes, Celery or WebSockets.

Google Drive API and Google OAuth 2.0 are optional future extensions after the core application is stable.

## 5. M4.2 — Data Ingestion and Storage

Document:

- CSV and XLSX ingestion.
- File format and content validation.
- Dataset profiling and column type inference.
- User correction of inferred column types and business context.
- Dataset metadata management.
- Original dataset preservation.
- User-approved cleaning operations.
- Processed dataset versioning.
- Dataset preview and pagination.
- In-memory DataFrame processing when required.
- Version-aware analytical caching.
- Project and dataset isolation.

Use SQLite for structured application records and local filesystem storage for original datasets, processed datasets, generated reports, caches and logs.

Proposed database entities:
- projects
- datasets
- dataset_columns
- analysis_results
- conversations
- messages
- reports
- settings

Use Python's built-in sqlite3 module with a repository pattern, parameterized queries, transactions, foreign-key enforcement, indexes and schema migrations.

Exclude runtime storage, confidential datasets, credentials and generated private reports from Git.

Credentials must not be stored as ordinary plaintext application settings. Final credential storage mechanisms will be selected during implementation.

## 6. M4.3 — Analytical Engine

Design an independent, reusable Python analytical engine capable of processing general-purpose structured business datasets.

Core analytical capabilities:
- Dataset profiling.
- Data quality assessment.
- Descriptive statistics.
- Business KPI calculation.
- Trend analysis.
- Period comparison.
- Group comparison.
- Correlation analysis.
- Outlier detection.
- Filtering and aggregation.
- Chart-ready data generation.

Proposed analytical functions:
- profile_dataset
- assess_data_quality
- calculate_statistics
- calculate_kpi
- analyze_trends
- analyze_correlation
- compare_groups
- compare_periods
- detect_outliers
- filter_dataset
- aggregate_data
- generate_chart_data

Business metrics must be calculated only when the required columns, units and business context are available.

Prioritize descriptive and diagnostic analytics. Predictive capabilities must remain limited to validated methods. Prescriptive recommendations should be evidence-grounded and AI-assisted.

Python must perform calculations. The LLM must interpret verified analytical results rather than invent numerical values.

Analytical results should contain structured evidence IDs, dataset IDs, dataset versions, calculation parameters, units, filters and execution status.

Advanced machine learning is outside the initial core scope.

## 7. M4.4 — AI Provider Integration

Document a provider-independent adapter architecture supporting:

- Ollama for local LLM execution.
- OpenAI API for cloud LLM execution.

Required capabilities:
- Provider connection testing.
- Connection status management.
- Model discovery.
- Capability-aware model selection.
- Unified provider interface.
- Structured output support where available.
- Tool calling where supported.
- Streaming.
- Cancellation.
- Error handling.
- Configurable execution limits.

Do not require users to manually enter a model name in the AI connection panel.

Implement automatic model discovery and a documented selection policy. Display the active model and handle ambiguous or incompatible model selections safely.

Never silently switch from local inference to a paid cloud provider.

Core analytics must remain functional when no AI provider is connected.

Cloud transmission of business data requires explicit user authorization.

## 8. M4.5 — Custom Agentic AI Architecture

Use a controlled single-agent architecture implemented in Python without external agent orchestration frameworks.

Document the execution flow:

User question → Context construction → LLM reasoning → Structured tool request → Pydantic validation → Authorized tool execution → Evidence generation → LLM interpretation → Response validation → User response.

Required modules:
- orchestrator.py
- model_selector.py
- context_builder.py
- providers/
- tools/
- validation/

The tool registry must expose only approved analytical operations.

Use Pydantic v2 for:
- Tool argument schemas.
- JSON Schema generation.
- Runtime argument validation.
- Structured evidence records.
- Structured AI response validation.

Adapt generated schemas to provider-specific requirements where necessary.

The LLM must not execute arbitrary Python code, shell commands, unauthorized filesystem operations or database queries.

Tools must operate only on authorized project datasets.

Proposed initial configurable execution limits:
- Maximum five reasoning/tool execution rounds.
- Maximum ten tool calls per request.
- Maximum one transient retry.
- Overall execution timeout of 180 seconds.
- Cancellation support.
- Repeated identical tool-call detection.

These are initial engineering defaults, subject to testing and refinement.

Use native tool calling when supported. Consider validated structured-request fallback for compatible models. Otherwise, restrict the model to interpretation of available analytical evidence.

## 9. M4.6 — Context Engineering and Conversation Memory

Document a custom context engineering architecture containing:

- System instructions.
- User question.
- Active dataset schema.
- Business context.
- Relevant conversation history.
- Verified analytical evidence.
- Available tool definitions.
- Execution context.

Required modules:
- context_builder.py
- token_manager.py
- memory_manager.py
- continuation_manager.py

Token management:
- Respect provider-specific and model-specific context limits.
- Reserve sufficient output tokens.
- Remove irrelevant context.
- Summarize older conversation history.
- Retrieve relevant evidence.
- Reduce unnecessary tool definitions.
- Split complex requests when appropriate.
- Preserve essential instructions, security constraints and supporting evidence.
- Clearly report insufficient context capacity.

Memory architecture:
- Short-term conversation memory.
- Summarized conversation memory.
- Persistent project and conversation records in SQLite.
- Project-level and conversation-level isolation.
- User-controlled deletion.

Original analytical evidence remains authoritative over generated summaries.

Include the proposed PTO (Please Turn Over) response continuation mechanism:

- Detect output-limit termination where supported.
- Preserve completed response content.
- Maintain continuation checkpoints.
- Continue unfinished sections without unnecessary repetition.
- Enforce continuation and execution limits.
- Avoid unexpected cloud API costs.

Document PTO as an application-level orchestration mechanism, not a modification of the Transformer or LLM architecture.

Do not guarantee that every model will stop at a clean semantic boundary.

Vector-based RAG and embedding databases are not required for the initial structured-data application.

## 10. M4.7 — Hallucination Prevention and Response Validation

Document a multi-stage validation architecture:

- Input validation.
- Tool argument validation.
- Structured response validation.
- Numerical verification.
- Evidence ID verification.
- Dataset version verification.
- Context consistency.
- Business rule validation.
- Unsupported causal claim detection.
- Uncertainty disclosure.

Classify analytical claims as:
- Verified findings.
- Evidence-supported interpretations.
- Hypotheses.
- Insufficient evidence.

Require significant dataset-derived claims to reference supporting evidence.

Do not present correlation as proof of causation.

Do not display arbitrary AI confidence percentages.

Pydantic validates data structures, not factual correctness. Custom validators must verify numerical and analytical claims against authoritative evidence.

Proposed validation modules:
- schema_validator.py
- numerical_validator.py
- evidence_validator.py
- claim_validator.py
- response_validator.py

Validation failure workflow:
1. Identify the unsupported or invalid claim.
2. Provide corrective evidence.
3. Allow one corrective regeneration within the overall execution budget.
4. Revalidate the response.
5. If validation still fails, return verified analytical results and disclose the limitation.

Do not stream unvalidated factual claims as finalized findings. Stream execution progress or validated response segments.

Treat dataset content as untrusted data rather than instructions.

Security requirements:
- Prompt injection mitigation.
- Strict tool authorization.
- Project and dataset isolation.
- Credential protection.
- Restricted filesystem access.
- Explicit cloud authorization.
- Sensitive information redaction.
- Protection of original datasets.
- Safe error handling.

Do not claim that the system eliminates all hallucinations. Document semantic validation limitations.

## 11. M4.8 — API Contracts and Project Structure

Use versioned REST endpoints under /api/v1.

Document the proposed API endpoints:

- GET /health
- GET /projects
- POST /projects
- POST /datasets/import
- GET /datasets
- GET /datasets/{id}/preview
- GET /datasets/{id}/profile
- GET /datasets/{id}/quality
- POST /datasets/{id}/clean
- POST /analytics/execute
- POST /ai/connect
- POST /ai/test
- GET /ai/status
- POST /ai/disconnect
- POST /ai/chat
- POST /ai/insights
- POST /ai/cancel
- GET /conversations
- POST /reports/generate
- GET /reports/{id}/download
- GET /settings
- PATCH /settings

Use consistent JSON response contracts for non-streaming API operations containing success, data and error fields.

Use appropriate HTTP status codes and Pydantic request and response schemas.

Document separate contracts for file uploads, file downloads and SSE streams.

Proposed frontend routes:
- /
- /data-import
- /data-explorer
- /data-quality
- /analytics
- /ai-insights
- /root-cause
- /risks
- /opportunities
- /consultant
- /reports
- /settings

Preserve the approved Figma design system and Nilsankar's Lab branding.

Document the following proposed repository organization:

- frontend/
  - app/
  - components/
  - hooks/
  - lib/api/
  - public/
- backend/
  - app.py
  - config.py
  - api/
  - schemas/
  - services/
  - analytics/
  - ai/
    - providers/
    - tools/
    - validation/
  - database/
    - migrations/
    - repositories/
  - reports/
  - security/
  - utils/
  - requirements.txt
- storage/
  - database/
  - datasets/original/
  - datasets/processed/
  - reports/
  - cache/
  - logs/
- sample-data/
- tests/
  - unit/
  - integration/
  - ai/
  - fixtures/
- design/
- docs/
- codex-evidence/
- setup.bat
- start.bat
- .env.example
- .gitignore
- AGENTS.md
- README.md
- LICENSE

This is a proposed implementation blueprint. Do not create application folders or source files during M4.

## 12. M4.9 — Implementation Roadmap

Document the approved milestone sequence:

M1 — Project Understanding (completed)

M2 — Design System (completed)

M3 — Complete UI/UX (completed)

M4 — System Architecture (current)

M5 — Environment and Application Foundation
- Environment verification.
- Next.js initialization.
- Python virtual environment.
- Backend dependency installation.
- SQLite initialization.
- Frontend-backend connectivity.

M6 — Frontend Implementation
- Design tokens.
- Reusable components.
- Sidebar and navigation.
- All approved application screens.
- AI connection panel.

M7 — Data Management Engine
- Ingestion.
- Storage.
- Profiling.
- Data Explorer.
- Data Quality.
- Cleaning and version management.

M8 — Analytical Engine
- Statistics.
- KPIs.
- Trends and comparisons.
- Correlation and outliers.
- Evidence records.
- Analytics Studio integration.

M9 — AI Provider Integration
- Common provider interface.
- Ollama adapter.
- OpenAI adapter.
- Model selection.
- Streaming and cancellation.
- Connection panel integration.

M10 — Agentic AI Engine
- Pydantic tool schemas.
- Tool registry and executor.
- Custom orchestration.
- Context engineering.
- Token management.
- Conversation memory.
- PTO continuation.
- Response validation.

M11 — Business Intelligence Modules
- AI Insights.
- Potential Root Cause Analysis.
- Risk Assessment.
- Opportunity Identification.
- AI Business Consultant.

M12 — Executive Reports and Settings
- Report generation.
- Export.
- Application settings.
- Storage management.
- Privacy and credential management.

M13 — System Integration and Testing.

M14 — Engineering Review and Refinement.

M15 — Documentation and Runnable Release.

M16 — Automation and Competition Submission.

Include acceptance criteria, dependencies and completion gates for every milestone.

Testing and documentation must occur throughout development.

The expected competition deadline is approximately 3 January 2027, pending official confirmation. Do not represent this as a verified deadline.

## 13. Testing Strategy

Document unit, integration, security, performance and AI validation testing.

Include test scenarios for:
- Valid and invalid CSV/XLSX files.
- Missing and malformed data.
- Original dataset preservation.
- Numerical accuracy.
- Invalid analytical requests.
- Invalid Pydantic schemas.
- Fabricated evidence IDs.
- Unsupported causal claims.
- Stale dataset evidence.
- Prompt injection attempts.
- Provider connection failures.
- Tool execution limits.
- Cancellation.
- Context overflow.
- Response continuation.
- Project isolation.
- Credential protection.
- Verified analytical fallback.

Use deterministic fixtures and mocked AI providers where appropriate to avoid unnecessary API costs.

Document manual acceptance testing separately from automated testing.

Do not claim that planned tests have already been executed.

## 14. Competition Lifecycle Alignment

Map the project milestones to all eight mandatory lifecycle stages:

1. Understand
2. Plan
3. Build
4. Test
5. Review
6. Document
7. Ship
8. Automate

Preserve the competition requirements:
- Public GitHub repository.
- Meaningful commit history.
- AGENTS.md.
- Automated tests.
- Codex Evidence Pack.
- Runnable release or live application.
- No confidential employer code, customer data or credentials.

The planned delivery is a Windows-compatible runnable GitHub release with documented prerequisites, setup.bat and start.bat.

Do not fabricate completed lifecycle activities.

## 15. Required Documentation Deliverables

Create:

- docs/system-architecture.md
- docs/technology-stack.md
- docs/data-architecture.md
- docs/analytical-engine.md
- docs/ai-architecture.md
- docs/context-and-memory.md
- docs/validation-and-security.md
- docs/api-specification.md
- docs/project-structure.md
- docs/implementation-roadmap.md
- docs/testing-strategy.md

Include Mermaid diagrams where appropriate for:
- Overall system architecture.
- Data ingestion and storage.
- Analytical execution.
- AI provider integration.
- Agentic execution flow.
- Context and memory management.
- Response validation.
- API communication.
- Implementation dependencies.

Keep the documentation consistent, practical and free of unnecessary duplication.

Clearly distinguish approved architectural decisions, proposed implementation defaults, unresolved technical details and optional future enhancements.

Update README.md with appropriate architecture documentation links.

Update AGENTS.md only where necessary to reflect approved engineering constraints and development practices. Preserve existing applicable instructions.

## 16. Codex Evidence Pack

Create:

- codex-evidence/02-plan/M4-prompt.md
- codex-evidence/02-plan/M4-task-log.md

Preserve the exact submitted prompt in M4-prompt.md.

Record:
- Milestone objective.
- Scope and restrictions.
- Architecture decisions.
- Codex capabilities actually used.
- Files inspected.
- Files created or modified.
- Validation checks actually performed.
- Issues encountered.
- Unresolved technical considerations.
- Final execution outcome.

Record model, reasoning configuration and execution duration only when directly available. Otherwise mark them as pending Engineer verification.

Do not invent Git commit hashes or execution evidence.

Do not update the central Git history with a nonexistent M4 commit.

## 17. Documentation Verification

Perform lightweight documentation verification only:

- Check consistency across documents.
- Check Markdown formatting.
- Check internal relative links.
- Review Mermaid diagram syntax.
- Verify alignment with existing requirements and approved designs.
- Check Git diff and whitespace errors.
- Confirm that no application source code, dependencies or runtime artifacts were introduced.

Distinguish static inspection from actual rendered diagram verification.

## 18. Final Response

Provide a concise completion report containing:

1. Milestone status.
2. Files created.
3. Files modified.
4. Architecture decisions documented.
5. Validation checks performed and their actual results.
6. Unresolved decisions or limitations.
7. Confirmation that no application initialization, dependency installation, build, launch, commit or push occurred.
8. Readiness for Engineer review and M4 Git checkpoint.

Stop after completing M4.

Do not proceed to M5 without explicit authorization.