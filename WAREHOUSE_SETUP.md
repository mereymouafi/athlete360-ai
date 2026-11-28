# Athlete360 — Phase 4: PostgreSQL warehouse

## Install on Windows (PowerShell, from existing project root)

1. Start Docker Desktop (Docker Compose v2 required). Verify `docker compose version`.
2. Extract this update into the project root. It replaces `main.py`, not cleaning modules or raw data.
3. In your activated virtual environment: `python -m pip install -r requirements-warehouse.txt`.
4. Run `python -m pytest -v`.
5. Set a private local password for the current terminal: `$env:ATHLETE360_DB_PASSWORD = Read-Host "Enter local PostgreSQL password"`. The input is visible as typed; do not share it. Keep the same password for the existing database volume. The terminal environment is not persisted by this command. Do not commit credentials.
6. `docker compose -f compose.warehouse.yaml up -d --wait` (if your Compose does not support --wait, use `up -d` then check `ps` until healthy).
7. `python main.py --warehouse`.
8. `Get-Content reports/warehouse/warehouse_summary.json`.
9. `docker compose -f compose.warehouse.yaml exec postgres psql -U athlete360 -d athlete360`.
   At the psql prompt, run `\dn`, `\dt sports.*`, `\dv sports.*`, `SELECT COUNT(*) FROM sports.athlete_daily;`, then `\q` to exit.
10. Optional SQL examples: `Get-Content warehouse_queries.sql | docker compose -f compose.warehouse.yaml exec -T postgres psql -v ON_ERROR_STOP=1 -U athlete360 -d athlete360`.

## Design

Database `athlete360`, host `127.0.0.1:55432`, container port `5432`, user `athlete360`. Dedicated compose file so existing Compose files are not overwritten. Persistent named volume. This setup is local development only. Do not expose to the network. `docker compose -f compose.warehouse.yaml stop` preserves data. Do not use `down -v` unless you intentionally want to delete the database. On later terminals re-enter the same password; changing the environment variable does not change an existing PostgreSQL role password.

The loader reads eight Parquet files, checks each source's own successful cleaning report (not the last source-specific summary), checks row counts and keys, preserves nulls, writes physical tables and adds primary keys. All selected sources publish in a single PostgreSQL transaction. Failed transactions roll back. A transaction advisory lock prevents overlapping runs from this loader. Re-running refreshes the application-managed tables and views (drops/recreates them, without CASCADE); do not store manual edits or create external dependent objects on these managed objects. `--warehouse --source soccermon` refreshes only sports.

Three separate schemas: `sports`, `health`, `public_health`. No person-level cross-source joins. The gold layer is logical SQL views over physical tables, not a fully materialized star schema. Event rows retain duplicate flags and raw timestamp strings; their generated source_row_id is snapshot-local, not a permanent event ID. Session payloads remain serialized text. CDC adults view uses age >=20 as an exploratory scope, not a complete eligibility filter. CDC summary is unweighted, not national estimates. WHO preserves sex/age dimension codes and uncertainty bounds. No imputation or ML training here.

Expected snapshot: sports 36,550 athlete-day slots, 248 game records, 15 illness records, 162 injury records, 50 athlete session payloads; health 9,254 participants; public health 1,242 inactivity and 810 obesity records. A slot is not proof of athlete participation. The source reports and output counts are checked, but no checksum manifest exists to prove exact file identity. The database uses inferred SQL types plus explicit date conversion, keys and WHO constraints.

## Git hygiene

Exclude `data/processed/`, `*.bak`, `.env`, and `reports/` in `.gitignore`. Check `git status` and `git diff --cached --stat` before committing. Never commit data files or secrets.

## Test scope

Tests exercise transformation, input guards and report handling on fixtures. Actual PostgreSQL loading and SQL view execution must be verified on the user's machine using Docker; no local PostgreSQL server is available in the build environment. No raw or processed data are included in this ZIP.
