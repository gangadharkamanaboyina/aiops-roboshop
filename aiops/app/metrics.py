"""Thread-safe, stdlib-only Prometheus metrics registry for the AIOps API."""

import threading
from typing import Dict, Tuple

LATENCY_BUCKETS = (0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.requests_total: int = 0
        self.incidents_analyzed: int = 0
        self._http_requests: Dict[Tuple[str, str, str], int] = {}
        self._duration_buckets: Dict[float, int] = {b: 0 for b in LATENCY_BUCKETS}
        self._duration_count: int = 0
        self._duration_sum: float = 0.0

    def record_http_request(self, method: str, path: str, status: int, duration_seconds: float) -> None:
        key = (method, path, str(status))
        with self._lock:
            self.requests_total += 1
            self._http_requests[key] = self._http_requests.get(key, 0) + 1
            self._duration_count += 1
            self._duration_sum += max(duration_seconds, 0.0)
            for bound in LATENCY_BUCKETS:
                if duration_seconds <= bound:
                    self._duration_buckets[bound] += 1

    def inc_incidents_analyzed(self) -> None:
        with self._lock:
            self.incidents_analyzed += 1

    def render_prometheus(self) -> str:
        with self._lock:
            lines = [
                "# HELP aiops_requests_total Total HTTP requests handled",
                "# TYPE aiops_requests_total counter",
                f"aiops_requests_total {self.requests_total}",
                "# HELP aiops_incidents_analyzed_total Total incidents analyzed",
                "# TYPE aiops_incidents_analyzed_total counter",
                f"aiops_incidents_analyzed_total {self.incidents_analyzed}",
                "# HELP http_requests_total Total HTTP requests by method, path, and status",
                "# TYPE http_requests_total counter",
            ]
            for (method, path, status), count in sorted(self._http_requests.items()):
                escaped_path = path.replace("\\", "\\\\").replace('"', '\\"')
                lines.append(
                    f'http_requests_total{{method="{method}",path="{escaped_path}",status="{status}"}} {count}'
                )
            lines.extend([
                "# HELP http_request_duration_seconds HTTP request latency in seconds",
                "# TYPE http_request_duration_seconds histogram",
            ])
            for bound in LATENCY_BUCKETS:
                lines.append(
                    f'http_request_duration_seconds_bucket{{le="{bound}"}} {self._duration_buckets[bound]}'
                )
            lines.append(f'http_request_duration_seconds_bucket{{le="+Inf"}} {self._duration_count}')
            lines.append(f"http_request_duration_seconds_sum {self._duration_sum:.6f}")
            lines.append(f"http_request_duration_seconds_count {self._duration_count}")
            return "\n".join(lines) + "\n"
