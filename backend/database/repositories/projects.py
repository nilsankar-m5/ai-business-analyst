from uuid import uuid4


def create(connection, name):
    project_id = uuid4().hex
    connection.execute(
        "INSERT INTO projects(id, name) VALUES (?, ?)", (project_id, name)
    )
    return get(connection, project_id)


def get(connection, project_id):
    return connection.execute(
        "SELECT * FROM projects WHERE id = ?", (project_id,)
    ).fetchone()


def list_page(connection, limit, offset):
    return connection.execute(
        "SELECT * FROM projects ORDER BY updated_at DESC, id LIMIT ? OFFSET ?", (limit, offset)
    ).fetchall()


def count(connection):
    return connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0]


def dataset_page(connection, project_id, limit, offset):
    items = connection.execute("""
        SELECT * FROM datasets WHERE project_id = ? ORDER BY created_at DESC, id LIMIT ? OFFSET ?
    """, (project_id, limit, offset)).fetchall()
    total = connection.execute("SELECT COUNT(*) FROM datasets WHERE project_id = ?", (project_id,)).fetchone()[0]
    return items, total


def summary(connection):
    return {
        "project_count": count(connection),
        "dataset_count": connection.execute("SELECT COUNT(*) FROM datasets").fetchone()[0],
        "recent_projects": [dict(row) for row in list_page(connection, 5, 0)],
    }
