from collections import deque
import threading
import time
from typing import Any, Deque, Dict, List, Optional

from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from .alertmanager import parse_alertmanager_payload
from .anomaly import detect_anomalies
from .correlator import group_alerts, rank_root_cause_candidates
from .dependencies import get_downstream_impact, get_upstream_dependencies
from .metrics import MetricsRegistry
from .models import AlertEvent, MetricPoint
from .rca import build_incident_report

app = FastAPI(
    title="Intelligent Roboshop AIOps API",
    version="0.1.0",
    description="Advisory anomaly detection, alert correlation, and evidence-based RCA.",
)

_METRICS = MetricsRegistry()
_INCIDENTS_LOCK = threading.Lock()
_RECENT_INCIDENTS: Deque[Dict[str, Any]] = deque(maxlen=50)


@app.middleware("http")
async def record_metrics_middleware(request: Request, call_next: Any) -> Any:
    if request.url.path == "/metrics":
        return await call_next(request)
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start
    route = request.scope.get("route")
    route_path = getattr(route, "path", request.url.path)
    _METRICS.record_http_request(request.method, route_path, response.status_code, duration)
    return response


class MetricPayload(BaseModel):
    service: str
    metric: str
    timestamp: str
    value: float


class AlertPayload(BaseModel):
    name: str
    service: str
    severity: str
    timestamp: str
    message: str = ""
    labels: Dict[str, str] = Field(default_factory=dict)


class IncidentRequest(BaseModel):
    incident_id: str = "INC-001"
    alerts: List[AlertPayload] = Field(default_factory=list)
    metrics: Optional[List[MetricPayload]] = None


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "auto_remediation": "disabled"}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    return _METRICS.render_prometheus()


@app.get("/dependencies/{service}")
def dependencies(service: str) -> Dict[str, Any]:
    return {
        "service": service,
        "upstream_dependencies": get_upstream_dependencies(service),
        "downstream_impact": get_downstream_impact(service),
    }


@app.post("/analyze/metrics")
def analyze_metrics(payload: List[MetricPayload]) -> Dict[str, Any]:
    points = [MetricPoint(**item.dict()) for item in payload]
    anomalies = detect_anomalies(points)
    return {"anomalies": [a.to_dict() for a in anomalies]}


@app.post("/analyze/alerts")
def analyze_alerts(payload: List[AlertPayload]) -> Dict[str, Any]:
    alerts = [AlertEvent(**item.dict()) for item in payload]
    clusters = group_alerts(alerts)
    ranked = rank_root_cause_candidates(alerts)
    return {
        "cluster_count": len(clusters),
        "ranked_root_causes": [{"service": s, "confidence": c} for s, c in ranked],
    }


@app.post("/analyze/incident")
def analyze_incident(request: IncidentRequest) -> Dict[str, Any]:
    _METRICS.inc_incidents_analyzed()
    alerts = [AlertEvent(**item.dict()) for item in request.alerts]
    metric_points = [MetricPoint(**item.dict()) for item in (request.metrics or [])]
    report = build_incident_report(request.incident_id, alerts, metric_points).to_dict()
    with _INCIDENTS_LOCK:
        _RECENT_INCIDENTS.appendleft(report)
    return report


@app.post("/webhooks/alertmanager")
def alertmanager_webhook(payload: Dict[str, Any]) -> Dict[str, Any]:
    incident_id, alerts = parse_alertmanager_payload(payload)
    if not alerts:
        return {"status": "ignored", "reason": "no firing alerts"}
    _METRICS.inc_incidents_analyzed()
    report = build_incident_report(incident_id, alerts, []).to_dict()
    with _INCIDENTS_LOCK:
        _RECENT_INCIDENTS.appendleft(report)
    return {"status": "analyzed", "report": report}


@app.get("/incidents")
def list_incidents() -> Dict[str, Any]:
    with _INCIDENTS_LOCK:
        items = list(_RECENT_INCIDENTS)
    return {"count": len(items), "incidents": items}
