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
