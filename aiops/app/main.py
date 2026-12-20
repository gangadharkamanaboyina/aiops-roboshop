from typing import Any, Dict, List, Optional

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from .anomaly import detect_anomalies
from .correlator import group_alerts, rank_root_cause_candidates
from .dependencies import get_downstream_impact, get_upstream_dependencies
from .models import AlertEvent, MetricPoint
from .rca import build_incident_report

app = FastAPI(
    title="Intelligent Roboshop AIOps API",
    version="0.1.0",
    description="Advisory anomaly detection, alert correlation, and evidence-based RCA.",
)

_METRICS_COUNTERS: Dict[str, int] = {"requests_total": 0, "incidents_analyzed": 0}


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
    _METRICS_COUNTERS["requests_total"] += 1
    return {"status": "ok", "auto_remediation": "disabled"}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    return (
        "# HELP aiops_requests_total Total HTTP requests handled\n"
        "# TYPE aiops_requests_total counter\n"
        "aiops_requests_total {req}\n"
        "# HELP aiops_incidents_analyzed_total Total incidents analyzed\n"
        "# TYPE aiops_incidents_analyzed_total counter\n"
        "aiops_incidents_analyzed_total {inc}\n"
    ).format(
        req=_METRICS_COUNTERS["requests_total"],
        inc=_METRICS_COUNTERS["incidents_analyzed"],
    )


@app.get("/dependencies/{service}")
def dependencies(service: str) -> Dict[str, Any]:
    _METRICS_COUNTERS["requests_total"] += 1
    return {
        "service": service,
        "upstream_dependencies": get_upstream_dependencies(service),
        "downstream_impact": get_downstream_impact(service),
    }


@app.post("/analyze/metrics")
def analyze_metrics(payload: List[MetricPayload]) -> Dict[str, Any]:
    _METRICS_COUNTERS["requests_total"] += 1
    points = [MetricPoint(**item.dict()) for item in payload]
    anomalies = detect_anomalies(points)
    return {"anomalies": [a.to_dict() for a in anomalies]}


@app.post("/analyze/alerts")
def analyze_alerts(payload: List[AlertPayload]) -> Dict[str, Any]:
    _METRICS_COUNTERS["requests_total"] += 1
    alerts = [AlertEvent(**item.dict()) for item in payload]
    clusters = group_alerts(alerts)
    ranked = rank_root_cause_candidates(alerts)
    return {
        "cluster_count": len(clusters),
        "ranked_root_causes": [{"service": s, "confidence": c} for s, c in ranked],
    }


@app.post("/analyze/incident")
def analyze_incident(request: IncidentRequest) -> Dict[str, Any]:
    _METRICS_COUNTERS["requests_total"] += 1
    _METRICS_COUNTERS["incidents_analyzed"] += 1
    alerts = [AlertEvent(**item.dict()) for item in request.alerts]
    metric_points = [MetricPoint(**item.dict()) for item in (request.metrics or [])]
    report = build_incident_report(request.incident_id, alerts, metric_points)
    return report.to_dict()
