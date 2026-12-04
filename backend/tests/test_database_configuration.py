import os

import pytest

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")

from app.database import get_database_url


def test_production_rejects_sqlite_database(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./data/wellness.db")

    with pytest.raises(RuntimeError, match="Production must use PostgreSQL"):
        get_database_url()


def test_production_normalizes_postgres_database_url(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql://alma:secret@db.example.test:5432/alma")

    assert get_database_url() == "postgresql+psycopg2://alma:secret@db.example.test:5432/alma"
