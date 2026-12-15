import sqlite3

from flask import Flask, jsonify
from flask_cors import CORS

from database.connection import (
    get_connection,
    initialize_database,
)

app = Flask(__name__)

# Allow requests from the local Next.js frontend
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                "http://localhost:3000",
                "http://127.0.0.1:3000",
            ]
        }
    },
)

initialize_database()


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