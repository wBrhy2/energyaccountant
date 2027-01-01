"""Match whole-home power patterns to device signatures.

Detection is for display only. It never changes recorded energy or saved
readings.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .schema import canonical_cell_key, cell_watts
from .signal_analysis import PowerPoint, detect_cycles, detect_steps
from .units import to_float

_OFF_WORDS = ("off", "standby", "idle", "sleep", "power_off", "standby_mode")
_ON_WORDS = ("on", "running", "heating", "charging", "high", "true")


@dataclass(frozen=True)
class DeviceSignature:
    profile_id: str
    name: str
    profile_kind: str
    on_w: float | None
    off_w: float | None
    surge_w: float | None
    period_s: float | None
    duty: float | None
    basis: str
    tolerance_ratio: float = 0.25

    @property
    def delta_w(self) -> float | None:
        if self.on_w is None:
            return None
        return self.on_w - (self.off_w if self.off_w is not None else 0.0)


def _state_typical(
    power_definition: Mapping[str, Any] | None,
    *,
    role: str,
) -> dict[str, Any] | None:
    if not isinstance(power_definition, Mapping):
        return None
    for raw_state in power_definition.get("states") or []:
        if not isinstance(raw_state, Mapping):
            continue
        roles = [str(role_name).lower() for role_name in raw_state.get("roles") or []]
        if role in roles:
            return dict(raw_state)
    return None


def _synonym_matches(value: str, words: Sequence[str]) -> bool:
    return any(word in value or value in word for word in words)


def _match_axis_level(levels: Sequence[Any], state: Mapping[str, Any], *, role: str) -> Any | None:
    candidates: list[Any] = list(state.get("levels") or [])
    candidates.extend([state.get("id"), state.get("label")])
    if role == "on":
        candidates.extend(_ON_WORDS)
    else:
        candidates.extend(_OFF_WORDS)
    for candidate in candidates:
        if candidate is None:
            continue
        text = str(candidate).strip().lower()
        for level in levels:
            if str(level).strip().lower() == text:
                return level
    for level in levels:
        text = str(level).strip().lower()
        if role == "on" and _synonym_matches(text, _ON_WORDS):
            return level
        if role == "off" and _synonym_matches(text, _OFF_WORDS):
            return level
    return None


def measured_state_power(
    profile: Mapping[str, Any],
    power_definition: Mapping[str, Any] | None,
    *,
    role: str,
) -> float | None:
    if (profile.get("type") or "table") != "table":
        return None
    config = profile.get("config")
    if not isinstance(config, Mapping):
        return None
    axes = config.get("axes")
    cells = config.get("cells")
    if not isinstance(axes, list) or len(axes) != 1 or not isinstance(cells, Mapping):
        return None
    axis = axes[0]
    if not isinstance(axis, Mapping):
        return None
    state = _state_typical(power_definition, role=role)
    if state is None:
        return None
    level = _match_axis_level(list(axis.get("levels") or []), state, role=role)
    if level is None:
        return None
    try:
        key = canonical_cell_key(axes, {str(axis.get("id")): level})
    except ValueError:
        return None
    return cell_watts(cells.get(key))


def build_signature(
    profile: Mapping[str, Any],
    power_definition: Mapping[str, Any] | None,
) -> DeviceSignature | None:
    """Build one device signature from saved readings, type defaults and rating."""
    profile_id = profile.get("id")
    if not isinstance(profile_id, str) or not profile_id:
        return None
    power = power_definition if isinstance(power_definition, Mapping) else {}
    on_state = _state_typical(power, role="on")
    off_state = _state_typical(power, role="off") or _state_typical(power, role="standby")
    on_w = measured_state_power(profile, power, role="on")
    off_w = measured_state_power(profile, power, role="off")
    if off_w is None:
        off_w = measured_state_power(profile, power, role="standby")
    basis = "measured"
    if on_w is None:
        if on_state is not None:
            on_w = to_float(on_state.get("typical_w"))
        if on_w is None:
            rating = profile.get("rating")
            if isinstance(rating, Mapping):
                on_w = to_float(rating.get("continuous_w"))
        basis = "device_type" if on_w is not None else "unknown"
    if off_w is None:
        if off_state is not None:
            off_w = to_float(off_state.get("typical_w"))
        if off_w is None:
            off_w = 0.0
    raw_cycle = power.get("cycle")
    cycle: dict[str, Any] = dict(raw_cycle) if isinstance(raw_cycle, Mapping) else {}
    raw_surge = power.get("surge")
    surge: dict[str, Any] = dict(raw_surge) if isinstance(raw_surge, Mapping) else {}
    period_s = to_float(cycle.get("typical_period_s"))
    duty = to_float(cycle.get("typical_duty"))
    surge_w = to_float(surge.get("typical_w"))
    if on_w is None and period_s is None:
        return None
    return DeviceSignature(
        profile_id=profile_id,
        name=str(profile.get("name") or profile_id),
        profile_kind=str(power.get("profile") or "on_off"),
        on_w=on_w,
        off_w=off_w,
        surge_w=surge_w,
        period_s=period_s,
        duty=duty,
        basis=basis,
    )


def _confidence(base: str, relative_error: float, *, ambiguous: bool = False) -> str:
    if base == "measured" and relative_error <= 0.1 and not ambiguous:
        level = "high"
    elif relative_error <= 0.2 and not ambiguous:
        level = "medium"
    elif relative_error <= 0.3:
        level = "low"
    else:
        level = "low"
    if ambiguous and level == "high":
        level = "medium"
    return level


def _match_cycle(
    signature: DeviceSignature,
    cycle_stats: Mapping[str, Any],
    *,
    samples_start: float | None,
    samples_end: float | None,
) -> dict[str, Any] | None:
    if signature.on_w is None:
        return None
    observed_on = to_float(cycle_stats.get("on_w"))
    observed_off = to_float(cycle_stats.get("off_w"))
    if observed_on is None:
        return None
    expected_delta = max(abs(signature.delta_w or signature.on_w), 1.0)
    error = abs(observed_on - signature.on_w) / max(abs(signature.on_w), 1.0)
    if error > signature.tolerance_ratio:
        return None
    if observed_off is not None and signature.off_w is not None:
        off_error = abs(observed_off - signature.off_w) / max(abs(signature.off_w), 1.0)
        if off_error > 0.5 and abs(observed_off - signature.off_w) > 15.0:
            return None
    period = to_float(cycle_stats.get("period_s"))
    duty = to_float(cycle_stats.get("duty"))
    if signature.period_s is not None and period is not None:
        if period < signature.period_s * 0.25 or period > signature.period_s * 3.0:
            return None
    if signature.duty is not None and duty is not None:
        if abs(duty - signature.duty) > 0.3:
            return None
    relative_error = abs(abs(observed_on - (signature.off_w or 0.0)) - expected_delta) / expected_delta
    confidence = _confidence(signature.basis, relative_error)
    cycle_confidence = str(cycle_stats.get("confidence") or "low")
    if cycle_confidence == "low" and confidence == "high":
        confidence = "medium"
    return {
        "profile_id": signature.profile_id,
        "name": signature.name,
        "kind": "cycle",
        "start": samples_start,
        "end": samples_end,
        "timestamp": samples_start,
        "observed_w": round(observed_on, 3),
        "observed_off_w": round(observed_off, 3) if observed_off is not None else None,
        "observed_delta_w": round(observed_on - (observed_off or 0.0), 3),
        "expected_w": signature.on_w,
        "expected_delta_w": signature.delta_w,
        "period_s": period,
        "expected_period_s": signature.period_s,
        "duty": duty,
        "expected_duty": signature.duty,
        "confidence": confidence,
        "basis": signature.basis,
        "alternatives": [],
    }


def _step_matches(
    signatures: Sequence[DeviceSignature],
    step_delta: float,
) -> list[tuple[DeviceSignature, float, float]]:
    matches: list[tuple[DeviceSignature, float, float]] = []
    magnitude = abs(step_delta)
    for signature in signatures:
        if signature.profile_kind == "cycling_compressor" and signature.period_s is not None:
            continue
        expected_delta = signature.delta_w
        if expected_delta is None or abs(expected_delta) <= 0:
            if signature.on_w is None:
                continue
            expected_delta = signature.on_w
        expected = abs(expected_delta)
        tolerance = max(15.0, expected * signature.tolerance_ratio)
        error = abs(magnitude - expected)
        if error <= tolerance:
            relative = error / max(expected, 1.0)
            matches.append((signature, relative, error))
    matches.sort(key=lambda item: item[1])
    return matches


def detect_activity(
    samples: Sequence[PowerPoint],
    signatures: Sequence[DeviceSignature],
    *,
    started_at: float | None = None,
    finished_at: float | None = None,
    min_delta_w: float = 15.0,
    min_plateau_s: float = 5.0,
) -> list[dict[str, Any]]:
    """Detect steps and cycles in a power trace and match them to devices."""
    ordered = list(samples)
    if not ordered or not signatures:
        return []
    if finished_at is None:
        finished_at = max(sample.timestamp for sample in ordered)
    if started_at is None:
        started_at = min(sample.timestamp for sample in ordered)
    detections: list[dict[str, Any]] = []
    cycle_matched: set[str] = set()
    cycle_stats = detect_cycles(
        ordered,
        min_delta_w=min_delta_w,
        min_plateau_s=max(min_plateau_s, 30.0),
        end_time=finished_at,
    )
    if cycle_stats is not None:
        cycle_dict = cycle_stats.as_dict()
        candidates: list[dict[str, Any]] = []
        for signature in signatures:
            if signature.period_s is None:
                continue
            match = _match_cycle(
                signature,
                cycle_dict,
                samples_start=started_at,
                samples_end=finished_at,
            )
            if match is not None:
                candidates.append(match)
        candidates.sort(key=lambda item: item["confidence"] != "high")
        if candidates:
            best = candidates[0]
            best["alternatives"] = [
                {"profile_id": item["profile_id"], "name": item["name"]} for item in candidates[1:]
            ]
            detections.append(best)
            cycle_matched.add(str(best["profile_id"]))

    remaining = [signature for signature in signatures if signature.profile_id not in cycle_matched]
    steps = detect_steps(
        ordered,
        min_delta_w=min_delta_w,
        min_plateau_s=min_plateau_s,
        end_time=finished_at,
    )
    for step in steps:
        matches = _step_matches(remaining, step.delta_w)
        if not matches:
            continue
        signature, relative, _error = matches[0]
        ambiguous = len(matches) > 1 and matches[1][1] <= max(relative * 1.25, relative + 0.05)
        direction = "on" if step.delta_w > 0 else "off"
        if signature.delta_w is not None and signature.delta_w < 0:
            direction = "off" if step.delta_w > 0 else "on"
        confidence = _confidence(signature.basis, relative, ambiguous=ambiguous)
        detections.append(
            {
                "profile_id": signature.profile_id,
                "name": signature.name,
                "kind": "step",
                "state": direction,
                "start": step.timestamp,
                "end": None,
                "timestamp": step.timestamp,
                "observed_w": round(step.after_w, 3),
                "observed_before_w": round(step.before_w, 3),
                "observed_delta_w": round(step.delta_w, 3),
                "expected_w": signature.on_w if direction == "on" else signature.off_w,
                "expected_delta_w": signature.delta_w,
                "confidence": confidence,
                "basis": signature.basis,
                "ambiguous": ambiguous,
                "alternatives": [
                    {"profile_id": item[0].profile_id, "name": item[0].name}
                    for item in matches[1:3]
                ],
            }
        )
    detections.sort(key=lambda item: (item.get("start") or item.get("timestamp") or 0.0))
    return detections
