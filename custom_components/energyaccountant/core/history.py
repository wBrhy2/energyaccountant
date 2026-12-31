"""History resampling for the table profile trainer.

Data acquisition is deliberately separated from fitting: a history source
(recorder, a test fixture, another integration) produces state, power and
energy samples, and this module turns them into fixed multi-minute training
windows. The fitter consumes only ``TrainingWindow`` objects.
"""

from __future__ import annotations

import bisect
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..const import AXIS_KIND_NUMERIC
from .units import to_float

_MISSING_STATES = ("unknown", "unavailable")


@dataclass(frozen=True)
class StateSample:
    timestamp: float
    value: Any


@dataclass(frozen=True)
class PowerSample:
    timestamp: float
    power_w: float | None


@dataclass(frozen=True)
class EnergySample:
    timestamp: float
    energy_wh: float | None


@dataclass(frozen=True)
class TrainingWindow:
    """One multi-minute window with stable inputs and a measured target power."""

    start: float
    end: float
    power_w: float | None
    axis_values: dict[str, Any]
    elapsed_seconds: float | None = None
    duty: float | None = None

    @property
    def duration_seconds(self) -> float:
        return self.end - self.start


@dataclass(frozen=True)
class HistoryDataset:
    windows: tuple[TrainingWindow, ...]
    diagnostics: dict[str, Any] = field(default_factory=dict)


def _sorted_energy(samples: Sequence[EnergySample]) -> list[EnergySample]:
    return sorted(samples, key=lambda sample: sample.timestamp)


def energy_over_window(samples: Sequence[EnergySample], start: float, end: float) -> float | None:
    """Cumulative energy change in Wh over [start, end], handling resets.

    Returns None when the cumulative meter is missing or unavailable at the
    window boundaries or anywhere inside the window.
    """
    if end <= start or not samples:
        return None
    ordered = _sorted_energy(samples)
    timestamps = [sample.timestamp for sample in ordered]
    index = bisect.bisect_right(timestamps, start) - 1
    if index < 0:
        return None
    base_value = ordered[index].energy_wh
    if base_value is None:
        return None
    previous = base_value
    total = 0.0
    for sample in ordered[index + 1 :]:
        if sample.timestamp > end:
            break
        if sample.timestamp <= start:
            continue
        if sample.energy_wh is None:
            return None
        current = sample.energy_wh
        if current >= previous:
            total += current - previous
        else:
            # Cumulative reset: consumption restarts from the new reading.
            total += max(current, 0.0)
        previous = current
    return total


def average_power_over_window(samples: Sequence[PowerSample], start: float, end: float) -> float | None:
    """Average instantaneous power over [start, end] from a step series."""
    if end <= start or not samples:
        return None
    ordered = sorted(samples, key=lambda sample: sample.timestamp)
    timestamps = [sample.timestamp for sample in ordered]
    index = bisect.bisect_right(timestamps, start) - 1
    if index < 0:
        return None
    current = ordered[index].power_w
    if current is None:
        return None
    cursor = start
    total = 0.0
    for sample in ordered[index + 1 :]:
        if sample.timestamp > end:
            break
        if sample.timestamp <= start:
            continue
        if current is None:
            return None
        duration = sample.timestamp - cursor
        if duration > 0:
            total += current * duration
        current = sample.power_w
        cursor = sample.timestamp
    if current is None:
        return None
    total += current * (end - cursor)
    return total / (end - start)


def _normalize_axis_value(axis: Mapping[str, Any], raw: Any) -> tuple[str, Any]:
    """Return (status, value) where status is ok, missing, or unmatched."""
    if raw is None:
        return "missing", None
    if isinstance(raw, str) and raw.strip().lower() in _MISSING_STATES:
        return "missing", None
    if axis.get("kind") == AXIS_KIND_NUMERIC:
        number = to_float(raw)
        if number is None:
            return "missing", None
        return "ok", number
    if not isinstance(raw, str):
        return "unmatched", None
    levels = axis.get("levels") or []
    if raw not in levels:
        return "unmatched", None
    return "ok", raw


def _change_timestamps(axis: Mapping[str, Any], samples: Sequence[StateSample]) -> list[float]:
    changes: list[float] = []
    previous_ok = False
    previous_value: Any = None
    for sample in samples:
        status, value = _normalize_axis_value(axis, sample.value)
        if status != "ok":
            continue
        if not previous_ok or value != previous_value:
            changes.append(sample.timestamp)
        previous_ok = True
        previous_value = value
    return changes


def build_training_windows(
    axes: Sequence[Mapping[str, Any]],
    *,
    axis_histories: Mapping[str, Sequence[StateSample]],
    start: float,
    end: float,
    window_seconds: float = 300.0,
    reference_energy: Sequence[EnergySample] | None = None,
    reference_power: Sequence[PowerSample] | None = None,
    other_energy: Mapping[str, Sequence[EnergySample]] | None = None,
) -> HistoryDataset:
    """Resample raw histories into fixed windows with stable axis states."""
    if not math.isfinite(window_seconds) or window_seconds <= 0:
        raise ValueError("window_seconds must be a positive finite number")
    if not math.isfinite(start) or not math.isfinite(end) or end <= start:
        raise ValueError("start must be before end")

    requested = int((end - start) // window_seconds)
    partial_tail = (end - start) - requested * window_seconds
    excluded: dict[str, int] = {}

    axis_list = list(axes)
    sorted_axes: dict[str, list[StateSample]] = {}
    change_times: dict[str, list[float]] = {}
    for axis in axis_list:
        axis_id = str(axis["id"])
        samples = sorted(axis_histories.get(axis_id) or (), key=lambda sample: sample.timestamp)
        sorted_axes[axis_id] = samples
        change_times[axis_id] = _change_timestamps(axis, samples)

    windows: list[TrainingWindow] = []
    negative_residuals = 0
    hours = window_seconds / 3600.0

    for index in range(requested):
        window_start = start + index * window_seconds
        window_end = window_start + window_seconds
        axis_values: dict[str, Any] = {}
        exclude_reason: str | None = None
        latest_change: float | None = None

        for axis in axis_list:
            axis_id = str(axis["id"])
            samples = sorted_axes[axis_id]
            if not samples:
                exclude_reason = "missing_input"
                break
            timestamps = [sample.timestamp for sample in samples]
            base_index = bisect.bisect_right(timestamps, window_start) - 1
            if base_index < 0:
                exclude_reason = "missing_input"
                break
            status, value = _normalize_axis_value(axis, samples[base_index].value)
            if status == "missing":
                exclude_reason = "missing_input"
                break
            if status == "unmatched":
                exclude_reason = "unmatched_level"
                break
            changed = False
            for sample in samples[base_index + 1 :]:
                if sample.timestamp >= window_end:
                    break
                if sample.timestamp <= window_start:
                    continue
                sample_status, sample_value = _normalize_axis_value(axis, sample.value)
                if sample_status != "ok" or sample_value != value:
                    changed = True
                    break
            if changed:
                exclude_reason = "input_changed"
                break
            axis_values[axis_id] = value
            changes = change_times[axis_id]
            change_index = bisect.bisect_right(changes, window_start) - 1
            if change_index >= 0:
                change_ts = changes[change_index]
                if latest_change is None or change_ts > latest_change:
                    latest_change = change_ts

        if exclude_reason is not None:
            excluded[exclude_reason] = excluded.get(exclude_reason, 0) + 1
            continue

        reference_wh: float | None = None
        if reference_energy is not None:
            reference_wh = energy_over_window(reference_energy, window_start, window_end)
        elif reference_power is not None:
            average = average_power_over_window(reference_power, window_start, window_end)
            reference_wh = average * hours if average is not None else None
        if reference_wh is None:
            excluded["reference_missing"] = excluded.get("reference_missing", 0) + 1
            continue

        other_sum = 0.0
        other_ok = True
        for series in (other_energy or {}).values():
            value_wh = energy_over_window(series, window_start, window_end)
            if value_wh is None:
                other_ok = False
                break
            other_sum += value_wh
        if not other_ok:
            excluded["other_load_missing"] = excluded.get("other_load_missing", 0) + 1
            continue

        power_w = (reference_wh - other_sum) / hours
        if power_w < 0:
            negative_residuals += 1
        elapsed = (window_start - latest_change) if latest_change is not None else None
        windows.append(
            TrainingWindow(
                start=window_start,
                end=window_end,
                power_w=power_w,
                axis_values=axis_values,
                elapsed_seconds=elapsed,
                duty=None,
            )
        )

    diagnostics = {
        "start": start,
        "end": end,
        "window_seconds": window_seconds,
        "requested_windows": requested,
        "valid_windows": len(windows),
        "excluded_windows": excluded,
        "negative_residual_windows": negative_residuals,
        "partial_tail_seconds": partial_tail,
        "reference_source": (
            "energy" if reference_energy is not None else ("power" if reference_power is not None else "none")
        ),
    }
    return HistoryDataset(windows=tuple(windows), diagnostics=diagnostics)
