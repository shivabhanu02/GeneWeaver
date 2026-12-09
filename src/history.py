
import json
import sqlite3
from pathlib import Path
from datetime import datetime


# --------------------------------------------------
# Database Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATABASE_DIR / "geneweaver_history.db"


# --------------------------------------------------
# Database Connection
# --------------------------------------------------

def get_connection():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


# --------------------------------------------------
# Initialize Database
# --------------------------------------------------

def initialize_database():
    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_date TEXT NOT NULL,
                records_processed INTEGER DEFAULT 0,
                chunks_aligned INTEGER DEFAULT 0,
                guide_matches_found INTEGER DEFAULT 0,
                execution_backends TEXT,
                result_json TEXT NOT NULL
            )
        """)

        connection.commit()


# --------------------------------------------------
# Save Analysis
# --------------------------------------------------

def save_analysis(result):
    summary = result.get("summary", {})

    analysis_date = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    with get_connection() as connection:

        cursor = connection.execute(
            """
            INSERT INTO analysis_history (
                analysis_date,
                records_processed,
                chunks_aligned,
                guide_matches_found,
                execution_backends,
                result_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                analysis_date,
                summary.get("records_processed", 0),
                summary.get("chunks_aligned", 0),
                summary.get("guide_matches_found", 0),
                json.dumps(
                    summary.get("alignment_backends", [])
                ),
                json.dumps(result, default=str),
            ),
        )

        connection.commit()

        return cursor.lastrowid


# --------------------------------------------------
# Get All Analysis History
# --------------------------------------------------

def get_all_history():
    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                id,
                analysis_date,
                records_processed,
                chunks_aligned,
                guide_matches_found,
                execution_backends
            FROM analysis_history
            ORDER BY id DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


# --------------------------------------------------
# Get One Analysis
# --------------------------------------------------

def get_analysis_by_id(analysis_id):
    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT *
            FROM analysis_history
            WHERE id = ?
            """,
            (analysis_id,),
        ).fetchone()

        if row is None:
            return None

        analysis = dict(row)

        analysis["result"] = json.loads(
            analysis.pop("result_json")
        )

        analysis["execution_backends"] = json.loads(
            analysis["execution_backends"] or "[]"
        )

        return analysis


# --------------------------------------------------
# Delete One Analysis
# --------------------------------------------------

def delete_analysis(analysis_id):
    with get_connection() as connection:

        cursor = connection.execute(
            """
            DELETE FROM analysis_history
            WHERE id = ?
            """,
            (analysis_id,),
        )

        connection.commit()

        return cursor.rowcount > 0
