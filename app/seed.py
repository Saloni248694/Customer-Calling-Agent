"""Create the database tables and load the mock customers, technicians, and waiting list."""

import json
import re
import sys
from datetime import date

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import ROOT, SettingsError
from app.db.models import Appointment, Customer, Technician, WaitingListEntry
from app.db.mongo import (
    MongoConnectionError,
    check_mongo_connection,
    ensure_collections,
    get_client,
    get_database,
)
from app.db.postgres import (
    DatabaseConnectionError,
    check_postgres_connection,
    create_tables,
    get_sessionmaker,
)

DATA_DIR = ROOT / "data"
EXPECTED_COUNTS = {
    "customers": 10,
    "technicians": 3,
    "appointments": 10,
    "waiting_list": 4,
}
ID_TABLES = ("technicians", "customers", "appointments", "waiting_list")


def load_mock(name: str) -> dict:
    path = DATA_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"Mock data file not found: data/{name}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Mock data file data/{name} is not valid JSON.") from exc


def _counts(session) -> dict[str, int]:
    return {
        "customers": session.query(Customer).count(),
        "technicians": session.query(Technician).count(),
        "appointments": session.query(Appointment).count(),
        "waiting_list": session.query(WaitingListEntry).count(),
    }


def _sync_id_sequences(session) -> None:
    for table in ID_TABLES:
        session.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table}), 1), true)"
            )
        )


def _clear_rows(session) -> None:
    session.execute(text("DELETE FROM escalations"))
    session.execute(text("DELETE FROM appointments"))
    session.execute(text("DELETE FROM waiting_list"))
    session.execute(text("DELETE FROM customers"))
    session.execute(text("DELETE FROM technicians"))
    session.commit()


def _insert_mock(session) -> None:
    technicians_doc = load_mock("technicians.json")
    customers_doc = load_mock("customers.json")
    waitlist_doc = load_mock("waitlist.json")
    visit_day = date.fromisoformat(customers_doc["visit_date"])

    if len(technicians_doc["technicians"]) != EXPECTED_COUNTS["technicians"]:
        raise ValueError("technicians.json must contain 3 technicians.")
    if len(customers_doc["customers"]) != EXPECTED_COUNTS["customers"]:
        raise ValueError("customers.json must contain 10 customers.")
    if len(waitlist_doc["waitlist"]) != EXPECTED_COUNTS["waiting_list"]:
        raise ValueError("waitlist.json must contain 4 waiting-list customers.")

    session.add_all(
        Technician(id=row["id"], name=row["name"], skills=row["skills"])
        for row in technicians_doc["technicians"]
    )
    session.flush()
    session.add_all(
        Customer(
            id=row["id"],
            name=row["name"],
            phone=row["phone"],
            language=row["language"],
            address=row["address"],
            appliance=row["appliance"],
            do_not_call=row["do_not_call"],
        )
        for row in customers_doc["customers"]
    )
    session.flush()
    session.add_all(
        Appointment(
            id=row["id"],
            customer_id=row["id"],
            technician_id=row["technician_id"],
            visit_date=visit_day,
            slot=row["slot"],
            status=row["status"],
        )
        for row in customers_doc["customers"]
    )
    session.flush()
    for row in waitlist_doc["waitlist"]:
        session.add(
            WaitingListEntry(
                id=row["id"],
                name=row["name"],
                phone=row["phone"],
                language=row["language"],
                address=row["address"],
                appliance=row["appliance"],
                priority=row["priority"],
                preferred_slot=row["preferred_slot"],
                status=row["status"],
                visit_date=date.fromisoformat(waitlist_doc["visit_date"]),
            )
        )
    _sync_id_sequences(session)
    session.commit()


def initialize_databases(reset: bool = False) -> str:
    """Connect, create schema and collections, then seed mock rows once."""
    check_postgres_connection()
    check_mongo_connection()
    create_tables()

    client = get_client()
    try:
        check_mongo_connection(client)
        ensure_collections(get_database(client))
    finally:
        client.close()

    Session = get_sessionmaker()
    with Session() as session:
        counts = _counts(session)
        has_rows = any(counts.values())
        if has_rows and not reset:
            if counts == EXPECTED_COUNTS:
                return "Database already initialized with the mock data."
            raise RuntimeError(
                "PostgreSQL already has different data. "
                "Run python -m app.seed --reset to reload the mock data."
            )
        if reset and has_rows:
            _clear_rows(session)
        try:
            _insert_mock(session)
        except SQLAlchemyError as exc:
            session.rollback()
            if "uq_technician_visit_slot" in str(exc):
                raise RuntimeError(
                    "Could not insert the mock data. A technician is already booked for that visit date and slot."
                ) from exc
            raise RuntimeError(
                f"Could not insert the mock data ({exc.__class__.__name__})."
            ) from exc

    return (
        "Initialized PostgreSQL and MongoDB. "
        "Seeded 10 customers, 3 technicians, 10 appointments, and 4 waiting-list customers."
    )


def _public_error(exc: Exception) -> str:
    message = re.sub(r"://[^@\s]+@", "://***@", str(exc))
    return f"{exc.__class__.__name__}: {message}"


def main() -> None:
    reset = "--reset" in sys.argv
    try:
        message = initialize_databases(reset=reset)
    except (SettingsError, DatabaseConnectionError, MongoConnectionError, FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"Error: database initialization failed ({_public_error(exc)}).", file=sys.stderr)
        sys.exit(1)
    print(message)


if __name__ == "__main__":
    main()
