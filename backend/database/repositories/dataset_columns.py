def insert(connection, version_id, columns):
    connection.executemany("""
        INSERT INTO dataset_columns(version_id, position, name, inferred_type)
        VALUES (?, ?, ?, ?)
    """, ((version_id, position, name, kind)
            for position, (name, kind) in enumerate(columns)))


def list_for_version(connection, project_id, dataset_id, version_id):
    return connection.execute("""
        SELECT c.* FROM dataset_columns AS c
        JOIN dataset_versions AS v ON v.id = c.version_id
        JOIN datasets AS d ON d.id = v.dataset_id
        WHERE d.project_id = ? AND d.id = ? AND v.id = ? ORDER BY c.position
    """, (project_id, dataset_id, version_id)).fetchall()


def set_role(connection, project_id, dataset_id, version_id, column, role):
    return connection.execute("""
        UPDATE dataset_columns SET semantic_role = ? WHERE version_id = ? AND name = ?
          AND EXISTS (
              SELECT 1 FROM dataset_versions AS v JOIN datasets AS d ON d.id = v.dataset_id
              WHERE v.id = ? AND d.id = ? AND d.project_id = ?
          )
    """, (role, version_id, column, version_id, dataset_id, project_id)).rowcount
