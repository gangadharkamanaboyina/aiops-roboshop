import argparse
import json
from typing import List

from .models import AlertEvent, MetricPoint
from .rca import build_incident_report


def run_from_file(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        payload = json.load(fh)

    alerts: List[AlertEvent] = [AlertEvent(**item) for item in payload.get("alerts", [])]
    metrics: List[MetricPoint] = [MetricPoint(**item) for item in payload.get("metrics", [])]
    report = build_incident_report(
        incident_id=payload.get("incident_id", "INC-LOCAL-001"),
        alerts=alerts,
        metrics=metrics,
    )
    return report.to_dict()


def main() -> None:
    parser = argparse.ArgumentParser(description="Intelligent Roboshop AIOps Analyzer CLI")
    parser.add_argument("--sample", required=True, help="Path to JSON telemetry payload")
    args = parser.parse_args()
    result = run_from_file(args.sample)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
