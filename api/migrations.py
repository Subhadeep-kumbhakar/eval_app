"""Lightweight schema migrations (the project has no Alembic).

`init_database()` creates missing tables, then adds any column listed in
`COLUMN_MIGRATIONS` that an older database lacks. When you add a column to an
existing table in api/models.py, add one entry here; nothing else is needed.
"""
import logging
import time

from sqlalchemy import inspect, text

import api.models  # noqa: F401  (registers all models on Base)
from api import database

logger = logging.getLogger("eval_app.migrations")

# (table, column, SQL type and default). Types are valid on SQLite and Postgres.
COLUMN_MIGRATIONS = [
    ("exams", "blueprint", "JSON"),
    ("exams", "requirements_text", "TEXT"),
    ("exams", "multimodal_metadata", "JSON"),
    ("exams", "pattern_profile_id", "INTEGER"),
    ("exams", "duration_minutes", "INTEGER DEFAULT 45"),
    ("exams", "max_attempts", "INTEGER DEFAULT 1"),
    ("questions", "validation_status", "VARCHAR(50) DEFAULT 'VALID'"),
    ("questions", "validation_score", "FLOAT DEFAULT 1.0"),
    ("questions", "validation_details", "JSON"),
    ("questions", "regeneration_attempts", "INTEGER DEFAULT 0"),
    ("questions", "detected_duplicates", "JSON"),
]


def apply_column_migrations(engine) -> list:
    """Add missing columns. Returns the list of 'table.column' names that were added."""
    added = []
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    with engine.begin() as conn:
        for table, column, ddl in COLUMN_MIGRATIONS:
            if table not in existing_tables:
                continue
            cols = {c["name"] for c in inspector.get_columns(table)}
            if column in cols:
                continue
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
            added.append(f"{table}.{column}")
    if added:
        logger.info("Applied column migrations: %s", ", ".join(added))
    return added


def init_database(retries: int = 5, delay_seconds: float = 2.0) -> None:
    """Create tables and apply column migrations, retrying while the DB comes up."""
    engine = database.engine
    for attempt in range(1, retries + 1):
        try:
            database.Base.metadata.create_all(bind=engine)
            apply_column_migrations(engine)
            return
        except Exception as exc:
            if attempt == retries:
                logger.error("Database initialisation failed after %s attempts: %s", retries, exc)
                raise
            logger.warning("Database init attempt %s failed: %s. Retrying in %ss...", attempt, exc, delay_seconds)
            time.sleep(delay_seconds)
