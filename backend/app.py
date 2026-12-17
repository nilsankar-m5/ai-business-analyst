import os
import sqlite3

from flask import Flask, jsonify
from flask_cors import CORS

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
from services.dataset_quality import DatasetQuality
from services.dataset_storage import DatasetStorage
from services.import_validation import ImportLimits

app = Flask(__name__)
app.config["TRUSTED_HOSTS"] = ["localhost", "127.0.0.1", "::1"]
LOCAL_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")

# Allow requests from the local Next.js frontend
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": LOCAL_ORIGINS
        }
    },
)

initialize_database()
storage = DatasetStorage(limits=ImportLimits(max_file_bytes=int(os.environ.get("DATASET_MAX_FILE_BYTES", "100000000"))))
quality = DatasetQuality(storage, preview_ttl_seconds=int(os.environ.get("CLEANING_PREVIEW_TTL_SECONDS", "900")))
app.register_blueprint(dataset_api(storage, quality, LOCAL_ORIGINS))
app.register_blueprint(analytics_api(storage, LOCAL_ORIGINS))
manager = ConnectionManager()
app.register_blueprint(ai_api(manager, LOCAL_ORIGINS))
agent = AgentOrchestrator(storage, manager)
jobs = AgentJobs()
app.register_blueprint(agent_api(agent, LOCAL_ORIGINS, jobs=jobs))
app.register_blueprint(bi_api(BusinessIntelligence(storage, agent), manager, jobs, LOCAL_ORIGINS))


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
                "application": "AI Business Analyst",
                "backend": "online",
                "database": "connected"
            },
            "error": None
        }), 200

    except (sqlite3.Error, OSError):
        app.logger.exception("Database health check failed")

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
