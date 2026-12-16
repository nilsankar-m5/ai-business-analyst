"""Non-secret preferences for the local AI connection."""

def read(connection):
    row = connection.execute("SELECT preferences_json FROM ai_connection_preferences WHERE id = 1").fetchone()
    return row[0] if row is not None else None


def save(connection, preferences_json):
    connection.execute("""
        INSERT INTO ai_connection_preferences (id, preferences_json) VALUES (1, ?)
        ON CONFLICT(id) DO UPDATE SET preferences_json = excluded.preferences_json
    """, (preferences_json,))
