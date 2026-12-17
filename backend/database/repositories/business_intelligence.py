"""Scoped BI snapshots. Calculation payloads remain in analytical_results."""


def insert(db, result):
    scope = result.scope
    db.execute("""
        INSERT INTO business_intelligence_results
        (id, project_id, dataset_id, version_id, version_sha256, module, created_at, result_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (str(result.id), scope.project_id, scope.dataset_id, scope.version_id, result.version_sha256,
          result.module, result.created_at.isoformat(), result.model_dump_json()))


def get(db, scope, result_id):
    return db.execute("""
        SELECT * FROM business_intelligence_results
        WHERE project_id=? AND dataset_id=? AND version_id=? AND id=?
    """, (scope.project_id, scope.dataset_id, scope.version_id, str(result_id))).fetchone()


def page(db, scope, module, limit, offset):
    return db.execute("""
        SELECT id, module, created_at, json_extract(result_json, '$.objective') AS objective,
               json_extract(result_json, '$.status') AS status
        FROM business_intelligence_results
        WHERE project_id=? AND dataset_id=? AND version_id=? AND module=?
        ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?
    """, (scope.project_id, scope.dataset_id, scope.version_id, module, limit, offset)).fetchall()
