import sys
import unittest
from pathlib import Path
from threading import Barrier

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pyRoute13"))
from q4_workflow import run


class Q4WorkflowTest(unittest.TestCase):
    def test_virtual_clock_uses_estimates(self):
        results = run(estimates=(15, 3))
        self.assertEqual(results[True], (3, [8, 12, 32, 37]))
        self.assertEqual(results[False], (15, [8, 20, 40, 45]))

    def test_live_workers_overlap(self):
        both_running = Barrier(2, timeout=5)

        def worker(parallel):
            both_running.wait()
            return [8, 12, 32, 37] if parallel else [8, 20, 40, 45]

        self.assertEqual(set(run(worker)), {True, False})

    def test_reject_incorrect_fixture(self):
        with self.assertRaisesRegex(ValueError, "expected"):
            run(lambda parallel: [0])
