import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pyRoute13"))
from ai_workflow import simulate


class WorkflowTest(unittest.TestCase):
    def test_one_agent_runs_sequentially(self):
        self.assertEqual(
            simulate(parallel=False),
            [
                (0, 8, "Developer", "Research codebase"),
                (8, 20, "Developer", "Design tests"),
                (20, 40, "Developer", "Implement feature"),
                (40, 45, "Developer", "Review changes"),
            ],
        )

    def test_developer_waits_for_test_design(self):
        self.assertEqual(
            simulate(parallel=True),
            [
                (0, 8, "Developer", "Research codebase"),
                (0, 12, "Tester", "Design tests"),
                (12, 32, "Developer", "Implement feature"),
                (32, 37, "Developer", "Review changes"),
            ],
        )
