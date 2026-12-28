"""Tests for the calling, detail, and decision agents."""

import unittest

from app.agents.mock_llm import contains_safety_issue, mock_classify_call, mock_extract_details
from app.agents.retriever import FaqPriceRetriever
from app.db.models import Appointment, Customer, Escalation, WaitingListEntry
from app.db.mongo import get_client, get_database
from app.db.postgres import get_sessionmaker
from app.graph.workflow import build_workflow, run_workflow
from app.seed import initialize_databases

DETAIL = "appliance: {appliance} | problem: {problem} | landmark: {landmark} | slot: {slot}"


def details(appliance: str, problem: str, landmark: str, slot: str) -> str:
    return DETAIL.format(appliance=appliance, problem=problem, landmark=landmark, slot=slot)


class MockInterpreterTest(unittest.TestCase):
    def test_menu_and_safety_phrases(self):
        self.assertEqual(mock_classify_call("1"), "confirm")
        self.assertEqual(mock_classify_call("2"), "cancel")
        self.assertEqual(mock_classify_call("3"), "reschedule")
        self.assertEqual(mock_classify_call("no answer"), "no_answer")
        self.assertEqual(mock_classify_call("do not call"), "do_not_call")
        self.assertEqual(mock_classify_call("how much does a visit cost?"), "faq")
        self.assertEqual(mock_classify_call("maybe later"), "wrong_input")

    def test_urgent_phrases_are_not_assignable(self):
        for problem in ("burning smell", "gas smell", "sparking", "जलने की गंध", "गैस की गंध", "चिंगारी"):
            parsed = mock_extract_details(
                {
                    "text": details("ac", problem, "City Mall", "09:00-11:00"),
                    "language": "en",
                    "known_appliance": "ac",
                    "current_slot": "09:00-11:00",
                    "outcome": "confirm",
                }
            )
            self.assertTrue(parsed["urgent"])
            self.assertTrue(parsed["complete"])

    def test_hindi_reply_uses_english_json_keys(self):
        parsed = mock_extract_details(
            {
                "text": details("refrigerator", "फ्रिज ठंडा नहीं कर रहा", "लेक व्यू गेट के पास", "11:00-13:00"),
                "language": "hi",
                "known_appliance": "refrigerator",
                "current_slot": "11:00-13:00",
                "outcome": "confirm",
            }
        )
        self.assertEqual(parsed["language"], "hi")
        self.assertEqual(parsed["appliance"], "refrigerator")
        self.assertEqual(parsed["preferred_slot"], "11:00-13:00")
        self.assertFalse(parsed["urgent"])
        self.assertTrue(parsed["complete"])

    def test_placeholder_retriever_returns_no_documents(self):
        self.assertEqual(FaqPriceRetriever().invoke("visit price"), [])

    def test_hindi_cancel_has_priority_over_haan(self):
        self.assertEqual(
            mock_classify_call("हाँ, लेकिन मुझे appointment cancel करना है"),
            "cancel",
        )
        self.assertEqual(mock_classify_call("हाँ"), "confirm")
        self.assertEqual(mock_classify_call("yes, please confirm"), "confirm")
        self.assertEqual(mock_classify_call("रद्द कर दो"), "cancel")
        self.assertEqual(mock_classify_call("please reschedule"), "reschedule")
        self.assertEqual(mock_classify_call("समय बदल दीजिए"), "reschedule")
        self.assertEqual(mock_classify_call("कन्फर्म कर दो"), "confirm")
        self.assertNotEqual(mock_classify_call("पास में हाँ लिख दिया"), "confirm")

    def test_urgent_reply_stays_complete_when_details_exist(self):
        parsed = mock_extract_details(
            {
                "text": details("refrigerator", "gas smell from the back", "River Park", "16:00-18:00"),
                "language": "en",
                "known_appliance": "refrigerator",
                "current_slot": "16:00-18:00",
                "outcome": "confirm",
            }
        )
        self.assertTrue(parsed["urgent"])
        self.assertTrue(parsed["complete"])
        self.assertTrue(contains_safety_issue("cancel, but there is a gas smell"))
        self.assertTrue(contains_safety_issue("there is a burning smell"))
        self.assertTrue(contains_safety_issue("sparking from the switch"))


class AgentWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session_factory = get_sessionmaker()

    def setUp(self):
        initialize_databases(reset=True)
        client = get_client()
        try:
            database = get_database(client)
            database.call_transcripts.delete_many({})
            database.extracted_details.delete_many({})
        finally:
            client.close()

    @classmethod
    def tearDownClass(cls):
        initialize_databases(reset=True)

    def booking(self, appointment_id: int):
        with self.session_factory() as session:
            appointment = session.get(Appointment, appointment_id)
            customer = session.get(Customer, appointment.customer_id)
            return {
                "status": appointment.status,
                "technician_id": appointment.technician_id,
                "slot": appointment.slot,
                "do_not_call": customer.do_not_call,
                "name": customer.name,
            }

    def escalations(self, appointment_id: int) -> list[str]:
        with self.session_factory() as session:
            rows = session.query(Escalation).filter_by(appointment_id=appointment_id).all()
            return [row.reason for row in rows]

    def transcript(self, appointment_id: int) -> dict:
        client = get_client()
        try:
            return get_database(client).call_transcripts.find_one({"appointment_id": appointment_id})
        finally:
            client.close()

    def test_graph_routes_all_three_agents_and_human_handoff(self):
        graph = build_workflow()
        self.assertTrue({"calling", "detail", "decision", "human_handoff", "save"}.issubset(set(graph.nodes)))

    def test_english_confirm_keeps_technician(self):
        result = run_workflow(
            1,
            ["1", details("ac", "not cooling", "City Mall gate 2", "09:00-11:00")],
        )
        booking = self.booking(1)
        self.assertEqual(result["outcome"], "confirm")
        self.assertEqual(booking["status"], "confirmed")
        self.assertEqual(booking["technician_id"], 1)
        self.assertEqual(booking["slot"], "09:00-11:00")
        self.assertIn("Confirmed", result["reason"])
        self.assertNotIn("\n", result["reason"])
        saved = self.transcript(1)
        customer_lines = [turn["text"] for turn in saved["turns"] if turn["role"] == "customer"]
        self.assertEqual(customer_lines[0], "1")
        self.assertEqual(saved["turns"][-1]["role"], "customer")

    def test_hindi_confirm_stores_structured_details(self):
        result = run_workflow(
            2,
            ["हाँ", details("refrigerator", "फ्रिज ठंडा नहीं कर रहा", "लेक व्यू गेट के पास", "11:00-13:00")],
        )
        self.assertEqual(result["details"]["language"], "hi")
        self.assertEqual(result["details"]["problem"], "फ्रिज ठंडा नहीं कर रहा")
        self.assertEqual(self.booking(2)["status"], "confirmed")
        client = get_client()
        try:
            stored = get_database(client).extracted_details.find_one({"appointment_id": 2})
        finally:
            client.close()
        self.assertEqual(stored["details"]["landmark"], "लेक व्यू गेट के पास")

    def test_cancel_fills_slot_from_waiting_list(self):
        result = run_workflow(6, ["2"])
        self.assertEqual(self.booking(6)["status"], "cancelled")
        self.assertIsNone(self.booking(6)["technician_id"])
        with self.session_factory() as session:
            booked = session.query(WaitingListEntry).filter_by(status="booked").all()
            self.assertEqual([row.name for row in booked], ["Pooja Deshmukh"])
            pooja = session.query(Customer).filter_by(name="Pooja Deshmukh").one()
            visit = session.query(Appointment).filter_by(customer_id=pooja.id).one()
            self.assertEqual(visit.technician_id, 2)
            self.assertEqual(visit.slot, "14:00-16:00")
            same_slot = (
                session.query(Appointment)
                .filter(
                    Appointment.technician_id == 2,
                    Appointment.slot == "14:00-16:00",
                    Appointment.status != "cancelled",
                )
                .count()
            )
            self.assertEqual(same_slot, 1)
        self.assertIn("Pooja Deshmukh", result["reason"])

    def test_reschedule_to_busy_slot_keeps_original(self):
        result = run_workflow(
            1,
            ["3", details("ac", "not cooling", "Palm Street", "11:00-13:00")],
        )
        booking = self.booking(1)
        self.assertEqual(booking["slot"], "09:00-11:00")
        self.assertEqual(booking["technician_id"], 1)
        self.assertEqual(booking["status"], "scheduled")
        self.assertIn("already booked", result["reason"])

    def test_reschedule_to_free_slot_moves_visit(self):
        result = run_workflow(
            1,
            ["3", details("ac", "not cooling", "Palm Street", "16:00-18:00")],
        )
        booking = self.booking(1)
        self.assertEqual(booking["slot"], "16:00-18:00")
        self.assertEqual(booking["technician_id"], 1)
        self.assertEqual(booking["status"], "rescheduled")
        self.assertIn("moved", result["reason"])

    def test_two_wrong_replies_go_to_human_review(self):
        result = run_workflow(3, ["maybe", "whatever"])
        booking = self.booking(3)
        self.assertEqual(booking["status"], "scheduled")
        self.assertEqual(booking["technician_id"], 1)
        self.assertEqual(booking["slot"], "14:00-16:00")
        self.assertTrue(self.escalations(3))
        self.assertIn("valid", result["reason"])
        saved = self.transcript(3)
        customer_lines = [turn["text"] for turn in saved["turns"] if turn["role"] == "customer"]
        self.assertEqual(customer_lines, ["maybe", "whatever"])

    def test_no_answer_leaves_waiting_list_untouched(self):
        run_workflow(4, ["no answer"])
        self.assertEqual(self.booking(4)["status"], "no_answer")
        with self.session_factory() as session:
            waiting = session.query(WaitingListEntry).filter_by(status="waiting").count()
        self.assertEqual(waiting, 4)

    def test_do_not_call_keeps_booking(self):
        result = run_workflow(5, ["do not call"])
        booking = self.booking(5)
        self.assertTrue(booking["do_not_call"])
        self.assertEqual(booking["status"], "scheduled")
        self.assertEqual(booking["technician_id"], 2)
        self.assertIn("Do-not-call", result["reason"])

    def test_gas_smell_is_not_auto_assigned(self):
        before = self.booking(7)
        result = run_workflow(
            7,
            ["1", details("refrigerator", "gas smell from the back", "River Park", "16:00-18:00")],
        )
        after = self.booking(7)
        self.assertTrue(result["urgent"])
        self.assertEqual(after["technician_id"], before["technician_id"])
        self.assertEqual(after["slot"], before["slot"])
        self.assertEqual(after["status"], "escalated")
        self.assertIn("Urgent", result["reason"])
        self.assertTrue(result["details"]["complete"])
        with self.session_factory() as session:
            self.assertEqual(session.query(Customer).count(), 10)

    def test_faq_question_uses_placeholder_then_confirm(self):
        result = run_workflow(
            8,
            ["How much does a visit cost?", "1", details("ac", "not cooling", "Temple Street", "09:00-11:00")],
        )
        self.assertTrue(result["faq_answered"])
        saved = self.transcript(8)
        agent_lines = [turn["text"] for turn in saved["turns"] if turn["role"] == "agent"]
        self.assertTrue(any("price list" in line for line in agent_lines))
        self.assertEqual(self.booking(8)["status"], "confirmed")

    def test_safety_words_block_cancel_confirm_and_reschedule(self):
        cases = [
            (6, ["cancel, but there is a gas smell"], 2, "14:00-16:00"),
            (1, ["confirm, there is a burning smell"], 1, "09:00-11:00"),
            (
                1,
                ["3", details("ac", "sparking from the plug", "Palm Street", "16:00-18:00")],
                1,
                "09:00-11:00",
            ),
        ]
        for appointment_id, replies, technician_id, slot in cases:
            initialize_databases(reset=True)
            result = run_workflow(appointment_id, replies)
            booking = self.booking(appointment_id)
            self.assertTrue(result["urgent"], replies)
            self.assertNotEqual(booking["status"], "cancelled", replies)
            self.assertNotEqual(booking["status"], "confirmed", replies)
            self.assertNotEqual(booking["status"], "rescheduled", replies)
            self.assertEqual(booking["technician_id"], technician_id, replies)
            self.assertEqual(booking["slot"], slot, replies)
            self.assertTrue(self.escalations(appointment_id), replies)
            with self.session_factory() as session:
                booked = session.query(WaitingListEntry).filter_by(status="booked").count()
            self.assertEqual(booked, 0, replies)

    def test_confirm_requires_skill_and_open_slot(self):
        skill_result = run_workflow(
            1,
            ["1", details("washing_machine", "not spinning", "Palm Street", "09:00-11:00")],
        )
        skill_booking = self.booking(1)
        self.assertNotEqual(skill_booking["status"], "confirmed")
        self.assertEqual(skill_booking["status"], "escalated")
        self.assertEqual(skill_booking["technician_id"], 1)
        self.assertEqual(skill_booking["slot"], "09:00-11:00")
        self.assertIn("human review", skill_result["reason"])

        initialize_databases(reset=True)
        slot_result = run_workflow(
            1,
            ["1", details("ac", "not cooling", "Palm Street", "11:00-13:00")],
        )
        slot_booking = self.booking(1)
        self.assertNotEqual(slot_booking["status"], "confirmed")
        self.assertEqual(slot_booking["technician_id"], 1)
        self.assertEqual(slot_booking["slot"], "09:00-11:00")
        self.assertIn("human review", slot_result["reason"])
        self.assertTrue(self.escalations(1))


if __name__ == "__main__":
    unittest.main()
