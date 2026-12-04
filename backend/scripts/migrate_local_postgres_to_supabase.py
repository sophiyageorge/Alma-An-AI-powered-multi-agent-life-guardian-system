"""Guarded PostgreSQL archive export/import; source data is never modified."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from sqlalchemy.engine import URL, make_url


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env")


def _url_from_env(variable: str) -> URL:
    value = os.getenv(variable)
    if not value:
        raise RuntimeError(f"Set {variable} in the environment before running this command.")
    url = make_url(value)
    if not url.drivername.startswith("postgresql"):
        raise RuntimeError(f"{variable} must point to PostgreSQL.")
    return url


def _pg_environment(url: URL) -> dict[str, str]:
    env = os.environ.copy()
    env.update({
        "PGHOST": url.host or "",
        "PGPORT": str(url.port or 5432),
        "PGUSER": url.username or "",
        "PGDATABASE": url.database or "",
    })
    if url.password is not None:
        env["PGPASSWORD"] = url.password
    sslmode = url.query.get("sslmode")
    if sslmode:
        env["PGSSLMODE"] = str(sslmode)
    return env


def _run(command: list[str], env: dict[str, str]) -> None:
    try:
        subprocess.run(command, env=env, check=True)
    except FileNotFoundError as exc:
        raise RuntimeError("PostgreSQL client tools pg_dump and pg_restore must be installed and on PATH.") from exc
    except subprocess.CalledProcessError as exc:
        # Avoid echoing command arguments or environment values that may contain credentials.
        raise RuntimeError(f"PostgreSQL client command failed with exit code {exc.returncode}.") from None


def export_archive(output_path: Path, source_variable: str) -> None:
    if output_path.exists():
        raise RuntimeError(f"Refusing to overwrite existing archive: {output_path}")
    source = _url_from_env(source_variable)
    if source.host and ".supabase.co" in source.host.lower():
        raise RuntimeError("The export source points to Supabase. Set LOCAL_DATABASE_URL to the local source database.")
    target_value = os.getenv("SUPABASE_DATABASE_URL")
    if target_value:
        target = make_url(target_value)
        if (source.host, source.port or 5432, source.database) == (target.host, target.port or 5432, target.database):
            raise RuntimeError("Source and Supabase target resolve to the same database; refusing to export it as local data.")

    source_connection = psycopg2.connect(
        host=source.host,
        port=source.port or 5432,
        dbname=source.database,
        user=source.username,
        password=source.password,
        sslmode=source.query.get("sslmode", "prefer"),
        connect_timeout=10,
    )
    try:
        with source_connection.cursor() as cursor:
            cursor.execute("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name='users')")
            if not cursor.fetchone()[0]:
                raise RuntimeError("No Alma public.users table found in source; refusing to create an empty or unrelated archive.")
    finally:
        source_connection.close()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "pg_dump", "--format=custom", "--schema=public", "--no-owner", "--no-acl", "--no-password",
        "--file", str(output_path),
    ]
    _run(command, _pg_environment(source))
    print(f"Export complete: {output_path} (local source was read only)")


def _assert_public_schema_empty(target: URL) -> None:
    connection = psycopg2.connect(
        host=target.host,
        port=target.port or 5432,
        dbname=target.database,
        user=target.username,
        password=target.password,
        sslmode=target.query.get("sslmode", "prefer"),
        connect_timeout=10,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT c.relname FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'S', 'v', 'm', 'f') "
                "ORDER BY c.relname"
            )
            existing = [row[0] for row in cursor.fetchall()]
    finally:
        connection.close()
    if existing:
        raise RuntimeError(
            "Refusing import: Supabase public schema already contains objects ("
            + ", ".join(existing)
            + "). Back up and review the target, or use a clean target database/schema."
        )


def import_archive(archive: Path, target_variable: str, confirmed_empty: bool) -> None:
    if not archive.is_file():
        raise RuntimeError(f"Archive does not exist: {archive}")
    if not confirmed_empty:
        raise RuntimeError("Import requires --confirm-empty-public after reviewing the Supabase target.")
    target = _url_from_env(target_variable)
    _assert_public_schema_empty(target)
    command = ["pg_restore", "--no-owner", "--no-acl", "--no-password", "--exit-on-error", "--single-transaction"]
    command.append(str(archive))
    _run(command, _pg_environment(target))
    print("Import complete. Local source data was not changed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    export_parser = commands.add_parser("export", help="Create a custom-format archive from local PostgreSQL")
    export_parser.add_argument("--source-env", default="LOCAL_DATABASE_URL", help="Environment variable containing the local source URL")
    export_parser.add_argument("--output", type=Path, required=True)
    import_parser = commands.add_parser("import", help="Restore an archive into an empty Supabase public schema")
    import_parser.add_argument("--target-env", default="SUPABASE_DATABASE_URL")
    import_parser.add_argument("--input", type=Path, required=True)
    import_parser.add_argument("--confirm-empty-public", action="store_true")
    args = parser.parse_args()
    try:
        if args.action == "export":
            export_archive(args.output, args.source_env)
        else:
            import_archive(args.input, args.target_env, args.confirm_empty_public)
        return 0
    except Exception as exc:
        print(f"Migration stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
