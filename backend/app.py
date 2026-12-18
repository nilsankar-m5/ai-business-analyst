import os
import sqlite3

from flask import Flask, jsonify
from flask_cors import CORS
from config import APP_IDENTITY, APP_VERSION
from database import connection

from database.connection import (
    get_connection,
    initialize_database,
)

from ai.connection import ConnectionManager
from ai.agent.orchestrator import AgentOrchestrator
from api.agent import agent_api
from api.agent_jobs import AgentJobs
from api.ai import ai_api
from api.analytics import analytics_api
from api.business_intelligence import bi_api
from analytics.business_intelligence import BusinessIntelligence
from api.datasets import dataset_api
from api.report_settings import reports_api, settings_api
from services.application_reset import ApplicationReset, own_storage, protect_requests
from services.application_settings import ApplicationSettings
from services.dataset_quality import DatasetQuality
from services.dataset_storage import DatasetStorage
from services.executive_reports import ExecutiveReports
from services.import_validation import ImportLimits, ImportValidationError
from services.managed_storage import ManagedStorage

app = Flask(__name__)
app.config["TRUSTED_HOSTS"] = ["localhost", "127.0.0.1", "::1"]
LOCAL_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")

# Allow requests from the local Next.js frontend
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": LOCAL_ORIGINS,
            "expose_headers": ["Content-Disposition"],
        }
    },
)

database_path = connection.DATABASE_PATH
storage_root = database_path.parent.parent
storage_root.mkdir(exist_ok=True)
app.extensions["storage_ownership"] = own_storage(storage_root)
initialize_database()
limits = ImportLimits(max_file_bytes=int(os.environ.get("DATASET_MAX_FILE_BYTES", "100000000")))
settings = ApplicationSettings(upload_ceiling=limits.max_file_bytes)
storage = DatasetStorage(limits=limits, settings=settings)
quality = DatasetQuality(storage, preview_ttl_seconds=int(os.environ.get("CLEANING_PREVIEW_TTL_SECONDS", "900")))
app.register_blueprint(dataset_api(storage, quality, LOCAL_ORIGINS))
app.register_blueprint(analytics_api(storage, LOCAL_ORIGINS))
manager = ConnectionManager()
app.register_blueprint(ai_api(manager, LOCAL_ORIGINS))
agent = AgentOrchestrator(storage, manager)
jobs = AgentJobs()
app.register_blueprint(agent_api(agent, LOCAL_ORIGINS, jobs=jobs))
app.register_blueprint(bi_api(BusinessIntelligence(storage, agent), manager, jobs, LOCAL_ORIGINS))
app.register_blueprint(reports_api(ExecutiveReports(storage, settings=settings), LOCAL_ORIGINS))
reset = ApplicationReset(storage_root, get_connection, manager, jobs, database_name=database_path.name)
try:
    reset.recover()
except ImportValidationError as error:
    app.logger.warning("Application reset recovery needs attention (%s)", error.code)
app.wsgi_app = protect_requests(app.wsgi_app, reset)
app.register_blueprint(settings_api(settings, ManagedStorage(), LOCAL_ORIGINS, reset=reset))


@app.get("/api/v1/health")
def health():
    try:
        connection = get_connection()

        try:
            connection.execute("SELECT 1").fetchone()
        finally:
            connection.close()

        return jsonify({
            "success": True,
            "data": {
                "application": APP_IDENTITY["name"],
                "version": APP_VERSION,
                "backend": "online",
                "database": "connected"
            },
            "error": None
        }), 200

    except (sqlite3.Error, OSError) as error:
        app.logger.warning("Database health check failed (%s)", type(error).__name__)

        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "DATABASE_UNAVAILABLE",
                "message": "Database connection failed"
            }
        }), 503


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
