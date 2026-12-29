
import sqlite3
import json

from pathlib import Path
from datetime import datetime


# Database is created inside the project folder.
DATABASE_PATH = Path(__file__).with_name(
    "visionaccess_history.db"
)


def initialize_database():

    with sqlite3.connect(DATABASE_PATH) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS audit_history (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                created_at TEXT,

                image_name TEXT,

                image_hash TEXT,

                score INTEGER,

                status TEXT,

                total_issues INTEGER,

                snapshot_json TEXT NOT NULL

            )
        """)

        connection.commit()


def save_audit(snapshot, image_name="", image_hash=""):

    if not isinstance(snapshot, dict):
        raise ValueError("Audit snapshot must be a dictionary.")

    snapshot_json = json.dumps(
        snapshot,
        default=str
    )

    created_at = snapshot.get(
        "Date",
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    with sqlite3.connect(DATABASE_PATH) as connection:

        cursor = connection.execute("""
            INSERT INTO audit_history (
                created_at,
                image_name,
                image_hash,
                score,
                status,
                total_issues,
                snapshot_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            created_at,
            image_name,
            image_hash,
            snapshot.get("Score", 0),
            snapshot.get("Status", "Unknown"),
            snapshot.get("Total Issues", 0),
            snapshot_json
        ))

        connection.commit()

        return cursor.lastrowid


def get_audit_history(limit=50):

    with sqlite3.connect(DATABASE_PATH) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT *
            FROM audit_history
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    history = []

    for row in rows:

        record = dict(row)

        record["snapshot"] = json.loads(
            record["snapshot_json"]
        )

        history.append(record)

    return history


def get_audit_by_id(audit_id):

    with sqlite3.connect(DATABASE_PATH) as connection:

        connection.row_factory = sqlite3.Row

        row = connection.execute("""
            SELECT *
            FROM audit_history
            WHERE id = ?
        """, (audit_id,)).fetchone()

    if row is None:
        return None

    record = dict(row)

    record["snapshot"] = json.loads(
        record["snapshot_json"]
    )

    return record


# Create the database and table when this module loads.
initialize_database()
