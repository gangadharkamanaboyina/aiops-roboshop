from typing import Dict, List, Set, Tuple

from .dependencies import get_downstream_impact, get_upstream_dependencies
from .models import AlertEvent

SEVERITY_WEIGHT = {"critical": 3, "warning": 2, "info": 1}


def rank_root_cause_candidates(alerts: List[AlertEvent]) -> List[Tuple[str, float]]:
    """Rank services by likelihood of being the root cause of correlated alerts.

    A service scores higher when:
    - it emits higher-severity alerts,
    - other alerting services depend on it (upstream root cause),
    - it has no alerting upstream dependency of its own.
    """
    if not alerts:
        return []

    alerting_services: Set[str] = {a.service for a in alerts}
    scores: Dict[str, float] = {svc: 0.0 for svc in alerting_services}

    for alert in alerts:
        scores[alert.service] += SEVERITY_WEIGHT.get(alert.severity.lower(), 1)

    for svc in alerting_services:
        downstream = set(get_downstream_impact(svc)) & alerting_services
        upstream = set(get_upstream_dependencies(svc)) & alerting_services
        # Reward services that explain other alerting services.
        scores[svc] += 2.5 * len(downstream)
        # Slightly penalize services whose own upstream dependency is already alerting.
        if upstream:
            scores[svc] -= 1.0 * len(upstream)

    total_positive = sum(max(v, 0.1) for v in scores.values())
    ranked = sorted(
        [(svc, round(max(val, 0.1) / total_positive, 3)) for svc, val in scores.items()],
        key=lambda item: item[1],
        reverse=True,
    )
    return ranked


def group_alerts(alerts: List[AlertEvent]) -> List[List[AlertEvent]]:
    """Group alerts that share a dependency relationship into incident clusters."""
    if not alerts:
        return []

    clusters: List[List[AlertEvent]] = []
    for alert in alerts:
        related = set(get_upstream_dependencies(alert.service)) | set(
            get_downstream_impact(alert.service)
        )
        related.add(alert.service)

        placed = False
        for cluster in clusters:
            cluster_services = {item.service for item in cluster}
            if cluster_services & related:
                cluster.append(alert)
                placed = True
                break
        if not placed:
            clusters.append([alert])

    return clusters
