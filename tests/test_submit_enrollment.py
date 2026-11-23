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

    def test_UT07_key_length_15_rejected_without_mutation_or_port_calls(self):
        req = {**self.base_req, "idempotencyKey": "a" * 15}
        res = submitEnrollment(req, self.ports)
        self.assertEqual(res, {"code": "INVALID_KEY"})
        self.assertEqual(self.ports.total_all_calls(), 0)
        self.assertEqual(self.ports.seat.remaining("KLS001"), 5)

    def test_UT08_key_length_16_accepted_when_valid(self):
        req = {**self.base_req, "idempotencyKey": "k" * 16}
        res = submitEnrollment(req, self.ports)
        self.assertEqual(res, {"code": "OK", "enrollmentId": "ENR-0001"})

    def test_UT09_key_length_64_accepted_when_valid(self):
        req = {**self.base_req, "idempotencyKey": "k" * 64}
        res = submitEnrollment(req, self.ports)
        self.assertEqual(res, {"code": "OK", "enrollmentId": "ENR-0001"})

    def test_UT10_key_length_65_rejected_without_mutation_or_port_calls(self):
        req = {**self.base_req, "idempotencyKey": "a" * 65}
        res = submitEnrollment(req, self.ports)
        self.assertEqual(res, {"code": "INVALID_KEY"})
        self.assertEqual(self.ports.total_all_calls(), 0)
        self.assertEqual(self.ports.seat.remaining("KLS001"), 5)

    def test_UT11_same_key_different_student_or_term_processed_independently(self):
        res_mhs1 = submitEnrollment(self.base_req, self.ports)
        req_mhs2 = {**self.base_req, "studentId": "MHS002"}
        res_mhs2 = submitEnrollment(req_mhs2, self.ports)
        req_term2 = {**self.base_req, "term": "2026-GENAP"}
        res_term2 = submitEnrollment(req_term2, self.ports)

        self.assertEqual(res_mhs1, {"code": "OK", "enrollmentId": "ENR-0001"})
        self.assertEqual(res_mhs2, {"code": "OK", "enrollmentId": "ENR-0002"})
        self.assertEqual(res_term2, {"code": "OK", "enrollmentId": "ENR-0003"})
        self.assertEqual(self.ports.seat.remaining("KLS001"), 2)
        self.assertEqual(len(self.ports.enrollment.records), 3)

    def test_UT12_replay_still_returns_first_result_even_if_seat_double_now_full(self):
        first = submitEnrollment(self.base_req, self.ports)
        self.assertEqual(first, {"code": "OK", "enrollmentId": "ENR-0001"})

        self.ports.seat.set_available_seats("KLS001", 0)
        replay = submitEnrollment(self.base_req, self.ports)

        self.assertEqual(replay, first)
        self.assertEqual(len(self.ports.seat.calls["tryReserve"]), 1)
        self.assertEqual(len(self.ports.enrollment.records), 1)

    def test_UT13_fingerprint_deterministic_regardless_of_dict_key_order(self):
        req_order_1 = {
            "studentId": "MHS001",
            "classId": "KLS001",
            "term": "2026-GANJIL",
            "idempotencyKey": "abcdefghijklmnop",
        }
        req_order_2 = {
            "idempotencyKey": "abcdefghijklmnop",
            "term": "2026-GANJIL",
            "classId": "KLS001",
            "studentId": "MHS001",
        }
        first = submitEnrollment(req_order_1, self.ports)
        second = submitEnrollment(req_order_2, self.ports)
        self.assertEqual(second, first)
        self.assertEqual(len(self.ports.enrollment.records), 1)
