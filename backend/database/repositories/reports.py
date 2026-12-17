"""Storage for immutable, scope-bound executive report snapshots."""

def insert(db, snapshot, payload):
    scope = snapshot.scope
    db.execute("""
        INSERT INTO executive_reports
          (id, project_id, dataset_id, version_id, version_sha256, title, created_at, snapshot_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (str(snapshot.id), scope.project_id, scope.dataset_id, scope.version_id, snapshot.version_sha256,
          snapshot.title, snapshot.created_at.isoformat(), payload))


def get(db, scope, report_id):
    return db.execute("""
        SELECT * FROM executive_reports
        WHERE project_id=? AND dataset_id=? AND version_id=? AND id=?
    """, (scope.project_id, scope.dataset_id, scope.version_id, str(report_id))).fetchone()


def page(db, scope, limit, offset):
    return db.execute("""
        SELECT id, title, created_at, version_id FROM executive_reports
        WHERE project_id=? AND dataset_id=? AND version_id=?
        ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?
    """, (scope.project_id, scope.dataset_id, scope.version_id, limit, offset)).fetchall()


def delete(db, scope, report_id):
    return db.execute("""
        DELETE FROM executive_reports WHERE project_id=? AND dataset_id=? AND version_id=? AND id=?
    """, (scope.project_id, scope.dataset_id, scope.version_id, str(report_id))).rowcount == 1
