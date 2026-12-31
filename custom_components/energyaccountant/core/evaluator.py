"""Table profile evaluation: multilinear interpolation with clamping."""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ..const import AXIS_KIND_CATEGORICAL, AXIS_KIND_NUMERIC
from .schema import canonical_cell_key, cell_watts
from .units import to_float

REASON_MISSING_INPUT = "missing_input"
REASON_INVALID_INPUT = "invalid_input"
REASON_UNMATCHED_LEVEL = "unmatched_level"
REASON_MISSING_CORNER = "missing_corner"

_MISSING_STATES = ("unknown", "unavailable")


@dataclass(frozen=True)
class EvaluationResult:
    """Result of evaluating one table profile against current inputs."""

    power_w: float | None
    reason: str | None = None
    unavailable_axes: tuple[dict[str, Any], ...] = ()
    missing_corners: tuple[dict[str, Any], ...] = ()
    resolved: dict[str, Any] = field(default_factory=dict)

    @property
    def available(self) -> bool:
        return self.power_w is not None

    def as_dict(self) -> dict[str, Any]:
        return {
            "power_w": self.power_w,
            "available": self.available,
            "reason": self.reason,
            "unavailable_axes": list(self.unavailable_axes),
            "missing_corners": list(self.missing_corners),
            "resolved": dict(self.resolved),
        }


def _interpolation_segments(levels: list[float], value: float) -> list[tuple[float, float]]:
    """Return (level, weight) pairs used for one numeric axis."""
    if len(levels) == 1:
        return [(levels[0], 1.0)]
    if value <= levels[0]:
        return [(levels[0], 1.0)]
    if value >= levels[-1]:
        return [(levels[-1], 1.0)]
    for index in range(len(levels) - 1):
        low = levels[index]
        high = levels[index + 1]
        if low <= value <= high:
            if value == low:
                return [(low, 1.0)]
            if value == high:
                return [(high, 1.0)]
            weight = (value - low) / (high - low)
            return [(low, 1.0 - weight), (high, weight)]
    return [(levels[-1], 1.0)]


def _resolve_axis(
    axis: dict[str, Any],
    raw_value: Any,
) -> tuple[list[tuple[Any, float]] | None, Any, dict[str, Any] | None]:
    """Resolve one axis input.

    Returns ``(options, resolved_value, unavailable)`` where options are
    (level, weight) pairs. ``unavailable`` is an issue dict when invalid.
    """
    axis_id = axis["id"]
    if raw_value is None:
        return None, None, {"axis_id": axis_id, "label": axis["label"], "reason": REASON_MISSING_INPUT}
    if isinstance(raw_value, str) and raw_value.strip().lower() in _MISSING_STATES:
        return None, None, {"axis_id": axis_id, "label": axis["label"], "reason": REASON_MISSING_INPUT}

    if axis["kind"] == AXIS_KIND_NUMERIC:
        number = to_float(raw_value)
        if number is None:
            return None, None, {"axis_id": axis_id, "label": axis["label"], "reason": REASON_INVALID_INPUT}
        levels: list[float] = axis["levels"]
        clamped = min(max(number, levels[0]), levels[-1])
        return _interpolation_segments(levels, clamped), clamped, None

    if axis["kind"] == AXIS_KIND_CATEGORICAL:
        if not isinstance(raw_value, str):
            return None, None, {"axis_id": axis_id, "label": axis["label"], "reason": REASON_INVALID_INPUT}
        levels_cat: list[str] = axis["levels"]
        if raw_value not in levels_cat:
            return None, None, {"axis_id": axis_id, "label": axis["label"], "reason": REASON_UNMATCHED_LEVEL}
        return [(raw_value, 1.0)], raw_value, None

    return None, None, {"axis_id": axis_id, "label": axis["label"], "reason": REASON_INVALID_INPUT}


def evaluate(
    axes: list[dict[str, Any]],
    cells: Mapping[str, Any],
    breakdown_axis_id: str | None,
    values: Mapping[str, Any],
) -> EvaluationResult:
    """Evaluate a table profile to electrical power in watts.

    Numeric axes are clamped to their measured range and interpolated
    multilinearly across the containing cell. Categorical axes require an
    exact match. Missing inputs or missing corners make the power unavailable.
    """
    if not axes:
        return EvaluationResult(power_w=None, reason=REASON_MISSING_INPUT)

    options: list[list[tuple[Any, float]]] = []
    resolved: dict[str, Any] = {}
    unavailable: list[dict[str, Any]] = []

    for axis in axes:
        axis_options, axis_resolved, unavailable_axis = _resolve_axis(axis, values.get(axis["id"]))
        if unavailable_axis is not None:
            unavailable.append(unavailable_axis)
            continue
        assert axis_options is not None
        options.append(axis_options)
        resolved[axis["id"]] = axis_resolved

    if unavailable:
        reasons = {issue["reason"] for issue in unavailable}
        if REASON_UNMATCHED_LEVEL in reasons:
            reason = REASON_UNMATCHED_LEVEL
        elif REASON_INVALID_INPUT in reasons:
            reason = REASON_INVALID_INPUT
        else:
            reason = REASON_MISSING_INPUT
        return EvaluationResult(
            power_w=None,
            reason=reason,
            unavailable_axes=tuple(unavailable),
            resolved=resolved,
        )

    total = 0.0
    missing_corners: list[dict[str, Any]] = []
    for combination in itertools.product(*options):
        corner: dict[str, Any] = {}
        weight = 1.0
        for axis, (level, axis_weight) in zip(axes, combination, strict=True):
            corner[axis["id"]] = level
            weight *= axis_weight
        key = canonical_cell_key(axes, corner)
        watts = cell_watts(cells.get(key))
        if watts is None:
            missing_corners.append(corner)
            continue
        total += weight * watts

    if missing_corners:
        return EvaluationResult(
            power_w=None,
            reason=REASON_MISSING_CORNER,
            missing_corners=tuple(missing_corners),
            resolved=resolved,
        )

    return EvaluationResult(power_w=total, reason=None, resolved=resolved)


def breakdown_level_from_result(result: EvaluationResult, breakdown_axis_id: str | None) -> str | None:
    """Return the matched categorical level for the selected breakdown axis."""
    if result.power_w is None or breakdown_axis_id is None:
        return None
    value = result.resolved.get(breakdown_axis_id)
    return value if isinstance(value, str) else None
