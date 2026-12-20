import unittest

from aiops.app.metrics import MetricsRegistry


class TestMetricsRegistry(unittest.TestCase):
    def test_records_requests_and_histogram_buckets(self) -> None:
        reg = MetricsRegistry()
        reg.record_http_request("GET", "/health", 200, 0.02)
        reg.record_http_request("POST", "/analyze/incident", 500, 1.5)
        reg.inc_incidents_analyzed()

        output = reg.render_prometheus()
        self.assertIn("aiops_requests_total 2", output)
        self.assertIn("aiops_incidents_analyzed_total 1", output)
        self.assertIn('http_requests_total{method="GET",path="/health",status="200"} 1', output)
        self.assertIn('http_requests_total{method="POST",path="/analyze/incident",status="500"} 1', output)
        self.assertIn('http_request_duration_seconds_bucket{le="0.01"} 0', output)
        self.assertIn('http_request_duration_seconds_bucket{le="0.05"} 1', output)
        self.assertIn('http_request_duration_seconds_bucket{le="2.5"} 2', output)
        self.assertIn('http_request_duration_seconds_bucket{le="+Inf"} 2', output)
        self.assertIn("http_request_duration_seconds_count 2", output)


if __name__ == "__main__":
    unittest.main()
