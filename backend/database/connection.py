import sqlite3

from config import DATABASE_PATH, initialize_storage


def get_connection():
    initialize_storage()

    connection = sqlite3.connect(DATABASE_PATH)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
    except sqlite3.Error:
        connection.close()
        raise

    return connection


def initialize_database():
    connection = get_connection()

    try:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.commit()
    finally:
        connection.close()