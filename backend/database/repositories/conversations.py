"""Queries shared by the scoped conversation and continuation service."""


def get(db, project_id, conversation_id):
    return db.execute("SELECT * FROM conversations WHERE project_id=? AND id=?",
                      (project_id, conversation_id)).fetchone()


def list_page(db, project_id, limit, offset):
    return db.execute("""
        SELECT * FROM conversations WHERE project_id=?
        ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?
    """, (project_id, limit, offset)).fetchall()


def messages(db, conversation_id, limit, *, before=None):
    return db.execute("""
        SELECT * FROM conversation_messages
        WHERE conversation_id=? AND (? IS NULL OR sequence < ?)
        ORDER BY sequence DESC LIMIT ?
    """, (conversation_id, before, before, limit)).fetchall()


def checkpoint(db, conversation_id, execution_id):
    return db.execute("""
        SELECT * FROM continuation_checkpoints WHERE conversation_id=? AND execution_id=?
    """, (conversation_id, execution_id)).fetchone()
