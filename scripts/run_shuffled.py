"""
Runner pengujian dengan pengacakan urutan eksekusi untuk memverifikasi
independensi antar-skenario (prinsip FIRST - Independent).
"""
import os
import sys
import random
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def run_shuffled(seed=20261123):
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=os.path.join(ROOT, "tests"), pattern="test_*.py")
    flat_tests = []

    def collect(s):
        for item in s:
            if isinstance(item, unittest.TestSuite):
                collect(item)
            else:
                flat_tests.append(item)

    collect(suite)
    rng = random.Random(seed)
    rng.shuffle(flat_tests)
    shuffled_suite = unittest.TestSuite(flat_tests)
    print(f"Running {len(flat_tests)} tests in shuffled order (seed={seed})...")
    result = unittest.TextTestRunner(verbosity=2).run(shuffled_suite)
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    run_shuffled()
