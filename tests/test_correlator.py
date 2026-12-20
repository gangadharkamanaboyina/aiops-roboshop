import unittest

from aiops.app.correlator import group_alerts, rank_root_cause_candidates
from aiops.app.models import AlertEvent


class TestCorrelator(unittest.TestCase):
    def test_ranks_upstream_mongodb_above_downstream_services(self):
        alerts = [
            AlertEvent("ServiceDown", "mongodb", "critical", "2026-12-20T10:00:00Z"),
            AlertEvent("HighErrorRate", "catalogue", "critical", "2026-12-20T10:01:00Z"),
            AlertEvent("HighLatencyP95", "frontend", "warning", "2026-12-20T10:02:00Z"),
        ]
        ranked = rank_root_cause_candidates(alerts)
        self.assertEqual(ranked[0][0], "mongodb")
        self.assertGreater(ranked[0][1], ranked[1][1])

    def test_groups_related_alerts_into_single_cluster(self):
        alerts = [
            AlertEvent("ServiceDown", "mongodb", "critical", "2026-12-20T10:00:00Z"),
            AlertEvent("HighErrorRate", "catalogue", "critical", "2026-12-20T10:01:00Z"),
        ]
        clusters = group_alerts(alerts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]), 2)

    def test_empty_alerts_returns_empty(self):
        self.assertEqual(rank_root_cause_candidates([]), [])
        self.assertEqual(group_alerts([]), [])


if __name__ == "__main__":
    unittest.main()
