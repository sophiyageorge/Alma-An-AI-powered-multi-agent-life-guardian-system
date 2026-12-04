"""Read-only PostgreSQL connectivity and ORM table check for Alma."""
from __future__ import annotations

import sys
import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url-env",
        default="DATABASE_URL",
        help="Environment variable in backend/.env to check (default: DATABASE_URL)",
    )
    args = parser.parse_args()
    try:
        selected_url = os.getenv(args.url_env)
        if not selected_url:
            raise RuntimeError(f"{args.url_env} is not configured")
        os.environ["DATABASE_URL"] = selected_url
        os.environ["APP_ENV"] = "development"
        from app.database import Base, engine
        import app.models  # noqa: F401 - register every mapped model

        with engine.connect() as connection:
            version = connection.execute(text("SELECT version()")).scalar_one()
            database_tables = set(inspect(connection).get_table_names())

        model_tables = set(Base.metadata.tables)
        missing = sorted(model_tables - database_tables)
        print(f"Connection: OK ({engine.url.drivername}; password hidden)")
        print(f"Server: {version.split(',')[0]}")
        print(f"SQLAlchemy models loaded: {len(model_tables)} tables")
        print(f"Database tables found: {len(database_tables - {'alembic_version'})}")
        if missing:
            print("Tables missing from the selected database: " + ", ".join(missing))
            return 2
        print("Model table verification: OK")
        return 0
    except Exception as exc:
        # Do not print the configured URL or exception URL rendering.
        detail = str(getattr(exc, "orig", ""))
        print(f"Database check failed ({type(exc).__name__}). {detail or 'Check DATABASE_URL, SSL, credentials, and network access.'}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
