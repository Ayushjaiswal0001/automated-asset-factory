# Read-only incident report: migrations 007–009 on `.data/clipforge.db`

**Incident:** migrations 007–009 were unintentionally applied to the existing default local ClipForge database during CLI smoke testing.  
**Review scope:** database effects, current-checkout schema compatibility, database selection/root cause, and risk-ordered next steps.  
**Review method:** SQLite opened with URI `mode=ro`; migration SQL and application source inspected as files. No application command, migration, database write, migration-history edit, or worktree cleanup was run for this report.

## Executive summary

The database is recorded at migrations 001–009. The read-only SQLite checks returned `integrity_check = ok` and no foreign-key violations. The original source, transcript, two clip candidates, and 75 campaign rows are present. Migration 007 backfilled one legacy rights-history row from the existing synthetic source. Migration 008 created its history schema but backfilled no rows because the reward ledger was empty. Migration 009 added the local commercial-pipeline/CRM schema and seeded six illustrative service-package rows; its pipeline, prospect, partnership, payment-receipt, and expense records are empty.

No corruption or orphaned foreign keys was observed. This is not proof of byte-for-byte preservation against a pre-incident database image: no such image/hash comparison was performed. The database is now at a schema state newer than repository `HEAD`, and migration files 007–009 are **untracked** in the current worktree. Preserve both the database and those files. Do not roll back, delete migration-ledger entries, clean untracked files, or run further migrations without owner review.

## Evidence snapshot

- Workspace: `D:\clipping`; branch `main`; `HEAD` `247cb396d8a50940a11df8e5ffd0901fc3cd5134`.
- Database: `D:\clipping\.data\clipforge.db`; 802,816 bytes at inspection; SHA-256 `770051c4158cc05e49ab2c44a239ca7bbfea2560309fa85983a8a7d8ee9ba51f`.
- SQLite metadata observed read-only: page size 4096, 196 pages, journal mode `delete`, `user_version = 0`.
- Migration ledger contains `001_initial.sql` through `009_commercial_pipeline.sql`; 007–009 have `applied_at = 2026-12-03 17:21:18`.
- `PRAGMA integrity_check`: `ok`. `PRAGMA foreign_key_check`: no rows.
- Main existing-data counts: `ingested_sources` 1; `transcripts` 1; `clip_candidates` 2; `campaigns` 75; `reward_ledger` 0.
- Migration-added table counts: `source_rights_history` 1; `reward_ledger_history` 0; `campaign_pipeline` 0; `campaign_pipeline_history` 0; `campaign_pipeline_eligibility` 0; `campaign_application_drafts` 0; `creator_prospects` 0; `creator_partnerships` 0; `creator_partnership_history` 0; `creator_partnership_activity` 0; `partnership_payment_receipts` 0; `business_expenses` 0; `service_packages` 6.
- The migration SQL files exist in the worktree but do not exist in `HEAD`; Git status reports all three as untracked. The other existing worktree changes were left untouched.

The database hash is an observation of this review snapshot, not a pre-incident comparison or a backup. As a later code-only isolation check, the current SHA-256 values still match this recorded snapshot: `.data/clipforge.db` is `770051c4158cc05e49ab2c44a239ca7bbfea2560309fa85983a8a7d8ee9ba51f`, and the isolated campaign board is `5b7e37226db364f3a8b2a5dc0bb169b829f31ba66b36668b7df3a3d351fc7399`. The comparison read file hashes only and did not open either SQLite database; unchanged hashes establish no byte changes since the recorded snapshot, not byte-for-byte pre-incident preservation.

## Exact migration effects and observed state

### `007_source_rights_history.sql`

**Schema:** creates `source_rights_history` with a primary-key ID, foreign key to `ingested_sources` (`ON DELETE RESTRICT`), 64-character source SHA-256, constrained authorization status (`PENDING`, `AUTHORIZED`, `BLOCKED`), actor, evidence (1–1000 trimmed characters), and recorded timestamp. Adds index `idx_source_rights_history_source` on `(source_id, recorded_at, id)`. Adds triggers rejecting update and delete of history rows.

**Data operation:** inserts one `legacy-<source id>` row per existing ingested source. It copies the source ID, hash, authorization status, and creation time; assigns actor `clipforge.migration.007`; and copies the existing authorization evidence (truncated at 1000 characters), or a fallback note if none exists.

**Observed row:** one row exists for source `824cda7c-aa23-4273-b409-782012b0bb61`. Its copied SHA-256 is `bfdf93bc85317500504ef2de15ff8e0038ab13f1ffce33d7cdfe7470a08d8b1d`; status is `AUTHORIZED`; actor is `clipforge.migration.007`; evidence is “Synthetic Windows TTS and generated color video created locally for model verification.”; recorded time is the source creation time, `2026-11-27 15:09:59`.

This is a migration backfill of a pre-existing status/evidence note, **not** a new human authorization, independently verified rights determination, or event timestamped at migration execution. The source table itself remains present with the matching status/evidence. No existing source row was inserted or removed by this migration.

### `008_reward_ledger_history.sql`

**Schema:** creates `reward_ledger_history` with a primary key; foreign key to `reward_ledger` (`ON DELETE RESTRICT`); sequence, previous/current status, amount, currency, external reference, actor, evidence, and timestamp; status/amount/sequence constraints; and unique `(ledger_entry_id, sequence)`. Adds index `idx_reward_ledger_history_entry` and update/delete-blocking append-only triggers.

**Data operation:** inserts a sequence-1 legacy history row for each existing reward-ledger entry. It copies the entry’s state and payment fields, uses actor `clipforge.migration.008`, and copies `evidence_source` or uses the migration’s fallback when blank. Timestamp preference is `reconciled_at`, then `created_at`, then current time.

**Observed effect:** `reward_ledger` and `reward_ledger_history` are both empty. Thus this migration added schema and triggers but backfilled zero rows; no reward/payment record was created.

### `009_commercial_pipeline.sql`

**Schema:** creates 11 tables, 11 indexes, and 15 triggers:

- Campaign tracking: `campaign_pipeline` (unique campaign reference, constrained lifecycle state, draft JSON, follow-up and owner-decision fields), `campaign_pipeline_history`, and `campaign_pipeline_eligibility`. History and eligibility have sequence uniqueness; eligibility and both history tables have append-only update/delete protection. Supporting indexes cover status and per-pipeline history/eligibility.
- Draft applications: `campaign_application_drafts` with revision uniqueness, actor/evidence, and append-only update/delete protection; indexed by pipeline and revision.
- Creator CRM: `creator_prospects` with public-source/provenance fields; `creator_partnerships` with agreement, deliverable, rights, license, deadline, delivery, acceptance, and payment-reference fields; `creator_partnership_history`; and `creator_partnership_activity`. History and activity are protected from update/delete. Supporting indexes cover prospect platform/niche, partnership status/creator, and per-partnership history/activity.
- Receipts: `partnership_payment_receipts` with positive amount, currency, external reference, evidence, actor and timestamps; unique partnership/reference; update/delete-blocking triggers and an index by partnership/date.
- Service templates: `service_packages`, with a delete-blocking trigger (deactivation is intended instead).
- Expenses: `business_expenses`, with positive amount, currency, evidence, actor and timestamps; indexed by currency/date and protected from update/delete.

**Data operation:** `INSERT OR IGNORE` seeds six illustrative service packages. The database contains exactly those six IDs: `clips-from-longform`, `podcast-to-reels`, `educational-clips`, `captioned-vertical`, `brand-campaign-deliverables`, and `monthly-creator-clips`. They are templates, not contracts, services sold, or evidence of revenue. The package text itself says rights and payment must be agreed in writing; brand-campaign terms say no application or commitment is made by the template.

**Observed effect:** the six templates are the only non-empty data among migration 009’s new tables. Pipeline, campaign history/eligibility, application drafts, creator prospects/partnerships/history/activity, receipts, and expenses all have zero rows. The migration comment describes this as local-first and says it sends no application or outreach. It adds no remote/cloud integration.

## Data integrity and preservation assessment

- SQLite reported a structurally valid database (`integrity_check = ok`), and foreign-key checking returned no violations.
- Read-only inspection found the one pre-existing ingested source, its transcript, and two clip candidates. Their rows remain queryable; this review did not compare the database against a pre-migration byte-level backup.
- No reward ledger rows existed to backfill. No payment/receipt or expense rows were created by the observed migration set.
- Migration 007’s single row is internally consistent with the source record’s ID, hash, authorization status, evidence and creation time. Its migration actor correctly identifies the row as a backfill rather than a human decision.
- The reported ledger times for 007–009 match; they do not establish the exact order in which individual SQL statements ran. The current schema and ledger are coherent in the checks performed.
- The migration files are untracked, and migration history says they have been applied. A clean/reset operation could discard the definitions while leaving the database advanced. Avoid cleanup/reset and do not treat this working state as reproducible from `HEAD` alone.

## Database-selection root cause

The immediate mechanism is the default path plus the CLI’s automatic migration behavior:

1. `src/clipforge/config.py` defaults `CLIPFORGE_DATABASE_PATH` to `.data/clipforge.db`, resolved relative to the project root/current working directory when settings are built.
2. Normal CLI flow constructs `Database(settings)` from that setting. Commands not handled by an earlier isolated campaign-intelligence dispatch enter the generic CLI path; the common path calls `database.migrate()` before command dispatch. That migration runner applies any local migration SQL absent from the database ledger.
3. The contemporaneous safety notes (`STATUS.md`, `docs/TASK_LEDGER.md`, and `docs/AUTONOMOUS_EXECUTION_LOG.md`) record that a CLI smoke test used the default database before the new shortlist command was routed through the isolated campaign-intelligence handler. The default database was then at 001–006, so the smoke test applied 007–009 and 007 backfilled the existing source.
4. The current CLI routes database-backed campaign-intelligence commands to `intelligence_database(args.db_path)` before generic settings/database setup. Every such parser requires `--db-path`; the helper rejects the default application DB, prior pilot DBs, CRM DB, canonical/relative aliases, symlink aliases and existing hard-link aliases before a SQLite connection, and refuses to migrate unrelated nonempty SQLite files. The generic CLI now blocks local use of `.data/clipforge.db` unless `--allow-default-database` is explicitly supplied; this covers other command branches that otherwise migrate before dispatch. `scripts/bootstrap.py` has the same fail-closed default guard and requires either an isolated `CLIPFORGE_DATABASE_PATH` or explicit `--allow-default-database`. The standalone transcript/preflight scripts require complete remote Turso configuration before constructing a database; `verify_environment.py` only reads and reports configuration. These code guards do not change or inspect the protected database during normal rejection.

**Root cause:** the smoke test did not explicitly select/verify the isolated database, and at that time its command path fell through to the generic default-database flow, whose automatic setup applies pending migrations. The default database path is implicit and the generic CLI migration-before-dispatch behavior makes an incorrectly routed smoke command state-changing.

**Limit:** the exact command-line arguments and invocation transcript for the incident are not preserved in the records reviewed here. The cause above is the documented mechanism, corroborated by current configuration and dispatch source; this report does not claim an exact argv reconstruction.

## Compatibility with the current application

- The working-tree SQL defines the tables, indexes and triggers observed in SQLite. The migration ledger includes all three migration filenames, so a normal local migration check would consider them applied rather than replaying them.
- Current working-tree modules reference the new schema: `sources.py` writes/reads `source_rights_history`; `ledger.py` writes/reads `reward_ledger_history`; and `commercial.py` uses the campaign, CRM, receipt, expense and package tables. The CLI has read-only business-command checks for migration 009 and rejects remote Turso for that local business workspace. The generic runner’s current remote guard refuses pending remote migrations rather than applying these local additions remotely.
- The inspected database therefore has the expected schema prerequisites for those current local code paths. The checks here were schema/source inspection and read-only SQL only; no ClipForge runtime command or application smoke test was run against the database, to avoid executing code paths that may migrate or write. Runtime behavior is consequently **not independently verified by this report**.
- The database is advanced relative to `HEAD`: the 007–009 migration definitions and several corresponding modules are untracked, while the tracked CLI and other source files have local modifications. Current-checkout compatibility must not be confused with compatibility of the committed `HEAD` by itself, or with remote/cloud readiness.

## Safe next steps, ordered by risk

1. **Freeze the current state.** Do not run `setup`, `db migrate`, ordinary write-capable ClipForge commands, rollback scripts, or any operation that deletes/rewrites migration rows or migration-added data. Do not stage, reset, clean, or discard the untracked migration files. Keep the database and current worktree intact pending owner review.
2. **Preserve an owner-controlled forensic copy before any later remediation.** If the owner authorizes it, take a SQLite-consistent backup and record its hash and timestamp without altering the original. Do not use a blind file copy if a database could be open or journaling mode differs; use a SQLite-aware backup method under a controlled, quiescent procedure. This report did not create a backup.
3. **Review the scope and intent with the owner.** Confirm whether the six illustrative templates and local commercial schema are acceptable in the default database, and review the migration definitions together with the untracked current application modules. Treat the 007 row as imported legacy provenance only, not as fresh rights approval.
4. **Prefer preservation over ad hoc rollback.** If retaining the schema is acceptable, leave migrations and data intact and document this database’s applied state. If restoration to a pre-incident state is desired, first locate and validate a genuine pre-incident backup, identify any writes made after the incident, preserve the current image, and obtain an explicit owner decision. Do not manually delete the migration ledger entries, drop tables, or attempt a down-migration: 007–009 have no reviewed downgrade procedure, and 007/008 history is designed to be append-only.
5. **Verify only on a copy before any authorized change.** Use a disposable copy/fixture and explicit database path to test read-only compatibility and the intended repair/preservation plan. Avoid testing against the original: the generic CLI’s migration-before-dispatch behavior means a seemingly routine command may migrate or write. Any later application checks should be individually reviewed for read-only behavior first.
6. **Prevent recurrence.** Campaign-intelligence CLI commands now require `--db-path` and reject application database aliases before SQLite opens; tests and smoke checks should use disposable databases and assert the resolved path. Generic local CLI access and `scripts/bootstrap.py` now require an isolated database selection or an explicit `--allow-default-database` confirmation before the default application database can be opened/migrated. Keep remote preflight/readback scripts remote-only. These guards prevent an accidental default selection but do not constitute owner authorization to modify `.data/clipforge.db`; preserve the incident state pending owner review.

## Subsequent isolation hardening (local code/tests only)

After the incident review, the local CLI and regression coverage were hardened without opening either protected database. Every database-backed campaign-intelligence subcommand now requires `--db-path`; validation resolves normalized paths and rejects the default application DB, protected pilot/CRM paths, and equivalent aliases before SQLite connects. The generic CLI refuses implicit default-local-database access unless `--allow-default-database` is deliberately supplied. `scripts/bootstrap.py` applies the same default guard. Documentation now directs campaign-intelligence examples to the isolated board and explains when ordinary local setup needs an explicit opt-in. Regression tests and smoke validation use only temporary disposable SQLite files. The incident database and isolated campaign board were not opened during these changes.

The default database `.data/clipforge.db` was not opened, changed, migrated, or repaired. The isolated campaign board was also not opened or modified. No rollback, cleanup, staging, commit, reset, push, campaign action, account action, or financial action occurred. The report and code changes remain uncommitted; prior worktree state was preserved.
