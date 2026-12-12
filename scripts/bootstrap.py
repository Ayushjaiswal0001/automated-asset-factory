"""Initialize or update the configured ClipForge database schema."""

import argparse
import sys

from clipforge.config import Settings, is_default_local_database_path
from clipforge.db import Database


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-default-database",
        action="store_true",
        help="confirm migration of the default local application database",
    )
    args = parser.parse_args(argv)
    settings = Settings.from_env()
    if (
        not settings.uses_remote_database
        and is_default_local_database_path(settings.database_path)
        and not args.allow_default_database
    ):
        print(
            "Refusing implicit migration of the default local application database; "
            "select an isolated CLIPFORGE_DATABASE_PATH or pass --allow-default-database.",
            file=sys.stderr,
        )
        return 2
    applied = Database(settings).migrate()
    print("Applied: " + (", ".join(applied) if applied else "schema already current"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
