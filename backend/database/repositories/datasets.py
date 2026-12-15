def insert(connection, record):
    connection.execute("""
        INSERT INTO datasets (
            id, project_id, name, original_filename, source_format, source_key,
            source_sha256, source_size, worksheet, parsing_options, active_version_id
        ) VALUES (
            :id, :project_id, :name, :original_filename, :source_format, :source_key,
            :source_sha256, :source_size, :worksheet, :parsing_options, :active_version_id
        )
    """, record)


def get(connection, project_id, dataset_id):
    return connection.execute(
        "SELECT * FROM datasets WHERE project_id = ? AND id = ?",
        (project_id, dataset_id),
    ).fetchone()


def list_for_project(connection, project_id):
    return connection.execute(
        "SELECT * FROM datasets WHERE project_id = ? ORDER BY created_at, id",
        (project_id,),
    ).fetchall()


def matching_sources(connection, project_id, checksum):
    return connection.execute("""
        SELECT id, original_filename, source_format, worksheet, parsing_options
        FROM datasets WHERE project_id = ? AND source_sha256 = ? ORDER BY created_at, id
    """, (project_id, checksum)).fetchall()


def set_active(connection, project_id, dataset_id, version_id):
    return connection.execute("""
        UPDATE datasets SET active_version_id = ?, updated_at = CURRENT_TIMESTAMP
        WHERE project_id = ? AND id = ?
          AND EXISTS (SELECT 1 FROM dataset_versions WHERE dataset_id = ? AND id = ?)
    """, (version_id, project_id, dataset_id, dataset_id, version_id)).rowcount
