import unittest
from src.submit_enrollment import submitEnrollment
from src.test_doubles import PortContainer


class TestSubmitEnrollmentU8(unittest.TestCase):
    def setUp(self):
        self.ports = PortContainer(initial_seats={"KLS001": 5})
        self.base_req = {
            "studentId": "MHS001",
            "classId": "KLS001",
            "term": "2026-GANJIL",
            "idempotencyKey": "abcdefghijklmnop",
        }

    def test_UT00_baseline_contract_callable(self):
        res = submitEnrollment(self.base_req, self.ports)
        self.assertIsInstance(res, dict)
        self.assertIn("code", res)

    def test_UT01_new_key_seat_available_succeeds(self):
        res = submitEnrollment(self.base_req, self.ports)
        self.assertEqual(res["code"], "OK")
        self.assertEqual(res["enrollmentId"], "ENR-0001")
        self.assertEqual(self.ports.seat.remaining("KLS001"), 4)
        self.assertEqual(len(self.ports.enrollment.records), 1)
        self.assertEqual(self.ports.idempotency.completed_count, 1)
        self.assertEqual(self.ports.idempotency.active_claims_count, 0)

    def test_UT02_replay_same_key_and_payload_returns_first_without_side_effects(self):
        first = submitEnrollment(self.base_req, self.ports)
        second = submitEnrollment(self.base_req, self.ports)

        self.assertEqual(first, {"code": "OK", "enrollmentId": "ENR-0001"})
        self.assertEqual(second, first)
        self.assertEqual(len(self.ports.seat.calls["tryReserve"]), 1)
        self.assertEqual(len(self.ports.enrollment.calls["save"]), 1)
        self.assertEqual(self.ports.seat.remaining("KLS001"), 4)
        self.assertEqual(len(self.ports.enrollment.records), 1)
