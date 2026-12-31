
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

        connection.execute("""
            CREATE TABLE IF NOT EXISTS website_scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                start_url TEXT NOT NULL,
                page_count INTEGER DEFAULT 0,
                basic_issue_count INTEGER DEFAULT 0,
                axe_violation_count INTEGER DEFAULT 0,
                snapshot_json TEXT NOT NULL
            )
        """)

        connection.commit()


def save_website_scan(scan_data):
    """Persist a successful website scan summary and page-level findings."""
    if not isinstance(scan_data, dict) or not scan_data.get("pages"):
        raise ValueError("A successful website scan with page data is required.")

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    snapshot_json = json.dumps(scan_data, default=str)

    with sqlite3.connect(DATABASE_PATH) as connection:
        cursor = connection.execute("""
            INSERT INTO website_scan_history (
                created_at, start_url, page_count,
                basic_issue_count, axe_violation_count, snapshot_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            created_at,
            str(scan_data.get("start_url", "")),
            int(scan_data.get("page_count", 0)),
            int(scan_data.get("basic_issue_count", 0)),
            int(scan_data.get("axe_violation_count", 0)),
            snapshot_json
        ))
        connection.commit()
        return cursor.lastrowid


def get_website_scan_history(limit=50, start_url=None):
    """Return recent saved website scans, optionally for one starting URL."""
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.row_factory = sqlite3.Row
        if start_url:
            rows = connection.execute("""
                SELECT * FROM website_scan_history
                WHERE start_url = ?
                ORDER BY id DESC LIMIT ?
            """, (start_url, int(limit))).fetchall()
        else:
            rows = connection.execute("""
                SELECT * FROM website_scan_history
                ORDER BY id DESC LIMIT ?
            """, (int(limit),)).fetchall()

    records = []
    for row in rows:
        item = dict(row)
        item["snapshot"] = json.loads(item.pop("snapshot_json"))
        records.append(item)
    return records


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
