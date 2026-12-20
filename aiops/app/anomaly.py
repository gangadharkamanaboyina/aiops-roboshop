import math
import statistics
from collections import defaultdict
from typing import Dict, List, Tuple

from .models import AnomalyResult, MetricPoint


def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * pct
    low = math.floor(pos)
    high = math.ceil(pos)
    if low == high:
        return sorted_vals[int(pos)]
    return sorted_vals[low] + (sorted_vals[high] - sorted_vals[low]) * (pos - low)


def detect_anomalies(
    points: List[MetricPoint],
    z_threshold: float = 2.5,
    iqr_multiplier: float = 1.5,
    min_points: int = 5,
) -> List[AnomalyResult]:
    """Detect anomalies per (service, metric) series using Z-score and IQR bounds."""
    grouped: Dict[Tuple[str, str], List[MetricPoint]] = defaultdict(list)
    for point in points:
        grouped[(point.service, point.metric)].append(point)

    results: List[AnomalyResult] = []
    for (service, metric), series in grouped.items():
        if len(series) < min_points:
            continue

        values = [p.value for p in series]
        mean = statistics.fmean(values)
        stdev = statistics.pstdev(values)

        sorted_vals = sorted(values)
        q1 = _percentile(sorted_vals, 0.25)
        q3 = _percentile(sorted_vals, 0.75)
        iqr = q3 - q1
        upper_iqr = q3 + iqr_multiplier * iqr
        lower_iqr = q1 - iqr_multiplier * iqr

        for point in series:
            z = 0.0 if stdev == 0 else (point.value - mean) / stdev
            abs_z = abs(z)
            is_z_outlier = abs_z >= z_threshold
            is_iqr_outlier = iqr > 0 and (point.value > upper_iqr or point.value < lower_iqr)

            if not (is_z_outlier or is_iqr_outlier):
                continue

            if is_z_outlier and is_iqr_outlier:
                method = "zscore+iqr"
            elif is_z_outlier:
                method = "zscore"
            else:
                method = "iqr"

            severity = "critical" if abs_z >= (z_threshold + 1.0) else "warning"
            reason = (
                "{service} {metric} at {ts} was {val:.2f} "
                "(mean={mean:.2f}, z={z:.2f}, method={method})"
            ).format(
                service=service,
                metric=metric,
                ts=point.timestamp,
                val=point.value,
                mean=mean,
                z=z,
                method=method,
            )
            results.append(
                AnomalyResult(
                    service=service,
                    metric=metric,
                    timestamp=point.timestamp,
                    value=point.value,
                    baseline_mean=round(mean, 4),
                    z_score=round(z, 4),
                    method=method,
                    severity=severity,
                    reason=reason,
                )
            )

    return results
