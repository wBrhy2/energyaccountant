"""Period reconciliation against recorder statistics.

Pure core: consumes hourly buckets from a recorder statistics query and
reports coverage, shares and gaps. Missing statistics stay missing; they are
never converted to zero energy.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class StatBucket:
    start: float
    end: float
    change_wh: float | None
    reset: bool = False


@dataclass(frozen=True)
class SeriesInput:
    profile_id: str | None
    name: str
    entity_id: str | None
    buckets: tuple[StatBucket, ...] = field(default_factory=tuple)


def _iso(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, UTC).isoformat()


def cumulative_deltas(samples: Iterable[tuple[float, float]]) -> list[tuple[float, float, float, bool]]:
    """Convert cumulative meter samples into (start, end, delta, reset) tuples.

    A decrease is treated as a cumulative reset: consumption restarts from the
    new reading so the period never reports negative energy.
    """
    ordered = sorted(samples, key=lambda item: item[0])
    result: list[tuple[float, float, float, bool]] = []
    for previous, current in zip(ordered, ordered[1:], strict=False):
        prev_ts, prev_value = previous
        curr_ts, curr_value = current
        if curr_value >= prev_value:
            delta = curr_value - prev_value
            reset = False
        else:
            delta = max(curr_value, 0.0)
            reset = True
        result.append((prev_ts, curr_ts, delta, reset))
    return result


def buckets_from_statistics_rows(
    rows: Iterable[Mapping[str, Any]],
    factor: float = 1.0,
) -> list[StatBucket]:
    """Convert recorder statistics rows to buckets in Wh.

    Prefers the recorder's ``change`` column. When it is absent, falls back to
    the cumulative ``state`` column and handles decreases as resets.
    """
    ordered = sorted(rows, key=lambda row: float(row.get("start", 0.0)))
    buckets: list[StatBucket] = []
    previous_state: float | None = None
    previous_last_reset: float | None = None
    for row in ordered:
        start = float(row.get("start", 0.0))
        end = float(row.get("end", start))
        change = row.get("change")
        state = row.get("state")
        last_reset = row.get("last_reset")
        reset = False
        change_wh: float | None = None
        if isinstance(last_reset, (int, float)) and previous_last_reset is not None:
            reset = float(last_reset) != previous_last_reset
        if isinstance(last_reset, (int, float)):
            previous_last_reset = float(last_reset)

        if change is not None:
            change_wh = float(change) * factor
            if change_wh < 0:
                reset = True
                change_wh = 0.0
        elif isinstance(state, (int, float)):
            if previous_state is None:
                change_wh = None
            elif float(state) >= previous_state:
                change_wh = (float(state) - previous_state) * factor
            else:
                change_wh = max(float(state), 0.0) * factor
                reset = True
        else:
            change_wh = None

        if isinstance(state, (int, float)):
            previous_state = float(state)
        buckets.append(StatBucket(start=start, end=end, change_wh=change_wh, reset=reset))
    return buckets


def _series_report(
    series: SeriesInput,
    timeline: list[tuple[float, float]],
    period_start: float,
    period_end: float,
) -> dict[str, Any]:
    by_start = {bucket.start: bucket for bucket in series.buckets}
    total = 0.0
    has_value = False
    covered = 0.0
    gaps: list[dict[str, str]] = []
    resets = 0

    if timeline:
        for bucket_start, bucket_end in timeline:
            bucket = by_start.get(bucket_start)
            if bucket is None or bucket.change_wh is None:
                gaps.append({"start": _iso(bucket_start), "end": _iso(bucket_end)})
                continue
            total += bucket.change_wh
            has_value = True
            covered += max(0.0, bucket_end - bucket_start)
            if bucket.reset:
                resets += 1
    else:
        for bucket in series.buckets:
            if bucket.change_wh is None:
                continue
            total += bucket.change_wh
            has_value = True
            covered += max(0.0, bucket.end - bucket.start)
            if bucket.reset:
                resets += 1
        if period_end > period_start and not has_value:
            gaps.append({"start": _iso(period_start), "end": _iso(period_end)})

    period_seconds = max(0.0, period_end - period_start)
    coverage_ratio = (covered / period_seconds) if period_seconds > 0 else 0.0
    if period_seconds > 0 and covered >= period_seconds:
        coverage_ratio = 1.0
    missing = series.entity_id is None or not has_value or covered + 1e-6 < period_seconds
    return {
        "profile_id": series.profile_id,
        "name": series.name,
        "entity_id": series.entity_id,
        "total_wh": total if has_value else None,
        "total_kwh": (total / 1000.0) if has_value else None,
        "covered_seconds": covered,
        "coverage_ratio": coverage_ratio,
        "gaps": gaps,
        "resets": resets,
        "missing_statistics": missing,
    }


def reconcile_period(
    *,
    period_start: float,
    period_end: float,
    reference: SeriesInput,
    profiles: list[SeriesInput],
) -> dict[str, Any]:
    """Compare reference energy against profile energy over a period."""
    all_series = [reference, *profiles]
    starts: set[float] = set()
    ends: dict[float, float] = {}
    for series in all_series:
        for bucket in series.buckets:
            if period_start <= bucket.start < period_end:
                starts.add(bucket.start)
                ends[bucket.start] = min(bucket.end, period_end)
    timeline = [(start, ends[start]) for start in sorted(starts)]

    reference_report = _series_report(reference, timeline, period_start, period_end)
    profile_reports = [
        _series_report(series, timeline, period_start, period_end) for series in profiles
    ]

    defined_profiles = [report for report in profile_reports if report["total_wh"] is not None]
    modeled_total_wh = sum(report["total_wh"] for report in defined_profiles) if defined_profiles else None
    modeled_complete = bool(profile_reports) and len(defined_profiles) == len(profile_reports) and all(
        not report["missing_statistics"] for report in profile_reports
    )
    reference_total_wh = reference_report["total_wh"]

    for report in profile_reports:
        if reference_total_wh is not None and reference_total_wh > 0 and report["total_wh"] is not None:
            report["share_of_reference"] = report["total_wh"] / reference_total_wh
        else:
            report["share_of_reference"] = None
        if modeled_total_wh is not None and modeled_total_wh > 0 and report["total_wh"] is not None:
            report["share_of_modeled"] = report["total_wh"] / modeled_total_wh
        else:
            report["share_of_modeled"] = None

    residual_wh = (
        reference_total_wh - modeled_total_wh
        if reference_total_wh is not None and modeled_total_wh is not None
        else None
    )
    missing_statistics: list[dict[str, Any]] = []
    if reference_report["missing_statistics"]:
        missing_statistics.append(
            {
                "kind": "reference",
                "profile_id": None,
                "name": reference.name,
                "entity_id": reference.entity_id,
            }
        )
    for report in profile_reports:
        if report["missing_statistics"]:
            missing_statistics.append(
                {
                    "kind": "profile",
                    "profile_id": report["profile_id"],
                    "name": report["name"],
                    "entity_id": report["entity_id"],
                }
            )

    complete = (
        not reference_report["missing_statistics"]
        and modeled_complete
        and not missing_statistics
    )
    return {
        "period_start": _iso(period_start),
        "period_end": _iso(period_end),
        "bucket_count": len(timeline),
        "complete": complete,
        "reference": reference_report,
        "profiles": profile_reports,
        "modeled_total_wh": modeled_total_wh,
        "modeled_total_kwh": (modeled_total_wh / 1000.0) if modeled_total_wh is not None else None,
        "modeled_complete": modeled_complete,
        "residual_wh": residual_wh,
        "residual_kwh": (residual_wh / 1000.0) if residual_wh is not None else None,
        "missing_statistics": missing_statistics,
    }
