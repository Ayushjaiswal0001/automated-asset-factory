"""Check the Python runtime and database configuration without exposing secrets."""

import sys

from clipforge.config import Settings


def main() -> int:
    if sys.version_info < (3, 12) or sys.version_info >= (3, 13):
        print(f"Unsupported Python version: {sys.version_info.major}.{sys.version_info.minor}")
        return 1
    settings = Settings.from_env()
    database_mode = "remote Turso" if settings.uses_remote_database else "local SQLite"
    print(f"Python: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    print(f"Database mode: {database_mode}")
    print("Publishing enabled: " + str(settings.publishing_enabled).lower())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
