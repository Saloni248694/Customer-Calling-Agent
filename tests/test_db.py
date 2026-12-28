"""Basic checks for the seeded PostgreSQL tables and MongoDB collections."""

import json
import unittest
from datetime import date

from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.config import ROOT
from app.db.models import Appointment, Customer, Escalation, Technician, WaitingListEntry
from app.db.mongo import COLLECTIONS, check_mongo_connection, get_client, get_database
from app.db.postgres import build_engine, check_postgres_connection, get_engine, get_sessionmaker
from app.seed import initialize_databases


class DatabaseSetupTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.message = initialize_databases()
        cls.Session = get_sessionmaker()

    def test_connections(self):
        check_postgres_connection()
        check_mongo_connection()

    def test_postgres_failure_hides_url(self):
        engine = build_engine("postgresql+pg8000://calling_agent:invalid@127.0.0.1:1/calling_agent")
        with self.assertRaises(ConnectionError) as caught:
            check_postgres_connection(engine)
        self.assertNotIn("invalid", str(caught.exception))
        engine.dispose()

    def test_seed_counts_and_names(self):
        customers = json.loads((ROOT / "data" / "customers.json").read_text(encoding="utf-8"))
        technicians = json.loads((ROOT / "data" / "technicians.json").read_text(encoding="utf-8"))
        waitlist = json.loads((ROOT / "data" / "waitlist.json").read_text(encoding="utf-8"))
        with self.Session() as session:
            self.assertEqual(session.query(Customer).count(), 10)
            self.assertEqual(session.query(Technician).count(), 3)
            self.assertEqual(session.query(Appointment).count(), 10)
            self.assertEqual(session.query(WaitingListEntry).count(), 4)
            self.assertEqual(session.query(Escalation).count(), 0)
            stored_names = {row.name for row in session.query(Customer)}
            self.assertEqual(stored_names, {row["name"] for row in customers["customers"]})
            stored_techs = {row.name: row.skills for row in session.query(Technician)}
            self.assertEqual(
                stored_techs,
                {row["name"]: row["skills"] for row in technicians["technicians"]},
            )
            self.assertEqual(
                {row.name for row in session.query(WaitingListEntry)},
                {row["name"] for row in waitlist["waitlist"]},
            )

    def test_two_slots_remain_free(self):
        with self.Session() as session:
            booked = session.query(Appointment).count()
            technician_count = session.query(Technician).count()
        self.assertEqual(technician_count * 4 - booked, 2)

    def test_unique_technician_slot_constraint(self):
        inspector = inspect(get_engine())
        constraints = inspector.get_unique_constraints("appointments")
        columns = {tuple(item["column_names"]) for item in constraints}
        self.assertIn(("technician_id", "visit_date", "slot"), columns)

        with self.Session() as session:
            session.add(
                Appointment(
                    id=9999,
                    customer_id=2,
                    technician_id=1,
                    visit_date=date(2026, 12, 28),
                    slot="09:00-11:00",
                    status="scheduled",
                )
            )
            with self.assertRaises(IntegrityError):
                session.commit()
            session.rollback()
            self.assertIsNone(session.get(Appointment, 9999))

    def test_mongo_collections_exist(self):
        client = get_client()
        try:
            names = set(get_database(client).list_collection_names())
        finally:
            client.close()
        self.assertTrue(set(COLLECTIONS).issubset(names))


if __name__ == "__main__":
    unittest.main()
