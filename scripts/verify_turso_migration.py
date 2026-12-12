"""Read-only compatibility preflight for source-rights migration 007."""

from __future__ import annotations

import sys
from pathlib import Path

from clipforge.config import ConfigurationError, Settings
from clipforge.db import Database, DatabaseError, _split_sql_statements

EXPECTED_SOURCE_ID = "775a9084-7743-43de-bace-55db9e45feb0"
EXPECTED_SOURCE_SHA256 = "1dc6f2ca9762dfcc7d1b1843129a3e4f351d1fe935dea2241c7b359c11ebc1d8"
REQUIRED_PREDECESSORS = (
    "001_initial.sql",
    "002_campaign_discovery.sql",
    "003_campaign_evaluation.sql",
    "004_campaign_evidence_and_deadlines.sql",
    "005_media_processing_and_operations.sql",
    "006_persistent_media_storage.sql",
)
RIGHTS_MIGRATION = "007_source_rights_history.sql"
REWARD_LEDGER_MIGRATION = "008_reward_ledger_history.sql"
REQUIRED_SINTEL_EVIDENCE = (
    "CC BY 3.0",
    "© copyright Blender Foundation | durian.blender.org",
    "exclude Blender/Durian logos",
)
ROOT = Path(__file__).resolve().parents[1]


class MigrationPreflightError(RuntimeError):
    """Raised when the live database does not match migration 007 assumptions."""


def verify_remote_database(connection, migration_sql: str) -> dict[str, object]:
    """Inspect the remote schema and rows without applying or modifying anything."""
    statements = _split_sql_statements(migration_sql)
    ledger_migration_sql = (ROOT / "migrations" / REWARD_LEDGER_MIGRATION).read_text(
        encoding="utf-8"
    )
    ledger_statements = _split_sql_statements(ledger_migration_sql)
    if len(statements) != 5:
        raise MigrationPreflightError("Migration 007 statement structure changed; review required")
    if len(ledger_statements) != 5:
        raise MigrationPreflightError("Migration 008 statement structure changed; review required")
    migration_table = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'schema_migrations'"
    ).fetchone()
    if migration_table is None:
        raise MigrationPreflightError(
            "Remote schema has no migration ledger; manual review required"
        )
    versions = [
        row[0]
        for row in connection.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).fetchall()
    ]
    missing_predecessors = [
        migration for migration in REQUIRED_PREDECESSORS if migration not in versions
    ]
    if missing_predecessors:
        raise MigrationPreflightError(
            "Remote schema is missing predecessor migrations: " + ", ".join(missing_predecessors)
        )

    applied = RIGHTS_MIGRATION in versions
    ledger_history_applied = REWARD_LEDGER_MIGRATION in versions
    if ledger_history_applied and not applied:
        raise MigrationPreflightError("Migration 008 is recorded without predecessor migration 007")
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    source_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(ingested_sources)").fetchall()
    }
    required_columns = {
        "id",
        "sha256",
        "authorization_status",
        "authorization_evidence",
        "created_at",
    }
    if "ingested_sources" not in tables or not required_columns.issubset(source_columns):
        raise MigrationPreflightError(
            "Remote ingested_sources schema is incompatible with migration 007"
        )

    invalid_sources = connection.execute(
        "SELECT COUNT(*) FROM ingested_sources WHERE sha256 IS NULL "
        "OR length(sha256) != 64 OR sha256 GLOB '*[^a-f0-9]*' "
        "OR authorization_status IS NULL "
        "OR authorization_status NOT IN ('PENDING', 'AUTHORIZED', 'BLOCKED') "
        "OR authorization_status IN ('AUTHORIZED', 'BLOCKED') AND "
        "(authorization_evidence IS NULL OR length(trim(authorization_evidence)) = 0)"
    ).fetchone()[0]
    if invalid_sources:
        raise MigrationPreflightError(
            f"Remote source rows violate migration constraints ({invalid_sources} row(s))"
        )
    ledger_result = _verify_reward_ledger_history(
        connection, tables, applied=ledger_history_applied
    )
    source_count = connection.execute("SELECT COUNT(*) FROM ingested_sources").fetchone()[0]
    source = connection.execute(
        "SELECT sha256, authorization_status, source_kind, authorization_evidence "
        "FROM ingested_sources WHERE id = ?",
        (EXPECTED_SOURCE_ID,),
    ).fetchone()
    if source is None or source[0] != EXPECTED_SOURCE_SHA256:
        raise MigrationPreflightError("Expected Sintel source record/hash was not found remotely")
    if (
        source[1] != "AUTHORIZED"
        or source[2] != "AUTHORIZED_URL"
        or not isinstance(source[3], str)
        or any(item not in source[3] for item in REQUIRED_SINTEL_EVIDENCE)
    ):
        raise MigrationPreflightError(
            "Sintel source-rights prerequisites are not currently authorized with evidence"
        )

    if applied:
        if "source_rights_history" not in tables:
            raise MigrationPreflightError(
                "Migration 007 is recorded applied but its history table is absent"
            )
        history_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(source_rights_history)").fetchall()
        }
        required_history_columns = {
            "id",
            "source_id",
            "source_sha256",
            "authorization_status",
            "actor",
            "evidence",
            "recorded_at",
        }
        if not required_history_columns.issubset(history_columns):
            raise MigrationPreflightError("Remote source_rights_history columns are incomplete")
        triggers = {
            row[0]: row[1]
            for row in connection.execute(
                "SELECT name, sql FROM sqlite_master WHERE type = 'trigger'"
            ).fetchall()
        }
        required_triggers = {
            "source_rights_history_no_update": (
                "CREATE TRIGGER source_rights_history_no_update "
                "BEFORE UPDATE ON source_rights_history BEGIN "
                "SELECT RAISE(ABORT, 'source rights history is append-only'); END"
            ),
            "source_rights_history_no_delete": (
                "CREATE TRIGGER source_rights_history_no_delete "
                "BEFORE DELETE ON source_rights_history BEGIN "
                "SELECT RAISE(ABORT, 'source rights history is append-only'); END"
            ),
        }
        for name, expected in required_triggers.items():
            definition = triggers.get(name)
            if definition is None or " ".join(definition.split()).rstrip(";").casefold() != (
                " ".join(expected.split()).casefold()
            ):
                raise MigrationPreflightError(
                    f"Migration 007 append-only trigger is missing or malformed: {name}"
                )
        history_count = connection.execute("SELECT COUNT(*) FROM source_rights_history").fetchone()[
            0
        ]
        stale_history = connection.execute(
            "SELECT COUNT(*) FROM source_rights_history h LEFT JOIN ingested_sources s "
            "ON s.id = h.source_id WHERE s.id IS NULL OR h.source_sha256 != s.sha256 "
            "OR h.source_sha256 IS NULL OR length(h.source_sha256) != 64 "
            "OR h.source_sha256 GLOB '*[^a-f0-9]*' "
            "OR h.authorization_status IS NULL "
            "OR h.authorization_status NOT IN ('PENDING', 'AUTHORIZED', 'BLOCKED') "
            "OR h.actor IS NULL OR length(trim(h.actor)) NOT BETWEEN 1 AND 120 "
            "OR h.evidence IS NULL OR length(trim(h.evidence)) NOT BETWEEN 1 AND 1000 "
            "OR h.recorded_at IS NULL OR length(trim(h.recorded_at)) = 0"
        ).fetchone()[0]
        if stale_history:
            raise MigrationPreflightError(
                f"Source-rights history contains {stale_history} invalid or stale event(s)"
            )
        missing_history = connection.execute(
            "SELECT COUNT(*) FROM ingested_sources s WHERE NOT EXISTS "
            "(SELECT 1 FROM source_rights_history h WHERE h.source_id = s.id "
            "AND h.source_sha256 = s.sha256 "
            "AND h.authorization_status = s.authorization_status "
            "AND (s.authorization_evidence IS NULL "
            "OR length(trim(s.authorization_evidence)) = 0 "
            "OR h.evidence = s.authorization_evidence) "
            "AND h.id = (SELECT latest.id FROM source_rights_history latest "
            "WHERE latest.source_id = s.id "
            "ORDER BY latest.recorded_at DESC, latest.id DESC LIMIT 1))"
        ).fetchone()[0]
        if missing_history:
            raise MigrationPreflightError(
                "Source-rights history is missing or hash-mismatched for "
                f"{missing_history} source(s)"
            )
        target_history = connection.execute(
            "SELECT source_sha256, authorization_status, actor "
            "FROM source_rights_history "
            "WHERE source_id = ? ORDER BY recorded_at, id",
            (EXPECTED_SOURCE_ID,),
        ).fetchall()
        if (
            not target_history
            or target_history[0][0] != EXPECTED_SOURCE_SHA256
            or target_history[-1][1] != source[1]
        ):
            raise MigrationPreflightError(
                "Sintel source-rights history does not match current source state/hash"
            )
        return {
            "migration_status": "already_applied_and_verified",
            "source_count": source_count,
            "history_count": history_count,
            "sintel_status": source[1],
            "sintel_source_kind": source[2],
            "sintel_history_events": len(target_history),
            "sintel_latest_actor": target_history[-1][2],
            **ledger_result,
        }

    if "source_rights_history" in tables:
        raise MigrationPreflightError(
            "Rights-history table exists but migration 007 is not recorded applied"
        )
    reserved_objects = {
        "source_rights_history",
        "idx_source_rights_history_source",
        "source_rights_history_no_update",
        "source_rights_history_no_delete",
    }
    collisions = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE name IN (?, ?, ?, ?)",
            tuple(sorted(reserved_objects)),
        ).fetchall()
    }
    if collisions:
        raise MigrationPreflightError(
            "Migration 007 object names are occupied: " + ", ".join(sorted(collisions))
        )
    return {
        "migration_status": "not_applied_preconditions_verified",
        "source_count": source_count,
        "sintel_status": source[1],
        "sintel_source_kind": source[2],
        "statements_parsed": len(statements),
        "read_only": True,
        **ledger_result,
    }


def _verify_reward_ledger_history(connection, tables, *, applied: bool):
    """Validate migration 008 compatibility or its immutable history if already applied."""
    required_ledger_columns = {
        "id",
        "status",
        "amount",
        "currency",
        "external_reference",
        "evidence_source",
        "created_at",
        "reconciled_at",
    }
    ledger_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(reward_ledger)").fetchall()
    }
    if "reward_ledger" not in tables or not required_ledger_columns.issubset(ledger_columns):
        raise MigrationPreflightError(
            "Remote reward_ledger schema is incompatible with migration 008"
        )
    invalid_ledger_rows = connection.execute(
        "SELECT COUNT(*) FROM reward_ledger WHERE id IS NULL OR status IS NULL "
        "OR status NOT IN ('ESTIMATED', 'APPROVED', 'PAYABLE', 'PAID', 'DISPUTED', 'REJECTED') "
        "OR amount IS NULL OR amount < 0 OR amount > 1.7976931348623157e308 "
        "OR currency IS NULL"
    ).fetchone()[0]
    if invalid_ledger_rows:
        raise MigrationPreflightError(
            f"Remote reward ledger has {invalid_ledger_rows} row(s) incompatible with migration 008"
        )

    names = {
        "reward_ledger_history",
        "idx_reward_ledger_history_entry",
        "reward_ledger_history_no_update",
        "reward_ledger_history_no_delete",
    }
    occupied = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE name IN (?, ?, ?, ?)", tuple(sorted(names))
        ).fetchall()
    }
    if not applied:
        if occupied:
            raise MigrationPreflightError(
                "Migration 008 object names are occupied: " + ", ".join(sorted(occupied))
            )
        return {
            "ledger_history_status": "not_applied_preconditions_verified",
            "reward_ledger_entries": connection.execute(
                "SELECT COUNT(*) FROM reward_ledger"
            ).fetchone()[0],
        }

    if "reward_ledger_history" not in tables:
        raise MigrationPreflightError(
            "Migration 008 is recorded applied but reward_ledger_history is absent"
        )
    history_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(reward_ledger_history)").fetchall()
    }
    required_history_columns = {
        "id",
        "ledger_entry_id",
        "sequence",
        "previous_status",
        "status",
        "amount",
        "currency",
        "external_reference",
        "actor",
        "evidence",
        "recorded_at",
    }
    if not required_history_columns.issubset(history_columns):
        raise MigrationPreflightError("Remote reward_ledger_history columns are incomplete")
    triggers = {
        row[0]: row[1]
        for row in connection.execute(
            "SELECT name, sql FROM sqlite_master WHERE type = 'trigger'"
        ).fetchall()
    }
    expected_triggers = {
        "reward_ledger_history_no_update": (
            "CREATE TRIGGER reward_ledger_history_no_update "
            "BEFORE UPDATE ON reward_ledger_history BEGIN "
            "SELECT RAISE(ABORT, 'reward ledger history is append-only'); END"
        ),
        "reward_ledger_history_no_delete": (
            "CREATE TRIGGER reward_ledger_history_no_delete "
            "BEFORE DELETE ON reward_ledger_history BEGIN "
            "SELECT RAISE(ABORT, 'reward ledger history is append-only'); END"
        ),
    }
    for name, expected in expected_triggers.items():
        definition = triggers.get(name)
        if definition is None or " ".join(definition.split()).rstrip(";").casefold() != (
            " ".join(expected.split()).casefold()
        ):
            raise MigrationPreflightError(
                f"Migration 008 append-only trigger is missing or malformed: {name}"
            )
    invalid_events = connection.execute(
        "SELECT COUNT(*) FROM reward_ledger_history h LEFT JOIN reward_ledger l "
        "ON l.id = h.ledger_entry_id WHERE l.id IS NULL OR h.sequence IS NULL "
        "OR h.sequence < 1 OR h.status IS NULL OR h.status NOT IN "
        "('ESTIMATED', 'APPROVED', 'PAYABLE', 'PAID', 'DISPUTED', 'REJECTED') "
        "OR h.previous_status IS NOT NULL AND h.previous_status NOT IN "
        "('ESTIMATED', 'APPROVED', 'PAYABLE', 'PAID', 'DISPUTED', 'REJECTED') "
        "OR h.amount IS NULL OR h.amount < 0 OR h.amount > 1.7976931348623157e308 "
        "OR h.currency IS NULL OR h.currency NOT GLOB '[A-Z][A-Z][A-Z]' "
        "OR (h.sequence = 1 AND h.previous_status IS NOT NULL) "
        "OR (h.sequence > 1 AND h.previous_status IS NULL) "
        "OR h.actor IS NULL OR length(trim(h.actor)) NOT BETWEEN 1 AND 120 "
        "OR h.evidence IS NULL OR length(trim(h.evidence)) = 0 "
        "OR h.recorded_at IS NULL OR length(trim(h.recorded_at)) = 0"
    ).fetchone()[0]
    sequence_gaps = connection.execute(
        "SELECT COUNT(*) FROM (SELECT ledger_entry_id FROM reward_ledger_history "
        "GROUP BY ledger_entry_id HAVING MIN(sequence) != 1 OR MAX(sequence) != COUNT(*))"
    ).fetchone()[0]
    transition_chain_mismatches = connection.execute(
        "WITH ordered AS (SELECT sequence, previous_status, "
        "LAG(status) OVER (PARTITION BY ledger_entry_id ORDER BY sequence) AS prior_status "
        "FROM reward_ledger_history) SELECT COUNT(*) FROM ordered "
        "WHERE sequence = 1 AND previous_status IS NOT NULL "
        "OR sequence > 1 AND previous_status IS NOT prior_status"
    ).fetchone()[0]
    invalid_transitions = connection.execute(
        "SELECT COUNT(*) FROM reward_ledger_history WHERE sequence > 1 AND NOT ("
        "(previous_status = 'ESTIMATED' AND status IN ('APPROVED', 'REJECTED', 'DISPUTED')) "
        "OR (previous_status = 'APPROVED' AND status IN ('PAYABLE', 'DISPUTED', 'REJECTED')) "
        "OR (previous_status = 'PAYABLE' AND status IN ('PAID', 'DISPUTED', 'REJECTED')) "
        "OR (previous_status = 'PAID' AND status = 'DISPUTED') "
        "OR (previous_status = 'DISPUTED' AND status IN "
        "('APPROVED', 'PAYABLE', 'PAID', 'REJECTED')))"
    ).fetchone()[0]
    stale_states = connection.execute(
        "SELECT COUNT(*) FROM reward_ledger l LEFT JOIN reward_ledger_history h "
        "ON h.ledger_entry_id = l.id AND h.sequence = (SELECT MAX(latest.sequence) "
        "FROM reward_ledger_history latest WHERE latest.ledger_entry_id = l.id) "
        "WHERE h.id IS NULL OR h.status != l.status OR h.amount != l.amount "
        "OR h.currency != l.currency OR h.external_reference IS NOT l.external_reference"
    ).fetchone()[0]
    if (
        invalid_events
        or sequence_gaps
        or transition_chain_mismatches
        or invalid_transitions
        or stale_states
    ):
        raise MigrationPreflightError(
            "Reward ledger history has invalid events, sequence gaps, transition-chain "
            "mismatches, or state mismatches "
            f"(invalid={invalid_events}, gaps={sequence_gaps}, "
            f"chain={transition_chain_mismatches}, transitions={invalid_transitions}, "
            f"stale={stale_states})"
        )
    return {
        "ledger_history_status": "already_applied_and_verified",
        "reward_ledger_entries": connection.execute(
            "SELECT COUNT(*) FROM reward_ledger"
        ).fetchone()[0],
        "reward_ledger_history_events": connection.execute(
            "SELECT COUNT(*) FROM reward_ledger_history"
        ).fetchone()[0],
    }


def _format_result(result: dict[str, object]) -> str:
    return "Turso migration preflight passed; " + "; ".join(
        f"{key}={value}" for key, value in result.items()
    )


def main() -> int:
    try:
        settings = Settings.from_env()
        if not settings.uses_remote_database:
            raise MigrationPreflightError(
                "Refusing to inspect local SQLite; remote Turso is required"
            )
        database = Database(settings)
        migration_path = ROOT / "migrations" / RIGHTS_MIGRATION
        migration_sql = migration_path.read_text(encoding="utf-8")
        connection = database.connect()
        try:
            result = verify_remote_database(connection, migration_sql)
        finally:
            connection.close()
        print(_format_result(result))
        return 0
    except (ConfigurationError, DatabaseError, MigrationPreflightError) as exc:
        print(f"Turso migration preflight failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
