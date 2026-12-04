"""Database configuration and request-scoped SQLAlchemy sessions."""
from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool
from dotenv import load_dotenv


# Load the backend-local .env regardless of the process working directory.
# Existing shell/container environment variables keep precedence.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _normalize_database_url(database_url: str) -> str:
    """Use psycopg2 for PostgreSQL URLs while preserving URL-encoded credentials."""
    try:
        parsed: URL = make_url(database_url)
    except Exception as exc:
        raise RuntimeError(
            "Database URL is invalid. URL-encode special characters in the username or password."
        ) from exc

    if parsed.drivername in {"postgres", "postgresql"}:
        parsed = parsed.set(drivername="postgresql+psycopg2")
    return parsed.render_as_string(hide_password=False)


def get_database_url() -> str:
    """Read the environment-specific URL without embedding credentials in code."""
    app_env = os.getenv("APP_ENV", "production").lower()
    if app_env == "test":
        url = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
        variable = "TEST_DATABASE_URL or DATABASE_URL"
    else:
        url = os.getenv("DATABASE_URL")
        variable = "DATABASE_URL"
    if not url:
        raise RuntimeError(f"{variable} must be configured")
    normalized_url = _normalize_database_url(url)
    if app_env not in {"development", "test"} and make_url(normalized_url).get_backend_name() != "postgresql":
        raise RuntimeError("Production must use PostgreSQL; configure DATABASE_URL for Supabase/PostgreSQL.")
    return normalized_url


def _engine_options(database_url: str) -> dict:
    """Use production-safe pooling for PostgreSQL and test-only SQLite support."""
    url: URL = make_url(database_url)
    if url.drivername.startswith("sqlite"):
        options = {"connect_args": {"check_same_thread": False}}
        if database_url.endswith(":memory:"):
            options["poolclass"] = StaticPool
        return options
    return {
        "pool_pre_ping": True,
        "pool_size": int(os.getenv("DB_POOL_SIZE", "5")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "10")),
        "pool_timeout": int(os.getenv("DB_POOL_TIMEOUT", "30")),
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE", "1800")),
        "connect_args": {"connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10"))},
    }


DATABASE_URL = get_database_url()
engine = create_engine(DATABASE_URL, future=True, **_engine_options(DATABASE_URL))
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
