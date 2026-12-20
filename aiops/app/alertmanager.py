"""Pure-stdlib converter from Alertmanager webhook payloads to AIOps AlertEvents."""

import hashlib
from typing import Any, Dict, List, Tuple

from .models import AlertEvent


def parse_alertmanager_payload(payload: Dict[str, Any]) -> Tuple[str, List[AlertEvent]]:
    """Extract an incident ID and firing AlertEvents from an Alertmanager webhook payload."""
    group_key = str(payload.get("groupKey") or "alertmanager-webhook")
    digest = hashlib.sha256(group_key.encode("utf-8")).hexdigest()[:8].upper()
    incident_id = f"AM-{digest}"

    events: List[AlertEvent] = []
    for raw in payload.get("alerts") or []:
        if not isinstance(raw, dict):
            continue
        if raw.get("status", "firing") != "firing":
            continue
        labels = raw.get("labels") if isinstance(raw.get("labels"), dict) else {}
        annotations = raw.get("annotations") if isinstance(raw.get("annotations"), dict) else {}

        service = str(labels.get("service") or labels.get("job") or "unknown")
        name = str(labels.get("alertname") or "UnknownAlert")
        severity = str(labels.get("severity") or "warning")
        timestamp = str(raw.get("startsAt") or "")
        message = str(annotations.get("summary") or annotations.get("description") or "")

        events.append(
            AlertEvent(
                name=name,
                service=service,
                severity=severity,
                timestamp=timestamp,
                message=message,
                labels={str(k): str(v) for k, v in labels.items()},
            )
        )
    return incident_id, events
