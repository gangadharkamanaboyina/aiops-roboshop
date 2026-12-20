from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List


@dataclass
class MetricPoint:
    service: str
    metric: str
    timestamp: str
    value: float


@dataclass
class AlertEvent:
    name: str
    service: str
    severity: str
    timestamp: str
    message: str = ""
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class AnomalyResult:
    service: str
    metric: str
    timestamp: str
    value: float
    baseline_mean: float
    z_score: float
    method: str
    severity: str
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class IncidentReport:
    incident_id: str
    suspected_root_cause: str
    confidence: float
    affected_services: List[str]
    blast_radius: List[str]
    evidence: List[str]
    recommendations: List[str]
    auto_remediation_allowed: bool = False
    summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
