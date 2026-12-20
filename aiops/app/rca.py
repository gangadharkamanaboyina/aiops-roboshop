import os
from typing import Dict, List, Optional

from .anomaly import detect_anomalies
from .correlator import rank_root_cause_candidates
from .dependencies import get_downstream_impact
from .models import AlertEvent, AnomalyResult, IncidentReport, MetricPoint

SERVICE_CHECKS: Dict[str, List[str]] = {
    "mongodb": [
        "Verify MongoDB readiness with mongosh ping.",
        "Check container/pod memory limits and /data/db disk usage.",
    ],
    "redis": [
        "Verify Redis ping responds with PONG.",
        "Check memory eviction policy and network connectivity.",
    ],
    "mysql": [
        "Verify mysqladmin ping succeeds and cities database is reachable.",
        "Check shipping JDBC credentials and connection pool saturation.",
    ],
    "rabbitmq": [
        "Verify rabbitmq-diagnostics -q ping succeeds.",
        "Check queue depth and AMQP_USER/AMQP_PASS configuration.",
    ],
    "catalogue": ["Inspect catalogue logs and MongoDB connectivity."],
    "user": ["Inspect user logs alongside MongoDB and Redis reachability."],
    "cart": ["Inspect cart logs alongside Redis and catalogue latency."],
    "shipping": ["Inspect shipping logs for JDBC timeouts or MySQL errors."],
    "payment": ["Inspect payment uWSGI logs and RabbitMQ connectivity."],
    "frontend": ["Inspect Nginx error logs and upstream DNS resolution."],
}


def build_incident_report(
    incident_id: str,
    alerts: List[AlertEvent],
    metrics: Optional[List[MetricPoint]] = None,
) -> IncidentReport:
    """Create an evidence-based incident report with human-approved-only remediation."""
    anomalies: List[AnomalyResult] = detect_anomalies(metrics or [])
    ranked = rank_root_cause_candidates(alerts)

    if ranked:
        suspected, confidence = ranked[0]
    elif anomalies:
        critical = sorted(anomalies, key=lambda a: abs(a.z_score), reverse=True)
        suspected = critical[0].service
        confidence = 0.6
    else:
        return IncidentReport(
            incident_id=incident_id,
            suspected_root_cause="unknown",
            confidence=0.0,
            affected_services=[],
            blast_radius=[],
            evidence=["No alerts or metric anomalies detected."],
            recommendations=["Continue monitoring; no action required."],
            auto_remediation_allowed=False,
            summary="No active incident detected.",
        )

    affected = sorted({a.service for a in alerts} | {m.service for m in anomalies})
    blast_radius = get_downstream_impact(suspected)

    evidence: List[str] = []
    for alert in alerts:
        detail = alert.message or alert.name
        evidence.append("Alert [{sev}] on {svc}: {detail}".format(
            sev=alert.severity, svc=alert.service, detail=detail
        ))
    for anomaly in anomalies:
        evidence.append("Anomaly [{sev}] {reason}".format(
            sev=anomaly.severity, reason=anomaly.reason
        ))

    recommendations = list(SERVICE_CHECKS.get(suspected, [
        "Inspect logs and recent deployments for {svc}.".format(svc=suspected)
    ]))
    recommendations.append(
        "Human approval required before restarting, scaling, or rolling back workloads."
    )

    llm_enabled = os.getenv("AIOPS_ENABLE_LLM", "false").lower() == "true"
    mode_note = " (LLM enrichment configured)" if llm_enabled else " (deterministic evidence mode)"
    summary = (
        "Incident {iid}: suspected root cause is '{svc}' (confidence {conf:.0%}), "
        "affecting {n_aff} service(s) with potential blast radius {blast}.{note}"
    ).format(
        iid=incident_id,
        svc=suspected,
        conf=confidence,
        n_aff=len(affected),
        blast=", ".join(blast_radius) if blast_radius else "none",
        note=mode_note,
    )

    return IncidentReport(
        incident_id=incident_id,
        suspected_root_cause=suspected,
        confidence=confidence,
        affected_services=affected,
        blast_radius=blast_radius,
        evidence=evidence,
        recommendations=recommendations,
        auto_remediation_allowed=False,
        summary=summary,
    )
