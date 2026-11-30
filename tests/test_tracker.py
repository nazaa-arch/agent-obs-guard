import os
import tempfile
import unittest

from agent_obs.tracker import AgentTracker


class TestAgentTracker(unittest.TestCase):
    def test_record_and_guardrails(self):
        fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            tracker = AgentTracker(db_path)
            tracker.record_run("planner", "gemini-2.5-flash", 1000, 400, 520.0, "success")
            tracker.record_run("planner", "gemini-2.5-flash", 1200, 300, 3100.0, "error", "timeout")

            report = tracker.evaluate_guardrails(max_p95_ms=2000.0, max_error_rate=0.1)
            self.assertFalse(report["healthy"])
            self.assertEqual(report["metrics"]["total_runs"], 2)
            self.assertEqual(len(report["alerts"]), 2)
        finally:
            if os.path.exists(db_path):
                os.remove(db_path)


if __name__ == "__main__":
    unittest.main()
