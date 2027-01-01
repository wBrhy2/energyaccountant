"""Evaluation plans, recording summaries and suggested readings.

Pure core for the Evaluate device mode. Runtime code supplies power samples,
steady phase windows and transition times. This module builds reports and
suggested profile changes that the user must approve.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from .categories import category_public
from .rating import normalize_rating
from .schema import canonical_cell_key, cell_readings, make_cell
from .signal_analysis import (
    CycleStats,
    PowerPoint,
    WindowStats,
    detect_cycles,
    detect_steps,
    measure_transition,
    segment_stages,
    window_stats,
)
from .units import to_float

PLAN_KIND_STEP = "step"
PLAN_KIND_GUIDED = "guided"
PLAN_KIND_OBSERVE = "observe"

_OFF_WORDS = ("off", "standby", "idle", "sleep", "power_off", "standby_mode")
_ON_WORDS = ("on", "running", "heating", "charging", "high", "true")


def default_power_definition() -> dict[str, Any]:
    """Return the generic on/off device type power block."""
    public = category_public({"id": "on_off_load"})
    if public is None:  # pragma: no cover - library always contains this type
        return {"profile": "on_off", "states": [], "default_plan": "observe", "test_plans": []}
    power: dict[str, Any] = dict(public["power"])
    return power


def list_plans(power_definition: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """Return test plans for a device type power block."""
    source = power_definition if isinstance(power_definition, Mapping) else default_power_definition()
    plans = source.get("test_plans")
    if not isinstance(plans, list):
        return []
    result: list[dict[str, Any]] = []
    for plan in plans:
        if isinstance(plan, Mapping):
            result.append(copy.deepcopy(dict(plan)))
    return result


def select_plan(
    power_definition: Mapping[str, Any] | None,
    plan_id: str | None = None,
) -> dict[str, Any]:
    """Select one plan by ID or the device type default."""
    source = power_definition if isinstance(power_definition, Mapping) else default_power_definition()
    plans = list_plans(source)
    wanted = plan_id or source.get("default_plan")
    for plan in plans:
        if plan.get("id") == wanted:
            return plan
    if plans:
        return plans[0]
    return {
        "id": "observe",
        "label": "Watch normal use",
        "kind": PLAN_KIND_OBSERVE,
        "automated": False,
        "description": "Record power without changing the device.",
        "duration_s": 600,
    }


def fallback_guided_plan(
    power_definition: Mapping[str, Any] | None,
    plan: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a guided plan when an automatic plan cannot run."""
    plans = list_plans(power_definition)
    wanted_levels = None
    if isinstance(plan, Mapping) and plan.get("levels"):
        wanted_levels = list(plan["levels"])
    for candidate in plans:
        if candidate.get("kind") == PLAN_KIND_GUIDED:
            if wanted_levels:
                steps = candidate.get("steps") or []
                if steps and all(
                    isinstance(step, Mapping) and step.get("state") in ("off", "on") for step in steps
                ):
                    return copy.deepcopy(candidate)
            return copy.deepcopy(candidate)
    return {
        "id": "guided_steps",
        "label": "Guided manual steps",
        "kind": PLAN_KIND_GUIDED,
        "automated": False,
        "description": "Follow prompts to switch the device off and on.",
        "steps": [
            {"id": "off", "label": "Off", "prompt": "Turn the device off.", "state": "off", "record_s": 15},
            {"id": "on", "label": "On", "prompt": "Turn the device on.", "state": "on", "record_s": 30},
        ],
    }


def _state_lookup(power_definition: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(power_definition, Mapping):
        return []
    states = power_definition.get("states")
    if not isinstance(states, list):
        return []
    return [dict(item) for item in states if isinstance(item, Mapping)]


def _match_state(
    power_definition: Mapping[str, Any] | None,
    reference: Any,
) -> dict[str, Any] | None:
    states = _state_lookup(power_definition)
    if reference in (None, ""):
        return None
    text = str(reference).strip().lower()
    for state in states:
        if str(state.get("id") or "").lower() == text:
            return state
        if str(state.get("label") or "").lower() == text:
            return state
    if text in _OFF_WORDS:
        for state in states:
            roles = [str(role).lower() for role in state.get("roles") or []]
            if "off" in roles or "standby" in roles:
                return state
    if text in _ON_WORDS:
        for state in states:
            roles = [str(role).lower() for role in state.get("roles") or []]
            if "on" in roles:
                return state
    return None


def state_metadata(
    power_definition: Mapping[str, Any] | None,
    reference: Any,
) -> dict[str, Any]:
    state = _match_state(power_definition, reference)
    if state is None:
        return {"id": str(reference), "label": str(reference), "roles": [], "levels": []}
    return {
        "id": str(state.get("id") or reference),
        "label": str(state.get("label") or state.get("id") or reference),
        "roles": list(state.get("roles") or []),
        "levels": list(state.get("levels") or []),
    }


def _overlaps(events: Sequence[float], start: float, end: float) -> bool:
    return any(start <= value <= end for value in events)


def _safe_other_events(values: Sequence[Any]) -> list[float]:
    result: list[float] = []
    for value in values:
        try:
            result.append(float(value))
        except (TypeError, ValueError):
            continue
    return result


def _confidence(observations: int, spread_w: float | None, watts: float | None) -> str:
    if watts is None or observations <= 0:
        return "none"
    if spread_w is None:
        return "low"
    relative = spread_w / max(abs(watts), 1.0)
    if observations >= 3 and relative <= 0.15:
        return "high"
    if observations >= 2 and relative <= 0.3:
        return "medium"
    return "low"


def _aggregate_phase_states(
    phases: Sequence[Mapping[str, Any]],
    samples: Sequence[PowerPoint],
    power_definition: Mapping[str, Any] | None,
    other_events: Sequence[float],
) -> tuple[list[dict[str, Any]], list[str]]:
    grouped: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []
    for phase in phases:
        phase_id = str(phase.get("id") or phase.get("label") or "state")
        label = str(phase.get("label") or phase_id)
        reference = phase.get("state_id") or phase_id
        meta = state_metadata(power_definition, reference)
        start = to_float(phase.get("start"))
        end = to_float(phase.get("end"))
        if start is None or end is None:
            continue
        stats: WindowStats = window_stats(samples, start, end)
        rejected_reason: str | None = None
        if not stats.available:
            rejected_reason = "missing_power"
        elif _overlaps(other_events, start, end):
            rejected_reason = "concurrent_change"
        elif stats.spread_w is not None and stats.average_w is not None:
            limit = max(10.0, abs(stats.average_w) * 0.35)
            if stats.spread_w > limit:
                rejected_reason = "unstable"
        bucket = grouped.setdefault(
            meta["id"],
            {
                "id": meta["id"],
                "label": meta["label"] or label,
                "roles": list(meta["roles"]),
                "axis_levels": list(meta["levels"]),
                "observations": [],
                "rejected": 0,
            },
        )
        if rejected_reason is not None:
            bucket["rejected"] += 1
            warnings.append(f"{label}: {rejected_reason.replace('_', ' ')}")
            continue
        if stats.average_w is None:
            bucket["rejected"] += 1
            continue
        bucket["observations"].append(
            {
                "start": start,
                "end": end,
                "duration_s": max(0.0, end - start),
                "watts": stats.average_w,
                "median_w": stats.median_w,
                "min_w": stats.min_w,
                "max_w": stats.max_w,
                "spread_w": stats.spread_w,
                "samples": stats.sample_count,
            }
        )

    states: list[dict[str, Any]] = []
    for bucket in grouped.values():
        observations = bucket["observations"]
        if not observations:
            states.append(
                {
                    "id": bucket["id"],
                    "label": bucket["label"],
                    "roles": bucket["roles"],
                    "axis_levels": bucket["axis_levels"],
                    "watts": None,
                    "readings": [],
                    "observations": [],
                    "usable": False,
                    "confidence": "none",
                    "rejected": bucket["rejected"],
                }
            )
            continue
        total_duration = sum(item["duration_s"] for item in observations) or float(len(observations))
        watts = sum(item["watts"] * item["duration_s"] for item in observations) / total_duration
        spreads = [item["spread_w"] for item in observations if item["spread_w"] is not None]
        spread = max(spreads) if spreads else None
        readings = [round(item["watts"], 3) for item in observations]
        states.append(
            {
                "id": bucket["id"],
                "label": bucket["label"],
                "roles": bucket["roles"],
                "axis_levels": bucket["axis_levels"],
                "watts": round(watts, 3),
                "readings": readings,
                "observations": observations,
                "usable": True,
                "confidence": _confidence(len(observations), spread, watts),
                "rejected": bucket["rejected"],
            }
        )
    return states, warnings


def _match_level(axis: Mapping[str, Any], levels: Sequence[Any], state: Mapping[str, Any]) -> Any | None:
    axis_levels = list(axis.get("levels") or [])
    if not axis_levels:
        return None
    kind = axis.get("kind")
    candidates: list[Any] = list(levels)
    candidates.extend([state.get("id")])
    if "on" in [str(role).lower() for role in state.get("roles") or []]:
        candidates.extend(_ON_WORDS)
    if any(str(role).lower() in ("off", "standby") for role in state.get("roles") or []):
        candidates.extend(_OFF_WORDS)
    for candidate in candidates:
        if candidate is None:
            continue
        if kind == "numeric":
            try:
                number = float(candidate)
            except (TypeError, ValueError):
                continue
            for level in axis_levels:
                try:
                    if abs(float(level) - number) < 1e-9:
                        return level
                except (TypeError, ValueError):
                    continue
            continue
        text = str(candidate).strip().lower()
        for level in axis_levels:
            if str(level).strip().lower() == text:
                return level
    return None


def suggest_cells(
    profile: Mapping[str, Any],
    states: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Map measured states to table cells when a single axis matches."""
    if (profile.get("type") or "table") != "table":
        return []
    config = profile.get("config")
    if not isinstance(config, Mapping):
        return []
    axes = config.get("axes")
    if not isinstance(axes, list) or len(axes) != 1:
        return []
    axis = axes[0]
    if not isinstance(axis, Mapping):
        return []
    axis_id = axis.get("id")
    if not isinstance(axis_id, str):
        return []
    suggestions: list[dict[str, Any]] = []
    for state in states:
        if not state.get("usable") or state.get("watts") is None:
            continue
        level = _match_level(axis, state.get("axis_levels") or [], state)
        if level is None:
            continue
        readings = list(state.get("readings") or [])
        if not readings and state.get("watts") is not None:
            readings = [state["watts"]]
        suggestions.append(
            {
                "coordinate": {axis_id: level},
                "watts": state["watts"],
                "readings": readings,
                "state_id": state.get("id"),
                "label": state.get("label"),
                "confidence": state.get("confidence", "low"),
            }
        )
    return suggestions


def _suggested_rating(
    states: Sequence[Mapping[str, Any]],
    stages: Sequence[Mapping[str, Any]],
    surge: Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    watts_values: list[float] = []
    for state in states:
        if state.get("usable") and isinstance(state.get("watts"), (int, float)):
            watts_values.append(float(state["watts"]))
    for stage in stages:
        if isinstance(stage.get("average_w"), (int, float)):
            watts_values.append(float(stage["average_w"]))
    rating: dict[str, Any] = {}
    if watts_values:
        rating["continuous_w"] = round(max(watts_values), 3)
    if isinstance(surge, Mapping):
        peak = surge.get("peak_w")
        duration = surge.get("duration_s")
        if isinstance(peak, (int, float)) and peak > 0:
            rating["surge_w"] = round(float(peak), 3)
            if isinstance(duration, (int, float)) and duration > 0:
                rating["surge_duration_s"] = round(float(duration), 3)
    if not rating:
        return None
    if "surge_w" in rating and "surge_duration_s" not in rating:
        rating["surge_duration_s"] = 1.0
    if "continuous_w" in rating and "surge_w" in rating and rating["surge_w"] < rating["continuous_w"]:
        rating["surge_w"] = rating["continuous_w"]
    return rating


def _apply_whole_home_offset(
    *,
    states: list[dict[str, Any]],
    stages: list[dict[str, Any]],
    transition_reports: list[dict[str, Any]],
    surge_candidates: list[dict[str, Any]],
    power_definition: Mapping[str, Any] | None,
    anchor_w: float | None,
    baseline_total_w: float | None,
) -> tuple[float, float | None, list[str]]:
    """Convert whole-home absolute totals into device watts using an off anchor."""
    warnings: list[str] = []
    reference_total: float | None = None
    for state in states:
        roles = [str(role).lower() for role in state.get("roles") or []]
        if state.get("usable") and state.get("watts") is not None and any(
            role in ("off", "standby") for role in roles
        ):
            reference_total = float(state["watts"])
            break
    if reference_total is None:
        reference_total = baseline_total_w
    if reference_total is None:
        warnings.append("Whole-home power could not be tied to a device off baseline.")
        return 0.0, None, warnings
    if anchor_w is not None:
        anchor = anchor_w
        assumed = False
    else:
        anchor_state = _match_state(power_definition, "off") or _match_state(power_definition, "standby")
        typical = None
        if anchor_state is not None:
            typical = anchor_state.get("typical_w")
        anchor = float(typical) if isinstance(typical, (int, float)) else 0.0
        assumed = True
    offset = anchor - reference_total
    for state in states:
        if not state.get("usable") or not isinstance(state.get("watts"), (int, float)):
            continue
        state["watts"] = round(max(0.0, float(state["watts"]) + offset), 3)
        state["readings"] = [
            round(max(0.0, float(value) + offset), 3)
            for value in state.get("readings") or []
            if isinstance(value, (int, float))
        ]
        for observation in state.get("observations") or []:
            for field in ("watts", "median_w", "min_w", "max_w"):
                value = observation.get(field)
                if isinstance(value, (int, float)):
                    observation[field] = round(max(0.0, float(value) + offset), 3)
    for stage in stages:
        for field in ("average_w", "min_w", "max_w"):
            value = stage.get(field)
            if isinstance(value, (int, float)):
                stage[field] = round(max(0.0, float(value) + offset), 3)
        energy = stage.get("energy_wh")
        if isinstance(energy, (int, float)) and stage.get("duration_s"):
            stage["energy_wh"] = round(float(stage["average_w"]) * float(stage["duration_s"]) / 3600.0, 3)
    for transition in transition_reports:
        for field in ("pre_w", "post_w", "pre_median_w", "post_median_w", "transient_peak_w"):
            value = transition.get(field)
            if isinstance(value, (int, float)):
                transition[field] = round(max(0.0, float(value) + offset), 3)
    for candidate in surge_candidates:
        value = candidate.get("peak_w")
        if isinstance(value, (int, float)):
            candidate["peak_w"] = round(max(0.0, float(value) + offset), 3)
    if assumed:
        warnings.append(
            f"Whole-home measurement. Device off state is assumed to draw {anchor:g} W."
        )
    return offset, anchor, warnings


def summarize_recording(
    *,
    plan: Mapping[str, Any],
    samples: Sequence[PowerPoint],
    profile: Mapping[str, Any],
    power_definition: Mapping[str, Any] | None,
    phases: Sequence[Mapping[str, Any]] = (),
    transitions: Sequence[Mapping[str, Any]] = (),
    other_events: Sequence[float] = (),
    started_at: float | None = None,
    finished_at: float | None = None,
    power_source_kind: str = "device_power",
    anchor_w: float | None = None,
    baseline_total_w: float | None = None,
) -> dict[str, Any]:
    """Build an evaluation report from a recording."""
    ordered = list(samples)
    end_time = finished_at
    if end_time is None and ordered:
        end_time = max(sample.timestamp for sample in ordered)
    other = _safe_other_events(other_events)
    warnings: list[str] = []
    states: list[dict[str, Any]] = []
    stages: list[dict[str, Any]] = []
    cycles: dict[str, Any] | None = None
    transition_reports: list[dict[str, Any]] = []
    surge_candidates: list[dict[str, Any]] = []
    steps: list[dict[str, Any]] = []

    if phases:
        states, phase_warnings = _aggregate_phase_states(
            phases,
            ordered,
            power_definition,
            other,
        )
        warnings.extend(phase_warnings)
        for phase in phases:
            if not phase.get("observe_stages"):
                continue
            start = to_float(phase.get("start"))
            end = to_float(phase.get("end"))
            if start is None or end is None:
                continue
            phase_samples = [sample for sample in ordered if start <= sample.timestamp <= end]
            if phase_samples:
                stage_data = segment_stages(
                    phase_samples,
                    min_stage_s=45.0,
                    min_delta_w=30.0,
                    end_time=end,
                )
                typical_stages = []
                if isinstance(power_definition, Mapping):
                    typical_stages = list(power_definition.get("stages") or [])
                for index, stage in enumerate(stage_data):
                    stage_entry = stage.as_dict()
                    stage_entry["id"] = f"stage_{index + 1}"
                    if index < len(typical_stages) and isinstance(typical_stages[index], Mapping):
                        stage_entry["label"] = typical_stages[index].get("label") or stage_entry["id"]
                    else:
                        stage_entry["label"] = f"Stage {index + 1}"
                    stages.append(stage_entry)

        settle_s = float(plan.get("settle_s") or 3.0)
        for transition in transitions:
            timestamp = to_float(transition.get("timestamp"))
            if timestamp is None:
                continue
            state_id = transition.get("state_id") or transition.get("id") or transition.get("label")
            meta = state_metadata(power_definition, state_id)
            measurement = measure_transition(
                ordered,
                timestamp,
                pre_window_s=float(transition.get("pre_window_s") or 30.0),
                post_window_s=float(transition.get("post_window_s") or 30.0),
                settle_s=float(transition.get("settle_s") or settle_s),
                concurrent_events=other,
            )
            entry = measurement.as_dict()
            entry["state_id"] = meta["id"]
            entry["label"] = meta["label"]
            transition_reports.append(entry)
            if measurement.transient_peak_w is not None and measurement.surge_w is not None:
                surge_candidates.append(
                    {
                        "peak_w": measurement.transient_peak_w,
                        "surge_w": measurement.surge_w,
                        "duration_s": measurement.surge_duration_s,
                        "at": timestamp,
                    }
                )
    else:
        cycle_stats: CycleStats | None = None
        if end_time is not None and ordered and not plan.get("observe_stages"):
            cycle_stats = detect_cycles(
                ordered,
                min_delta_w=15.0,
                min_plateau_s=30.0,
                end_time=end_time,
            )
        if cycle_stats is not None:
            cycles = cycle_stats.as_dict()
            on_meta = state_metadata(power_definition, "on")
            off_meta = state_metadata(power_definition, "off")
            states.append(
                {
                    **on_meta,
                    "axis_levels": on_meta["levels"],
                    "watts": round(cycle_stats.on_w, 3),
                    "readings": [round(cycle_stats.on_w, 3)],
                    "observations": [
                        {
                            "watts": cycle_stats.on_w,
                            "spread_w": None,
                            "duration_s": None,
                        }
                    ],
                    "usable": True,
                    "confidence": cycle_stats.confidence,
                }
            )
            states.append(
                {
                    **off_meta,
                    "axis_levels": off_meta["levels"],
                    "watts": round(cycle_stats.off_w, 3),
                    "readings": [round(cycle_stats.off_w, 3)],
                    "observations": [
                        {
                            "watts": cycle_stats.off_w,
                            "spread_w": None,
                            "duration_s": None,
                        }
                    ],
                    "usable": True,
                    "confidence": cycle_stats.confidence,
                }
            )
        if plan.get("observe_stages") and end_time is not None and ordered:
            stage_data = segment_stages(
                ordered,
                min_stage_s=45.0,
                min_delta_w=30.0,
                end_time=end_time,
            )
            typical_stages = []
            if isinstance(power_definition, Mapping):
                typical_stages = list(power_definition.get("stages") or [])
            for index, stage in enumerate(stage_data):
                stage_entry = stage.as_dict()
                stage_entry["id"] = f"stage_{index + 1}"
                if index < len(typical_stages) and isinstance(typical_stages[index], Mapping):
                    stage_entry["label"] = typical_stages[index].get("label") or stage_entry["id"]
                else:
                    stage_entry["label"] = f"Stage {index + 1}"
                stages.append(stage_entry)
        if not states and stages:
            for stage_item in stages:
                states.append(
                    {
                        "id": stage_item["id"],
                        "label": stage_item.get("label") or stage_item["id"],
                        "roles": ["on"],
                        "axis_levels": [],
                        "watts": round(float(stage_item["average_w"]), 3),
                        "readings": [round(float(stage_item["average_w"]), 3)],
                        "observations": [{"watts": stage_item["average_w"], "spread_w": None}],
                        "usable": True,
                        "confidence": "low",
                    }
                )
        if not states and not stages and ordered:
            summary_start = started_at if started_at is not None else ordered[0].timestamp
            summary_end = end_time if end_time is not None else ordered[-1].timestamp
            summary_stats = window_stats(ordered, summary_start, summary_end)
            if summary_stats.available and summary_stats.average_w is not None:
                warnings.append("No steady states or cycles were found. Recording is summarized as one level.")
        if end_time is not None and ordered:
            steps = [
                step.as_dict()
                for step in detect_steps(
                    ordered,
                    min_delta_w=15.0,
                    min_plateau_s=10.0,
                    end_time=end_time,
                )
            ]

    if power_source_kind == "whole_home":
        _offset, _anchor, offset_warnings = _apply_whole_home_offset(
            states=states,
            stages=stages,
            transition_reports=transition_reports,
            surge_candidates=surge_candidates,
            power_definition=power_definition,
            anchor_w=anchor_w,
            baseline_total_w=baseline_total_w,
        )
        warnings.extend(offset_warnings)

    surge: dict[str, Any] | None = None
    if surge_candidates:
        best = max(surge_candidates, key=lambda item: float(item["peak_w"]))
        surge = {
            "detected": True,
            "peak_w": best["peak_w"],
            "surge_w": best["surge_w"],
            "duration_s": best["duration_s"],
            "samples": len(surge_candidates),
        }
    else:
        surge = {"detected": False, "peak_w": None, "surge_w": None, "duration_s": None, "samples": 0}

    final_start = started_at if started_at is not None else (ordered[0].timestamp if ordered else None)
    final_end = end_time if end_time is not None else (ordered[-1].timestamp if ordered else None)
    overall_stats = (
        window_stats(ordered, final_start, final_end)
        if final_start is not None and final_end is not None
        else None
    )
    usable_states = [state for state in states if state.get("usable")]
    if usable_states:
        confidences = [str(state.get("confidence") or "low") for state in usable_states]
        if all(item == "high" for item in confidences):
            confidence = "high"
        elif any(item == "high" or item == "medium" for item in confidences):
            confidence = "medium"
        else:
            confidence = "low"
    else:
        confidence = "low"
    quality = {
        "power_samples": len(ordered),
        "phases": len(phases),
        "usable_states": len(usable_states),
        "rejected_phases": sum(int(state.get("rejected") or 0) for state in states),
        "other_load_changes": len(other),
        "confidence": confidence,
    }
    suggested_rating = _suggested_rating(states, stages, surge)
    suggestions: list[dict[str, Any]] = []
    for state in usable_states:
        if state.get("watts") is None:
            continue
        suggestions.append(
            {
                "kind": "state",
                "state_id": state.get("id"),
                "label": state.get("label"),
                "watts": state.get("watts"),
                "readings": list(state.get("readings") or []),
                "confidence": state.get("confidence"),
            }
        )
    if suggested_rating:
        suggestions.append({"kind": "rating", "rating": suggested_rating})
    return {
        "plan": copy.deepcopy(dict(plan)),
        "states": states,
        "stages": stages,
        "cycles": cycles,
        "transitions": transition_reports,
        "surge": surge,
        "overall": overall_stats.as_dict() if overall_stats is not None else None,
        "steps": [] if phases else steps,
        "quality": quality,
        "warnings": list(dict.fromkeys(warnings)),
        "suggestions": suggestions,
        "suggested_cells": suggest_cells(profile, states),
        "suggested_rating": suggested_rating,
        "confidence": confidence,
    }


def config_with_cell_suggestions(
    config: Mapping[str, Any],
    report: Mapping[str, Any],
    *,
    replace: bool = False,
) -> dict[str, Any]:
    """Return a copy of a table config with suggested cell readings merged in."""
    updated = copy.deepcopy(dict(config))
    axes = list(updated.get("axes") or [])
    if not axes:
        return updated
    cells = dict(updated.get("cells") or {})
    entries = report.get("suggested_cells") or []
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        coordinate = entry.get("coordinate")
        if not isinstance(coordinate, Mapping):
            continue
        try:
            key = canonical_cell_key(axes, coordinate)
        except ValueError:
            continue
        readings = list(entry.get("readings") or [])
        if not readings and entry.get("watts") is not None:
            readings = [entry["watts"]]
        if not readings:
            continue
        if not replace and key in cells:
            existing = cell_readings(cells[key])
            readings = existing + readings
        try:
            cells[key] = make_cell(readings)
        except ValueError:
            continue
    updated["cells"] = cells
    return updated


def rating_with_suggestions(
    rating: Mapping[str, Any] | None,
    report: Mapping[str, Any],
    *,
    available_voltages: Sequence[float] | None = None,
) -> dict[str, Any] | None:
    """Merge suggested measured limits into a rating without losing nameplate fields."""
    base = dict(rating) if isinstance(rating, Mapping) else {}
    suggested = report.get("suggested_rating")
    if isinstance(suggested, Mapping):
        for field in ("continuous_w", "surge_w", "surge_duration_s"):
            value = suggested.get(field)
            if value is not None:
                base[field] = value
    if not base:
        return None
    try:
        return normalize_rating(base, available_voltages=available_voltages)
    except ValueError:
        return normalize_rating(base)
