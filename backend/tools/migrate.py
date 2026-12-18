"""Run with python -m backend.tools.migrate."""
from backend import db, config

if __name__ == "__main__":
    db.initialize()
    print("PostgreSQL + pgvector" if config.DATABASE_URL else "SQLite", "· sxema tayyor")
