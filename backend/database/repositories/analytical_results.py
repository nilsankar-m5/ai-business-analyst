"""Read and write immutable analytical evidence snapshots."""

import json

from analytics.contracts import AnalyticalResult


def insert(connection, result, request_json, result_json):
    evidence = result.evidence
    calculation = evidence.calculation
    connection.execute("""
        INSERT INTO analytical_results (
            id, evidence_id, project_id, dataset_id, version_id, version_sha256,
            operation, formula_id, method_revision, status, created_at, request_json, result_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        str(result.id), str(evidence.id), calculation.project_id, calculation.dataset_id,
        calculation.version_id, calculation.version_sha256, calculation.operation,
        calculation.formula_id, calculation.method_version, calculation.status,
        evidence.generated_at.isoformat(timespec="microseconds"), request_json, result_json,
    ))


def get(connection, project_id, result_id):
    row = connection.execute("""
        SELECT r.request_json, r.result_json, v.version_number
        FROM analytical_results r JOIN dataset_versions v ON v.id = r.version_id
        WHERE r.project_id = ? AND r.id = ?
    """, (project_id, result_id)).fetchone()
    if row is None:
        return None
    return {
        "request": json.loads(row["request_json"]),
        "result": AnalyticalResult.model_validate_json(row["result_json"]).model_dump(mode="json"),
        "version_number": row["version_number"],
    }


def page(connection, query):
    # Column names are fixed here. Every caller-supplied value is a bound parameter.
    conditions = ["r.project_id = ?"]
    values = [query.project_id]
    for name in ("dataset_id", "version_id", "operation"):
        value = getattr(query, name)
        if value is not None:
            conditions.append(f"r.{name} = ?")
            values.append(value)
    where = " AND ".join(conditions)
    rows = connection.execute(f"""
        SELECT r.id, r.evidence_id, r.dataset_id, r.version_id, v.version_number, r.operation,
               r.formula_id, r.method_revision, r.status, r.created_at
        FROM analytical_results r JOIN dataset_versions v ON v.id = r.version_id
        WHERE {where}
        ORDER BY r.created_at DESC, r.id DESC LIMIT ? OFFSET ?
    """, (*values, query.page_size, (query.page - 1) * query.page_size))
    return [dict(row) for row in rows], connection.execute(
        f"SELECT COUNT(*) FROM analytical_results r WHERE {where}", values,
    ).fetchone()[0]
