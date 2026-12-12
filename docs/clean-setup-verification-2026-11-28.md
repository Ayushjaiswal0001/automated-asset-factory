# Clean setup verification — 28 November 2026

## Procedure

- Created an isolated project environment at ignored `.data/clean-room-2026-11-28/.venv` and a separate initially empty UV package cache at `.data/clean-room-2026-11-28/uv-cache`.
- Installed the project and all `dev`, `processing`, and `integrations` extras using `uv sync --locked`. This resolved the committed lockfile and installed 30 packages with Python 3.12.7.
- Explicitly unset the Turso URL and token for runtime commands. Set publishing, production, and submission switches to false and pointed the database at a new local SQLite file in the ignored clean-room directory.
- Ran `clipforge setup`, `doctor`, `health`, and `config check`. All five migrations applied; local SQLite was reachable; FFmpeg and ffprobe were found; configuration was valid; publishing was false and automation defaults remained disabled.
- Ran the complete regression suite inside the isolated environment: 85 tests passed. Ruff lint, Ruff format, and `uv lock --check` also passed there.

## Scope and limits

This verifies installation from a separate package cache and a new Python environment on the current Windows host. It does not prove a clean Windows account or a different operating system, and it uses the host's installed FFmpeg/ffprobe. No remote database, GitHub workflow, Instagram authorization, campaign action, or publishing was attempted. Cloud acceptance remains blocked by the external setup listed in [BLOCKERS.md](../BLOCKERS.md).
