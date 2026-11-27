
"""Local packaged-app entry point for the Clinic Reception System."""

import argparse
import logging
import os
import sqlite3
import subprocess
import sys
import webbrowser
from datetime import datetime
from pathlib import Path


PROGRAM_DATA = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
GUI_LOG_PATH = PROGRAM_DATA / "ClinicReception" / "logs" / "launcher.log"

logger = logging.getLogger("clinic.launcher")


def configure_gui_output():
    """Configure writable output streams and startup logging."""

    try:
        GUI_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            filename=str(GUI_LOG_PATH),
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(message)s",
            encoding="utf-8",
            force=True,
        )

        log_file = open(GUI_LOG_PATH, "a", encoding="utf-8")

    except OSError:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(message)s",
            force=True,
        )
        log_file = open(os.devnull, "w", encoding="utf-8")

    if sys.stdout is None:
        sys.stdout = log_file

    if sys.stderr is None:
        sys.stderr = log_file


def verify_sqlite_database(database_path):
    """Return True if a SQLite database passes its integrity check."""

    if not database_path.exists() or database_path.stat().st_size == 0:
        return False

    try:
        database_uri = database_path.resolve().as_uri() + "?mode=ro"

        with sqlite3.connect(database_uri, uri=True) as database:
            result = database.execute("PRAGMA quick_check").fetchone()

        return result is not None and result[0] == "ok"

    except (sqlite3.Error, OSError):
        logger.exception(
            "Could not verify SQLite database: %s",
            database_path,
        )
        return False


def create_backup(force=False):
    """
    Create a verified backup of the currently configured database.

    Automatic startup:
        One verified backup per day.

    Manual --backup:
        A new timestamped backup every time.
    """

    from django.conf import settings
    from django.db import connection
    from django.utils import timezone

    source_path = Path(settings.DB_PATH)

    if not source_path.exists():
        logger.warning(
            "Database does not exist yet. Skipping initial backup: %s",
            source_path,
        )
        return None

    if not verify_sqlite_database(source_path):
        raise RuntimeError(
            "The existing database failed its SQLite integrity check. "
            "No migration will be performed."
        )

    if os.environ.get("CLINIC_PRODUCTION") == "1":
        backup_directory = (
            Path(r"C:\ProgramData\ClinicReception") / "backup"
        )
    else:
        backup_directory = Path(settings.BASE_DIR) / "backups"

    backup_directory.mkdir(parents=True, exist_ok=True)

    current_time = timezone.localtime()

    if force:
        backup_path = backup_directory / (
            f"clinic-manual-{current_time:%Y%m%d-%H%M%S}.sqlite3"
        )
    else:
        backup_path = backup_directory / (
            f"clinic-{current_time:%Y%m%d}.sqlite3"
        )

        # Reuse today's backup if it already exists and is healthy.
        if backup_path.exists():
            if verify_sqlite_database(backup_path):
                logger.info(
                    "Today's verified backup already exists: %s",
                    backup_path,
                )
                return backup_path

            # Never overwrite an existing backup that failed verification.
            backup_path = backup_directory / (
                f"clinic-recovery-{current_time:%Y%m%d-%H%M%S}.sqlite3"
            )

    logger.info("Creating database backup: %s", backup_path)

    connection.ensure_connection()

    if connection.connection is None:
        raise RuntimeError("Could not connect to the clinic database.")

    destination = None

    try:
        destination = sqlite3.connect(backup_path)
        connection.connection.backup(destination)
        destination.commit()

    except Exception:
        logger.exception("Database backup failed.")
        raise

    finally:
        if destination is not None:
            destination.close()

    if not verify_sqlite_database(backup_path):
        raise RuntimeError(
            f"Backup verification failed: {backup_path}. "
            "No database migration will be performed."
        )

    if os.environ.get("CLINIC_PRODUCTION") == "1":
        backup_directory.joinpath("last_backup.txt").write_text(
            timezone.now().isoformat(),
            encoding="utf-8",
        )

    logger.info("Database backup completed and verified: %s", backup_path)

    return backup_path


def run_application():
    """Start the local Django application."""

    from django.core.management import call_command
    from clinic.wsgi import application
    from waitress import serve

    logger.info("Starting Clinic Reception System.")

    # Step 1: Back up the database before applying migrations.
    logger.info("Preparing database backup.")

    create_backup(force=False)

    # Step 2: Apply database migrations.
    logger.info("Running database migrations.")

    call_command(
        "migrate",
        interactive=False,
        verbosity=0,
    )

    logger.info("Database migrations completed.")

    # Step 3: Create missing default services and groups.
    # Existing owner-managed services and prices are preserved.
    logger.info("Initializing clinic services.")

    call_command(
        "setup_clinic",
        verbosity=0,
    )

    logger.info("Clinic initialization completed.")

    # Step 4: Open the application in the browser.
    url = "http://127.0.0.1:8000/"

    edge_paths = (
        Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        / "Microsoft"
        / "Edge"
        / "Application"
        / "msedge.exe",

        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
        / "Microsoft"
        / "Edge"
        / "Application"
        / "msedge.exe",
    )

    browser_opened = False

    for edge_path in edge_paths:
        if edge_path.exists():
            subprocess.Popen([str(edge_path), f"--app={url}"])
            browser_opened = True
            logger.info("Application opened using Microsoft Edge.")
            break

    if not browser_opened:
        webbrowser.open(url)
        logger.info("Application opened using the default browser.")

    # Step 5: Start the local web server.
    logger.info("Starting Waitress on 127.0.0.1:8000.")

    serve(
        application,
        host="127.0.0.1",
        port=8000,
    )


def main():
    parser = argparse.ArgumentParser()

    action = parser.add_mutually_exclusive_group()

    action.add_argument(
        "--reset-password",
        metavar="USERNAME",
    )

    action.add_argument(
        "--backup",
        action="store_true",
    )

    args = parser.parse_args()

    configure_gui_output()

    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        "clinic.settings",
    )

    if getattr(sys, "frozen", False):
        os.environ.setdefault("CLINIC_PRODUCTION", "1")

    try:
        import django

        django.setup()

        if args.backup:
            logger.info("Manual database backup requested.")

            backup_path = create_backup(force=True)

            if backup_path:
                print(f"Backup completed: {backup_path}")
            else:
                print("No database exists yet. Backup skipped.")

            return

        if args.reset_password:
            from reception.password_recovery import reset_password

            reset_password(args.reset_password)

            print("Password reset complete.")
            logger.info(
                "Password reset completed for %s.",
                args.reset_password,
            )

            return

        run_application()

    except Exception:
        logger.exception("Application startup or operation failed.")

        print(
            "The application encountered an error. "
            "Check launcher.log for details."
        )

        raise


if __name__ == "__main__":
    main()
