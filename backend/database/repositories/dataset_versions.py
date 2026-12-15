def insert(connection, record):
    connection.execute("""
        INSERT INTO dataset_versions (
            id, dataset_id, version_number, parent_version_id, storage_format,
            storage_key, sha256, size_bytes, row_count, column_count, transformation_json, confirmation_id
        ) VALUES (
            :id, :dataset_id, :version_number, :parent_version_id, :storage_format,
            :storage_key, :sha256, :size_bytes, :row_count, :column_count, :transformation_json, :confirmation_id
        )
    """, record)


def get(connection, project_id, dataset_id, version_id):
    return connection.execute("""
        SELECT v.* FROM dataset_versions AS v JOIN datasets AS d ON d.id = v.dataset_id
        WHERE d.project_id = ? AND d.id = ? AND v.id = ?
    """, (project_id, dataset_id, version_id)).fetchone()


def list_for_dataset(connection, project_id, dataset_id):
    return connection.execute("""
        SELECT v.* FROM dataset_versions AS v JOIN datasets AS d ON d.id = v.dataset_id
        WHERE d.project_id = ? AND d.id = ? ORDER BY v.version_number
    """, (project_id, dataset_id)).fetchall()


def next_number(connection, dataset_id):
    return connection.execute("""
        SELECT COALESCE(MAX(version_number), 0) + 1
        FROM dataset_versions WHERE dataset_id = ?
    """, (dataset_id,)).fetchone()[0]
