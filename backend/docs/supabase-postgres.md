# Supabase PostgreSQL setup and migration

## Current database architecture

- FastAPI uses the centralized SQLAlchemy `Base`, `engine`, `SessionLocal`, and `get_db` in `app/database.py`.
- The ORM models are imported by `app/models/__init__.py`; Alembic imports that package for complete migration metadata.
- Alembic is configured in `alembic.ini` and `alembic/env.py`. Tables are created by migrations; the API does not call `Base.metadata.create_all()` at startup. Tests use `create_all()` only for isolated test databases.
- The app authenticates through its own `users` table and FastAPI JWT dependency. Supabase Auth is not currently used.

## Configure the backend

Copy `.env.example` to `.env` if needed. Keep `.env` untracked. Set `DATABASE_URL` to either local PostgreSQL or Supabase. Supabase direct-connection example:

```env
DATABASE_URL=postgresql+psycopg2://postgres:URL_ENCODED_PASSWORD@db.PROJECT_REF.supabase.co:5432/postgres?sslmode=require
```

URL-encode reserved characters in passwords (`@` becomes `%40`, for example). Do not print the URL in logs or commit `.env`. SQLAlchemy converts a generic `postgresql://` URL to the installed `psycopg2` driver. PostgreSQL connections use `pool_pre_ping`; pool size, overflow, timeout, recycle, and connect timeout are configurable in `.env.example`.

Run the read-only connection/model check from `backend/`:

```powershell
.\venv\Scripts\python.exe scripts\check_database_connection.py
```

It executes `SELECT version()` and compares database tables with loaded SQLAlchemy models. Run it only after `DATABASE_URL` points to the intended database.

## Safe local-data transfer

Use PostgreSQL client tools (`pg_dump`, `pg_restore`) matching the source server version. Stop app writes during the transfer and keep a protected backup archive. The export is read-only on the source and includes only Alma's `public` schema; it deliberately excludes Supabase-managed schemas such as `auth` and `storage`. Import refuses to run unless explicitly confirmed and the target `public` schema has no relations, so it will not overwrite an existing Supabase schema.

1. Set `LOCAL_DATABASE_URL` in `backend/.env` to the local source database. This keeps the running app's `DATABASE_URL` separate from the transfer source.
2. Export to a protected path (the archive contains user records, password hashes, health data, and journal text):

   ```powershell
   .\venv\Scripts\python.exe scripts\migrate_local_postgres_to_supabase.py export --source-env LOCAL_DATABASE_URL --output .\data\alma-backup.dump
   ```

3. Set `SUPABASE_DATABASE_URL` in the process environment or an untracked secret file. Do not replace the app's `DATABASE_URL` until the transfer is verified.
4. Confirm the Supabase target is the intended project and its `public` schema is empty. Then import:

   ```powershell
   .\venv\Scripts\python.exe scripts\migrate_local_postgres_to_supabase.py import --target-env SUPABASE_DATABASE_URL --input .\data\alma-backup.dump --confirm-empty-public
   ```

5. Check table counts and application login/data access. The archive preserves PostgreSQL primary keys, sequences, foreign keys, timestamps, and rows. It includes Alma's `users` authentication records; it does not create Supabase Auth users.
6. Only after validation, set app `DATABASE_URL` to the Supabase URL and restart the backend. Keep the backup until the application has been verified.

If Supabase `public` already contains objects, the script stops without importing. Do not drop or overwrite those objects. Review the target and plan a separate schema/data merge before proceeding. The source database is never modified by this tool.

## Migrations

The migration chain currently ends at `20261203_01`. To inspect the selected database, run:

```powershell
.\venv\Scripts\python.exe -m alembic current
.\venv\Scripts\python.exe -m alembic history
```

For a brand-new empty Supabase database, review the migration SQL before applying:

```powershell
.\venv\Scripts\python.exe -m alembic upgrade head
```

Do not run `downgrade` against a database with application data; the initial migration's downgrade drops the Alma tables. When restoring a full local archive, it includes the Alembic version table, so inspect `alembic current` and do not run the initial migration a second time.

## Docker and security

Both Compose files pass backend variables from the untracked `backend/.env`; the backend image excludes `.env`, local databases, and virtual environments. There is no PostgreSQL service in Compose, so production uses the external database URL.

The React app calls FastAPI and has no Supabase client or database URL. Keep all database credentials on the backend. If direct browser-to-Supabase access is introduced later, first integrate Supabase Auth and define Row Level Security policies that map each row to the authenticated user. Never place a service-role key in React.
