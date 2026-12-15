# Proposed project structure

This is a blueprint for implementation beginning in M5. The approved [Figma design](../design/design-specification.md) and Nilsankar's Lab branding guide the application. AI Connection is a shared shell panel and the collapsed sidebar is shell state.

| Next.js route | Screen |
| --- | --- |
| / | Home |
| /data-import | Data Import |
| /data-explorer | Data Explorer |
| /data-quality | Data Quality |
| /analytics | Analytics Studio |
| /ai-insights | AI Insights |
| /root-cause | Root Cause |
| /risks | Risk Assessment |
| /opportunities | Opportunities |
| /consultant | AI Consultant |
| /reports | Reports |
| /settings | Settings |

~~~text
frontend/
  app/
  components/
  hooks/
  lib/api/
  public/
backend/
  app.py
  config.py
  api/
  schemas/
  services/
  analytics/
  ai/
    orchestrator.py
    model_selector.py
    context_builder.py
    token_manager.py
    memory_manager.py
    continuation_manager.py
    providers/
    tools/
    validation/
  database/
    migrations/
    repositories/
  reports/
  security/
  utils/
  requirements.txt
storage/
  database/
  datasets/original/
  datasets/processed/
  reports/
  cache/
  logs/
sample-data/
tests/
  unit/
  integration/
  ai/
  fixtures/
design/
docs/
codex-evidence/
setup.bat
start.bat
.env.example
.gitignore
AGENTS.md
README.md
LICENSE
~~~

Frontend API access belongs under lib/api. Flask handlers delegate to services, with persistence behind repositories and the analytics engine independent of HTTP. Release scripts configure loopback startup and documented prerequisites. During implementation, update ignore rules for runtime storage and explicitly permit safe sample fixtures where needed. The license selection and release bundle contents remain open. See the [API specification](api-specification.md) and [technology stack](technology-stack.md).
