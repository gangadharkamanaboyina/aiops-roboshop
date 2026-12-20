import unittest

from aiops.app.anomaly import detect_anomalies
from aiops.app.models import MetricPoint


class TestAnomalyDetection(unittest.TestCase):
    def test_detects_clear_spike(self):
        points = [
            MetricPoint("mongodb", "memory_mb", f"2026-12-20T09:5{i}:00Z", v)
            for i, v in enumerate([200, 205, 202, 198, 201, 204, 203, 520])
        ]
        anomalies = detect_anomalies(points, z_threshold=2.0)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0].service, "mongodb")
        self.assertEqual(anomalies[0].value, 520)
        self.assertIn("iqr", anomalies[0].method)

    def test_no_anomalies_on_flat_series(self):
        points = [
            MetricPoint("redis", "memory_mb", f"2026-12-20T09:5{i}:00Z", 120.0)
            for i in range(6)
        ]
        self.assertEqual(detect_anomalies(points), [])

    def test_ignores_series_shorter_than_min_points(self):
        points = [
            MetricPoint("cart", "latency_ms", "2026-12-20T09:50:00Z", 10),
            MetricPoint("cart", "latency_ms", "2026-12-20T09:51:00Z", 999),
        ]
        self.assertEqual(detect_anomalies(points, min_points=5), [])


if __name__ == "__main__":
    unittest.main()
