"""Inspectable demand estimates for sparse daily retail sales."""

from datetime import date, timedelta
from math import ceil
from statistics import median


def summarize(series: dict[date, int], as_of: date, threshold: int, stock: int) -> dict:
    """Compare four-week windows and estimate the next 28 complete days."""
    if not series:
        return empty_forecast(0)
    days = min(84, (as_of - min(series)).days + 1)
    history = [
        series.get(as_of - timedelta(days=offset), 0)
        for offset in range(days - 1, -1, -1)
    ]
    if days < 56 or sum(units > 0 for units in history[-56:]) < 4:
        return empty_forecast(days)

    previous, recent = sum(history[-56:-28]), sum(history[-28:])
    expected = (7 * recent + 3 * previous + 9) // 10
    trend = round(100 * (recent - previous) / previous, 2) if previous else None

    # Compare active selling days; including zero days would flag routine sparse sales.
    active = [units for units in history if units > 0]
    center = median(active)
    mad = median(abs(units - center) for units in active)
    limit = center + max(3, ceil(3 * 1.4826 * mad))
    anomalies = sum(units > limit for units in history[-28:])
    return {
        "predicted_28d": expected,
        "suggested_units": max(0, expected + threshold - stock),
        "trend_pct": trend,
        "anomaly_days": anomalies,
        "observed_days": days,
    }


def empty_forecast(days: int) -> dict:
    return {
        "predicted_28d": None,
        "suggested_units": None,
        "trend_pct": None,
        "anomaly_days": 0,
        "observed_days": days,
    }
