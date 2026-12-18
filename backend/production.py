"""Run the local API on a Windows-compatible production WSGI server."""

from waitress import serve

from app import app, reset, storage


def main():
    removed = storage.recover_unpublished(staging_only=True) if not reset.pending else 0
    if removed:
        app.logger.warning("Recovered %d abandoned dataset staging files", removed)
    # Concurrent workers keep status and cancellation available during SSE.
    serve(app, host="127.0.0.1", port=5000, threads=8, max_request_body_size=storage.limits.max_request_bytes)


if __name__ == "__main__":
    main()
