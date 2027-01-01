"""Power-series analysis for automatic learning.

Pure functions over timestamped power samples. They measure steady windows,
transitions, surge, cycles and multi-stage programs without touching Home
Assistant or a profile.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

MISSING_POWER = None

QUALITY_OK = "ok"
QUALITY_MISSING_POWER = "missing_power"
QUALITY_CONCURRENT_CHANGE = "concurrent_change"
QUALITY_UNSTABLE = "unstable"
QUALITY_INSUFFICIENT = "insufficient_data"


@dataclass(frozen=True)
class PowerPoint:
    """One timestamped power reading in watts."""

    timestamp: float
    watts: float | None


@dataclass(frozen=True)
class WindowStats:
    """Statistics for one time window of a step power series."""

    start: float
    end: float
    average_w: float | None
    median_w: float | None
    min_w: float | None
    max_w: float | None
    spread_w: float | None
    sample_count: int
    available: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "average_w": self.average_w,
            "median_w": self.median_w,
            "min_w": self.min_w,
            "max_w": self.max_w,
            "spread_w": self.spread_w,
            "sample_count": self.sample_count,
            "available": self.available,
        }


@dataclass(frozen=True)
class TransitionMeasurement:
    """Measured change around one device state transition."""

    event_time: float
    pre_w: float | None
    post_w: float | None
    delta_w: float | None
    pre_median_w: float | None
    post_median_w: float | None
    transient_peak_w: float | None
    surge_w: float | None
    surge_duration_s: float | None
    quality: str
    reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def usable(self) -> bool:
        return self.quality == QUALITY_OK and self.delta_w is not None

    def as_dict(self) -> dict[str, Any]:
        return {
            "event_time": self.event_time,
            "pre_w": self.pre_w,
            "post_w": self.post_w,
            "delta_w": self.delta_w,
            "pre_median_w": self.pre_median_w,
            "post_median_w": self.post_median_w,
            "transient_peak_w": self.transient_peak_w,
            "surge_w": self.surge_w,
            "surge_duration_s": self.surge_duration_s,
            "quality": self.quality,
            "usable": self.usable,
            "reasons": list(self.reasons),
        }


@dataclass(frozen=True)
class Plateau:
    start: float
    end: float
    watts: float
    duration_s: float
    min_w: float
    max_w: float
    samples: int


@dataclass(frozen=True)
class StepChange:
    timestamp: float
    before_w: float
    after_w: float
    delta_w: float
    before_s: float
    after_s: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "before_w": self.before_w,
            "after_w": self.after_w,
            "delta_w": self.delta_w,
            "before_s": self.before_s,
            "after_s": self.after_s,
        }


@dataclass(frozen=True)
class CycleStats:
    on_w: float
    off_w: float
    duty: float | None
    period_s: float | None
    cycles: int
    confidence: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "on_w": self.on_w,
            "off_w": self.off_w,
            "duty": self.duty,
            "period_s": self.period_s,
            "cycles": self.cycles,
            "confidence": self.confidence,
        }


@dataclass(frozen=True)
class StageSegment:
    start: float
    end: float
    duration_s: float
    average_w: float
    energy_wh: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "duration_s": self.duration_s,
            "average_w": self.average_w,
            "energy_wh": self.energy_wh,
        }


def _median(values: Sequence[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def clean_samples(samples: Iterable[PowerPoint]) -> list[PowerPoint]:
    """Sort samples, drop invalid timestamps and keep the last value per time."""
    by_time: dict[float, float | None] = {}
    for sample in samples:
        timestamp = getattr(sample, "timestamp", None)
        if not isinstance(timestamp, (int, float)) or not math.isfinite(float(timestamp)):
            continue
        watts = getattr(sample, "watts", None)
        if watts is not None:
            if not isinstance(watts, (int, float)) or not math.isfinite(float(watts)):
                watts = None
            else:
                watts = float(watts)
        by_time[float(timestamp)] = watts
    return [PowerPoint(timestamp, by_time[timestamp]) for timestamp in sorted(by_time)]


def _segments(samples: Sequence[PowerPoint]) -> list[list[PowerPoint]]:
    segments: list[list[PowerPoint]] = []
    current: list[PowerPoint] = []
    for sample in samples:
        if sample.watts is None:
            if current:
                segments.append(current)
                current = []
            continue
        current.append(sample)
    if current:
        segments.append(current)
    return segments


def _window_values(
    samples: Sequence[PowerPoint],
    start: float,
    end: float,
) -> tuple[list[float], bool]:
    """Return held values in [start, end] and whether power stayed available."""
    if end <= start:
        return [], False
    held = None
    for sample in samples:
        if sample.timestamp <= start:
            held = sample
        else:
            break
    values: list[float] = []
    if held is not None:
        if held.watts is None:
            return [], False
        values.append(held.watts)
    for sample in samples:
        if sample.timestamp <= start:
            continue
        if sample.timestamp >= end:
            break
        if sample.watts is None:
            return [], False
        values.append(sample.watts)
    return values, bool(values)


def _time_weighted_average(
    samples: Sequence[PowerPoint],
    start: float,
    end: float,
) -> float | None:
    if end <= start:
        return None
    held: PowerPoint | None = None
    for sample in samples:
        if sample.timestamp <= start:
            held = sample
        else:
            break
    if held is not None:
        if held.watts is None:
            return None
        current = held.watts
        cursor = start
        first_ts = start
    else:
        first = None
        for sample in samples:
            if start <= sample.timestamp < end:
                first = sample
                break
        if first is None or first.watts is None:
            return None
        current = first.watts
        cursor = first.timestamp
        first_ts = first.timestamp
    total = 0.0
    for sample in samples:
        if sample.timestamp <= cursor:
            continue
        if sample.timestamp >= end:
            break
        if sample.watts is None:
            return None
        duration = sample.timestamp - cursor
        if duration > 0:
            total += current * duration
        current = sample.watts
        cursor = sample.timestamp
    if current is None:
        return None
    if cursor < end:
        total += current * (end - cursor)
    span = end - first_ts
    if span <= 0:
        return None
    return total / span


def window_stats(
    samples: Sequence[PowerPoint],
    start: float,
    end: float,
) -> WindowStats:
    """Compute statistics over a step power series in [start, end]."""
    ordered = clean_samples(samples)
    if not ordered:
        empty = WindowStats(start, end, None, None, None, None, None, 0, False)
        return empty
    values, available = _window_values(ordered, start, end)
    if not available:
        return WindowStats(start, end, None, None, None, None, None, len(values), False)
    average = _time_weighted_average(ordered, start, end)
    median = _median(values)
    minimum = min(values)
    maximum = max(values)
    return WindowStats(
        start=start,
        end=end,
        average_w=average,
        median_w=median,
        min_w=minimum,
        max_w=maximum,
        spread_w=maximum - minimum,
        sample_count=len(values),
        available=average is not None,
    )


def _time_above(
    samples: Sequence[PowerPoint],
    start: float,
    end: float,
    threshold: float,
) -> float:
    if end <= start:
        return 0.0
    held: PowerPoint | None = None
    for sample in samples:
        if sample.timestamp <= start:
            held = sample
        else:
            break
    if held is not None and held.watts is not None:
        current = held.watts
    else:
        current = None
    cursor = start
    above = 0.0
    for sample in samples:
        if sample.timestamp <= start:
            continue
        if sample.timestamp >= end:
            break
        duration = sample.timestamp - cursor
        if current is not None and current > threshold and duration > 0:
            above += duration
        current = sample.watts
        cursor = sample.timestamp
    duration = end - cursor
    if current is not None and current > threshold and duration > 0:
        above += duration
    return above


def measure_transition(
    samples: Sequence[PowerPoint],
    event_time: float,
    *,
    pre_window_s: float = 30.0,
    post_window_s: float = 30.0,
    settle_s: float = 3.0,
    concurrent_events: Sequence[float] = (),
    max_spread_w: float | None = None,
) -> TransitionMeasurement:
    """Measure steady power before and after one state change."""
    ordered = clean_samples(samples)
    pre_start = event_time - pre_window_s
    pre_end = event_time
    post_start = event_time + max(settle_s, 0.0)
    post_end = post_start + post_window_s

    reasons: list[str] = []
    for other in concurrent_events:
        try:
            value = float(other)
        except (TypeError, ValueError):
            continue
        if abs(value - event_time) <= 1.0:
            continue
        if pre_start <= value <= post_end:
            reasons.append(QUALITY_CONCURRENT_CHANGE)
            break

    pre = window_stats(ordered, pre_start, pre_end)
    post = window_stats(ordered, post_start, post_end)
    if not pre.available or not post.available:
        return TransitionMeasurement(
            event_time=event_time,
            pre_w=pre.average_w,
            post_w=post.average_w,
            delta_w=None,
            pre_median_w=pre.median_w,
            post_median_w=post.median_w,
            transient_peak_w=None,
            surge_w=None,
            surge_duration_s=None,
            quality=QUALITY_MISSING_POWER,
            reasons=tuple(reasons + [QUALITY_MISSING_POWER]),
        )

    assert pre.average_w is not None and post.average_w is not None
    delta = post.average_w - pre.average_w
    spread_limit = max_spread_w
    if spread_limit is None:
        spread_limit = max(10.0, abs(delta) * 0.2)
    if pre.spread_w is not None and pre.spread_w > spread_limit:
        reasons.append(QUALITY_UNSTABLE)
    if post.spread_w is not None and post.spread_w > spread_limit:
        reasons.append(QUALITY_UNSTABLE)

    transient_peak: float | None = None
    surge_w: float | None = None
    surge_duration_s: float | None = None
    transient_end = post_start
    if transient_end > event_time and delta > 0:
        transient = window_stats(ordered, event_time, transient_end)
        if transient.available and transient.max_w is not None:
            transient_peak = transient.max_w
            peak_delta = transient_peak - pre.average_w
            threshold = pre.average_w + max(5.0, peak_delta * 0.5)
            duration = _time_above(ordered, event_time, transient_end, threshold)
            if peak_delta > max(5.0, delta * 0.25) and duration > 0:
                surge_w = peak_delta
                surge_duration_s = duration

    if reasons:
        quality = QUALITY_UNSTABLE if QUALITY_CONCURRENT_CHANGE not in reasons else QUALITY_CONCURRENT_CHANGE
        return TransitionMeasurement(
            event_time=event_time,
            pre_w=pre.average_w,
            post_w=post.average_w,
            delta_w=delta,
            pre_median_w=pre.median_w,
            post_median_w=post.median_w,
            transient_peak_w=transient_peak,
            surge_w=surge_w,
            surge_duration_s=surge_duration_s,
            quality=quality,
            reasons=tuple(dict.fromkeys(reasons)),
        )

    return TransitionMeasurement(
        event_time=event_time,
        pre_w=pre.average_w,
        post_w=post.average_w,
        delta_w=delta,
        pre_median_w=pre.median_w,
        post_median_w=post.median_w,
        transient_peak_w=transient_peak,
        surge_w=surge_w,
        surge_duration_s=surge_duration_s,
        quality=QUALITY_OK,
    )


def _plateaus_from_segment(
    segment: Sequence[PowerPoint],
    *,
    min_delta_w: float,
    end_time: float | None,
) -> list[Plateau]:
    if not segment:
        return []
    raw: list[dict[str, Any]] = []
    current_start = segment[0].timestamp
    current_values = [float(segment[0].watts or 0.0)]
    current_values_all = [float(segment[0].watts or 0.0)]

    def median_current() -> float:
        value = _median(current_values)
        return value if value is not None else current_values[-1]

    for sample in segment[1:]:
        watts = float(sample.watts or 0.0)
        if abs(watts - median_current()) > min_delta_w:
            raw.append(
                {
                    "start": current_start,
                    "end": sample.timestamp,
                    "median": median_current(),
                    "values": current_values_all,
                }
            )
            current_start = sample.timestamp
            current_values = [watts]
            current_values_all = [watts]
        else:
            current_values.append(watts)
            current_values_all.append(watts)
    final_end = end_time if end_time is not None and end_time > current_start else segment[-1].timestamp
    raw.append(
        {
            "start": current_start,
            "end": final_end,
            "median": median_current(),
            "values": current_values_all,
        }
    )
    return [
        Plateau(
            start=float(item["start"]),
            end=float(item["end"]),
            watts=float(item["median"]),
            duration_s=max(0.0, float(item["end"]) - float(item["start"])),
            min_w=min(item["values"]),
            max_w=max(item["values"]),
            samples=len(item["values"]),
        )
        for item in raw
    ]


def segment_plateaus(
    samples: Sequence[PowerPoint],
    *,
    min_delta_w: float = 15.0,
    min_plateau_s: float = 10.0,
    end_time: float | None = None,
) -> list[Plateau]:
    """Split a power series into stable plateaus.

    Short plateaus caused by noise or a surge are discarded. Adjacent kept
    plateaus within ``min_delta_w`` are merged.
    """
    ordered = clean_samples(samples)
    kept: list[Plateau] = []
    for segment in _segments(ordered):
        raw = _plateaus_from_segment(segment, min_delta_w=min_delta_w, end_time=end_time)
        for plateau in raw:
            if plateau.duration_s < min_plateau_s:
                continue
            if kept and abs(kept[-1].watts - plateau.watts) < min_delta_w:
                previous = kept[-1]
                total = previous.duration_s + plateau.duration_s
                weighted = (
                    previous.watts * previous.duration_s + plateau.watts * plateau.duration_s
                ) / total if total > 0 else (previous.watts + plateau.watts) / 2.0
                kept[-1] = Plateau(
                    start=previous.start,
                    end=plateau.end,
                    watts=weighted,
                    duration_s=total,
                    min_w=min(previous.min_w, plateau.min_w),
                    max_w=max(previous.max_w, plateau.max_w),
                    samples=previous.samples + plateau.samples,
                )
            else:
                kept.append(plateau)
    return kept


def detect_steps(
    samples: Sequence[PowerPoint],
    *,
    min_delta_w: float = 15.0,
    min_plateau_s: float = 10.0,
    end_time: float | None = None,
) -> list[StepChange]:
    """Return steady step changes between consecutive plateaus."""
    plateaus = segment_plateaus(
        samples,
        min_delta_w=min_delta_w,
        min_plateau_s=min_plateau_s,
        end_time=end_time,
    )
    steps: list[StepChange] = []
    for previous, current in zip(plateaus, plateaus[1:], strict=False):
        delta = current.watts - previous.watts
        if abs(delta) < min_delta_w:
            continue
        steps.append(
            StepChange(
                timestamp=current.start,
                before_w=previous.watts,
                after_w=current.watts,
                delta_w=delta,
                before_s=previous.duration_s,
                after_s=current.duration_s,
            )
        )
    return steps


def detect_cycles(
    samples: Sequence[PowerPoint],
    *,
    min_delta_w: float = 15.0,
    min_plateau_s: float = 30.0,
    end_time: float | None = None,
) -> CycleStats | None:
    """Estimate on watts, off watts, duty and period for a two-level cycle."""
    plateaus = segment_plateaus(
        samples,
        min_delta_w=min_delta_w,
        min_plateau_s=min_plateau_s,
        end_time=end_time,
    )
    if len(plateaus) < 2:
        return None
    levels = [plateau.watts for plateau in plateaus]
    low = min(levels)
    high = max(levels)
    spread = high - low
    if spread < min_delta_w:
        return None
    midpoint = (low + high) / 2.0
    labels: list[str] = []
    for plateau in plateaus:
        if plateau.watts >= midpoint:
            labels.append("on")
        else:
            labels.append("off")
    # Collapse consecutive plateaus on the same side of the threshold.
    runs: list[dict[str, Any]] = []
    for plateau, label in zip(plateaus, labels, strict=True):
        if runs and runs[-1]["label"] == label:
            runs[-1]["end"] = plateau.end
            runs[-1]["duration_s"] += plateau.duration_s
            runs[-1]["values"].append(plateau.watts)
            runs[-1]["samples"] += plateau.samples
        else:
            runs.append(
                {
                    "label": label,
                    "start": plateau.start,
                    "end": plateau.end,
                    "duration_s": plateau.duration_s,
                    "values": [plateau.watts],
                    "samples": plateau.samples,
                }
            )
    on_runs = [run for run in runs if run["label"] == "on"]
    off_runs = [run for run in runs if run["label"] == "off"]
    if not on_runs:
        return None
    on_values = [value for run in on_runs for value in run["values"]]
    off_values = [value for run in off_runs for value in run["values"]] or [low]
    on_w = _median(on_values)
    off_w = _median(off_values)
    if on_w is None or off_w is None:
        return None

    duty_samples: list[float] = []
    periods: list[float] = []
    for index, run in enumerate(runs):
        if run["label"] != "on":
            continue
        following_off = runs[index + 1] if index + 1 < len(runs) else None
        if following_off is not None and following_off["label"] == "off":
            total = run["duration_s"] + following_off["duration_s"]
            if total > 0:
                duty_samples.append(run["duration_s"] / total)
            next_on = runs[index + 2] if index + 2 < len(runs) else None
            if next_on is not None and next_on["label"] == "on":
                periods.append(next_on["start"] - run["start"])
    duty = _median(duty_samples)
    period = _median(periods)
    cycles = max(0, len(on_runs))
    complete = sum(1 for value in duty_samples if value is not None)
    period_variation = 0.0
    if periods and period:
        period_variation = max(abs(item - period) for item in periods) / period if period > 0 else 0.0
    if complete >= 3 and period is not None and period_variation <= 0.25:
        confidence = "high"
    elif complete >= 2 or cycles >= 2:
        confidence = "medium"
    else:
        confidence = "low"
    return CycleStats(
        on_w=float(on_w),
        off_w=float(off_w),
        duty=duty,
        period_s=period,
        cycles=cycles,
        confidence=confidence,
    )


def segment_stages(
    samples: Sequence[PowerPoint],
    *,
    min_stage_s: float = 60.0,
    min_delta_w: float = 50.0,
    end_time: float | None = None,
) -> list[StageSegment]:
    """Split a programme recording into stable stages."""
    plateaus = segment_plateaus(
        samples,
        min_delta_w=min_delta_w,
        min_plateau_s=min_stage_s,
        end_time=end_time,
    )
    stages: list[StageSegment] = []
    for plateau in plateaus:
        if plateau.duration_s <= 0:
            continue
        average = plateau.watts
        stages.append(
            StageSegment(
                start=plateau.start,
                end=plateau.end,
                duration_s=plateau.duration_s,
                average_w=average,
                energy_wh=average * plateau.duration_s / 3600.0,
            )
        )
    return stages


def summarize_windows(
    samples: Sequence[PowerPoint],
    windows: Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Summarize labelled time windows such as off and running phases."""
    ordered = clean_samples(samples)
    results: list[dict[str, Any]] = []
    for window in windows:
        label = str(window.get("label") or window.get("id") or "state")
        start = float(window.get("start") or 0.0)
        end = float(window.get("end") or 0.0)
        stats = window_stats(ordered, start, end)
        entry = {
            "id": window.get("id") or label,
            "label": label,
            "start": start,
            "end": end,
            "available": stats.available,
            "average_w": stats.average_w,
            "median_w": stats.median_w,
            "min_w": stats.min_w,
            "max_w": stats.max_w,
            "spread_w": stats.spread_w,
            "sample_count": stats.sample_count,
        }
        results.append(entry)
    return results
