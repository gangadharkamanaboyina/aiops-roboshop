import json
import os
import unittest

from aiops.app.cli import run_from_file
from aiops.app.rca import build_incident_report


class TestRCA(unittest.TestCase):
    def test_cli_sample_report_identifies_mongodb(self):
        sample_path = os.path.join(os.path.dirname(__file__), "sample_data.json")
        report = run_from_file(sample_path)
        self.assertEqual(report["suspected_root_cause"], "mongodb")
        self.assertFalse(report["auto_remediation_allowed"])
        self.assertIn("catalogue", report["blast_radius"])
        self.assertTrue(any("Alert [critical] on mongodb" in e for e in report["evidence"]))
        self.assertTrue(any("Human approval required" in r for r in report["recommendations"]))
        # Ensure JSON-serializable
        json.dumps(report)

    def test_empty_incident(self):
        report = build_incident_report("INC-EMPTY", [], [])
        self.assertEqual(report.suspected_root_cause, "unknown")
        self.assertEqual(report.confidence, 0.0)
        self.assertFalse(report.auto_remediation_allowed)


if __name__ == "__main__":
    unittest.main()
