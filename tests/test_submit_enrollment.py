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

    def test_UT03_same_key_different_classId_returns_conflict(self):
        first = submitEnrollment(self.base_req, self.ports)
        conflict_req = {**self.base_req, "classId": "KLS002"}
        second = submitEnrollment(conflict_req, self.ports)

        self.assertEqual(second, {"code": "IDEMPOTENCY_CONFLICT"})
        self.assertEqual(first, {"code": "OK", "enrollmentId": "ENR-0001"})
        self.assertEqual(self.ports.seat.remaining("KLS001"), 4)
        self.assertEqual(len(self.ports.enrollment.records), 1)
        stored = self.ports.idempotency.find("MHS001:2026-GANJIL", "abcdefghijklmnop")
        self.assertEqual(stored["result"], first)

    def test_UT04_class_full_returns_class_full_without_enrollment_and_allows_retry(self):
        self.ports.seat.set_available_seats("KLS001", 0)
        res = submitEnrollment(self.base_req, self.ports)

        self.assertEqual(res, {"code": "CLASS_FULL"})
        self.assertEqual(len(self.ports.enrollment.records), 0)
        self.assertEqual(self.ports.seat.remaining("KLS001"), 0)
        self.assertEqual(self.ports.idempotency.completed_count, 0)
        self.assertEqual(self.ports.idempotency.active_claims_count, 0)

        self.ports.seat.set_available_seats("KLS001", 2)
        retry_res = submitEnrollment(self.base_req, self.ports)
        self.assertEqual(retry_res, {"code": "OK", "enrollmentId": "ENR-0001"})
        self.assertEqual(self.ports.seat.remaining("KLS001"), 1)
        self.assertEqual(len(self.ports.enrollment.records), 1)

    def test_UT05_save_fails_after_reserve_releases_seat_and_aborts_claim(self):
        self.ports.enrollment.fail_next_save = True
        res = submitEnrollment(self.base_req, self.ports)

        self.assertEqual(res, {"code": "SAVE_FAILED"})
        self.assertEqual(len(self.ports.seat.calls["release"]), 1)
        self.assertEqual(len(self.ports.idempotency.calls["abort"]), 1)
        self.assertEqual(self.ports.seat.remaining("KLS001"), 5)
        self.assertEqual(len(self.ports.enrollment.records), 0)
        self.assertEqual(self.ports.idempotency.active_claims_count, 0)

    def test_UT06_retry_after_save_failed_succeeds_without_losing_or_duplicating_seat(self):
        self.ports.enrollment.fail_next_save = True
        first = submitEnrollment(self.base_req, self.ports)
        self.assertEqual(first, {"code": "SAVE_FAILED"})

        second = submitEnrollment(self.base_req, self.ports)
        self.assertEqual(second, {"code": "OK", "enrollmentId": "ENR-0001"})
        self.assertEqual(self.ports.seat.remaining("KLS001"), 4)
        self.assertEqual(len(self.ports.enrollment.records), 1)
