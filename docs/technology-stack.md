# Technology stack

## Approved stack

| Area | Technology and role |
| --- | --- |
| Browser | Next.js App Router, React and JavaScript for routes and UI. Tailwind CSS maps approved Figma tokens. Recharts displays chart-ready series. Lucide React provides consistent icons. Motion is approved for short UI transitions via motion/react with reduced-motion support. |
| API | Python, Flask and Flask-CORS. Pydantic v2 validates API boundaries, tool arguments, evidence and AI response structure. |
| Analytics | Pandas and NumPy for analytical processing. Openpyxl reads XLSX workbooks. PyArrow reads and writes Apache Parquet for processed dataset versions. |
| Persistence | Python's built-in sqlite3, repository classes and the local filesystem. |
| AI | Requests 2.34.2 for local Ollama, OpenAI SDK 3.69.1 for the Responses API, and Pydantic 2.14.4 for the common provider contracts. Custom Python orchestration for context, tools and evidence validation remains planned. |
| Runtime | python-dotenv for local environment configuration. Waitress runs the production Flask API from `backend` with `.venv/Scripts/python.exe production.py` on `127.0.0.1:5000`. Flask's development command is `.venv/Scripts/python.exe app.py`. |
| Quality and workflow | Pytest, Figma, Markdown and Mermaid, Git and GitHub. |

REST and Server-Sent Events are the approved transports. Django, PostgreSQL, MongoDB, Redis, LangChain, vector databases, Docker, Kubernetes, Celery and WebSockets are outside the approved stack. Google Drive API and Google OAuth 2.0 are optional future integrations.

During M5 the Engineer and Consultant verify supported Node.js and Python versions, choose compatible package versions, record reproducible install commands and define loopback startup ports. M15 verifies the Windows package and documents prerequisites, setup.bat and start.bat. See the [roadmap](implementation-roadmap.md).

## Local AI connection implementation

Model policy and lifecycle use the existing Python/Pydantic contracts and SQLite migration runner. Windows credential protection uses standard-library `ctypes` bindings to DPAPI and Windows file security APIs, with a session-only fallback. No dependency or GPU-specific package was added.
