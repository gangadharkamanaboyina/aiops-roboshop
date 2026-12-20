import unittest

from aiops.app.alertmanager import parse_alertmanager_payload
from aiops.app.rca import build_incident_report


class TestAlertmanagerWebhook(unittest.TestCase):
    def test_parses_firing_alerts_and_ignores_resolved(self) -> None:
        payload = {
            "groupKey": "group-mongodb-outage",
            "alerts": [
                {
                    "status": "firing",
                    "startsAt": "2026-12-20T17:00:00Z",
                    "labels": {
                        "alertname": "ServiceDown",
                        "job": "mongodb",
                        "severity": "critical",
                    },
                    "annotations": {
                        "summary": "mongodb target is down",
                    },
                },
                {
                    "status": "firing",
                    "startsAt": "2026-12-20T17:00:10Z",
                    "labels": {
                        "alertname": "HighErrorRate",
                        "service": "catalogue",
                        "severity": "critical",
                    },
                    "annotations": {
                        "description": "catalogue 5xx > 5%",
                    },
                },
                {
                    "status": "resolved",
                    "startsAt": "2026-12-20T16:50:00Z",
                    "labels": {"alertname": "ServiceDown", "job": "redis"},
                },
            ],
        }

        inc_id, alerts = parse_alertmanager_payload(payload)
        self.assertTrue(inc_id.startswith("AM-"))
        self.assertEqual(inc_id, parse_alertmanager_payload(payload)[0])
        self.assertEqual(len(alerts), 2)
        self.assertEqual(alerts[0].service, "mongodb")
        self.assertEqual(alerts[1].service, "catalogue")

        report = build_incident_report(inc_id, alerts, []).to_dict()
        self.assertEqual(report["suspected_root_cause"], "mongodb")
        self.assertFalse(report["auto_remediation_allowed"])

    def test_empty_or_all_resolved_returns_no_alerts(self) -> None:
        _, alerts = parse_alertmanager_payload(
            {"alerts": [{"status": "resolved", "labels": {"alertname": "ServiceDown"}}]}
        )
        self.assertEqual(alerts, [])


if __name__ == "__main__":
    unittest.main()
