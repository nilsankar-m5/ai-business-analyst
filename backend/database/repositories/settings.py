"""Non-secret local application preferences."""


def read(db):
    row = db.execute("SELECT preferences_json FROM application_preferences WHERE id=1").fetchone()
    return row[0] if row else None


def save(db, payload):
    db.execute("""
        INSERT INTO application_preferences(id, preferences_json) VALUES (1, ?)
        ON CONFLICT(id) DO UPDATE SET preferences_json=excluded.preferences_json
    """, (payload,))
