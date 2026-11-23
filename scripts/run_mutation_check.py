"""
Script Mutation Testing untuk U8-R05 (Fingerprint Conflict Check).
Menghapus pengecekan fingerprint pada salinan sementara modul, menjalankan
UT03 (test_UT03_same_key_different_classId_returns_conflict), mencatat
assertion yang gagal, lalu mengembalikan kode asli dan menjalankan seluruh suite.
"""
import os
import sys
import unittest
from io import StringIO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

SRC_FILE = os.path.join(ROOT, "src", "submit_enrollment.py")


def run_mutation():
    with open(SRC_FILE, "r", encoding="utf-8") as f:
        original_code = f.read()

    target_block = (
        '    if existing is not None:\n'
        '        if existing["fingerprint"] != fingerprint:\n'
        '            return {"code": "IDEMPOTENCY_CONFLICT"}\n'
        '        return dict(existing["result"])'
    )
    mutated_block = (
        '    if existing is not None:\n'
        '        # MUTATION: fingerprint conflict check intentionally removed\n'
        '        return dict(existing["result"])'
    )
    assert target_block in original_code, "Target fingerprint check block not found!"
    mutated_code = original_code.replace(target_block, mutated_block, 1)

    try:
        with open(SRC_FILE, "w", encoding="utf-8") as f:
            f.write(mutated_code)

        for k in list(sys.modules.keys()):
            if k.startswith("src") or k.startswith("tests"):
                del sys.modules[k]

        from tests.test_submit_enrollment import TestSubmitEnrollmentU8
        suite = unittest.TestSuite([
            TestSubmitEnrollmentU8("test_UT03_same_key_different_classId_returns_conflict")
        ])
        stream = StringIO()
        runner = unittest.TextTestRunner(stream=stream, verbosity=2)
        result = runner.run(suite)
        print("=== MUTATION RUN OUTPUT (UT03) ===")
        print(stream.getvalue())
        assert not result.wasSuccessful(), "MUTATION SURVIVED! UT03 did not fail."
        print("STATUS: MUTATION KILLED (Terdeteksi oleh assertion perilaku pada UT03).")
    finally:
        with open(SRC_FILE, "w", encoding="utf-8") as f:
            f.write(original_code)
        print("\n=== RESTORING ORIGINAL CODE & RE-RUNNING FULL SUITE ===")
        for k in list(sys.modules.keys()):
            if k.startswith("src") or k.startswith("tests"):
                del sys.modules[k]
        from tests import test_submit_enrollment
        full_suite = unittest.TestLoader().loadTestsFromModule(test_submit_enrollment)
        stream2 = StringIO()
        res2 = unittest.TextTestRunner(stream=stream2, verbosity=2).run(full_suite)
        print(stream2.getvalue())
        assert res2.wasSuccessful(), "Post-restore full suite failed!"


if __name__ == "__main__":
    run_mutation()
