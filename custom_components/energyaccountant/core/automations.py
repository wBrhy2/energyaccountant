"""Energy-saving automation proposals and verified savings ledgers.

Pure core: proposal detection, Home Assistant automation config generation and
per-automation savings accounting. No Home Assistant imports.
"""

from __future__ import annotations

import copy
import hashlib
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import Any

from .schema import canonical_cell_key, cell_watts

AUTOMATION_ID_PREFIX = "energyaccountant_"
AUTOMATION_ALIAS_PREFIX = "[EnergyAccountant] "
STANDBY_KIND = "standby_cutoff"
STANDBY_TRIGGER_MINUTES = 10
MIN_STANDBY_W = 1.0

OFFISH_LEVELS = ("off", "standby", "idle", "sleep", "standby_mode", "power_off")
CONTROLLABLE_SERVICES = {
    "switch": "switch.turn_off",
    "input_boolean": "input_boolean.turn_off",
    "light": "light.turn_off",
    "fan": "fan.turn_off",
}

PROPOSAL_PROPOSED = "proposed"
PROPOSAL_DISMISSED = "dismissed"
PROPOSAL_APPROVED = "approved"

AUTOMATION_PENDING = "pending_add"
AUTOMATION_ACTIVE = "active"
AUTOMATION_PAUSED = "paused"

SAVINGS_DAY_LIMIT = 400


def _as_dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}


def _now_iso(now: datetime) -> str:
    return now.isoformat()


def _automation_id(profile_id: str, kind: str, axis_id: str, level: str) -> str:
    digest = hashlib.sha1(
        f"{profile_id}|{kind}|{axis_id}|{level}".encode(), usedforsecurity=False
    ).hexdigest()[:12]
    return f"{AUTOMATION_ID_PREFIX}{digest}"


def _single_categorical_axis(config: Mapping[str, Any]) -> dict[str, Any] | None:
    axes = config.get("axes")
    if not isinstance(axes, list) or len(axes) != 1:
        return None
    axis = axes[0]
    if not isinstance(axis, Mapping) or axis.get("kind") != "categorical":
        return None
    if not isinstance(axis.get("levels"), list) or not axis.get("levels"):
        return None
    return dict(axis)


def _find_off_level(axis: Mapping[str, Any], cells: Mapping[str, Any]) -> tuple[str, float] | None:
    best: tuple[str, float] | None = None
    for raw_level in axis.get("levels") or []:
        level = str(raw_level)
        if level.strip().lower() not in OFFISH_LEVELS:
            continue
        key = canonical_cell_key([dict(axis)], {str(axis.get("id")): level})
        watts = cell_watts(cells.get(key))
        if watts is None or watts < MIN_STANDBY_W:
            continue
        if best is None or watts > best[1]:
            best = (level, float(watts))
    return best


def detect_suggestions(
    profiles: Mapping[str, Mapping[str, Any]],
    *,
    existing_proposals: list[dict[str, Any]] | None = None,
    existing_automations: Mapping[str, Mapping[str, Any]] | None = None,
    now: datetime,
) -> list[dict[str, Any]]:
    """Return new automation proposals for table profiles.

    Current detector: a single categorical input with an off/standby level that
    still draws measurable power, plus a controllable linked target entity
    separate from the state source. Switching that target off after the device
    has been idle for ten minutes removes the standby draw without interfering
    with active use.
    """
    known = {str(item.get("id")): item for item in existing_proposals or [] if isinstance(item, Mapping)}
    active_ids = set(existing_automations or {})
    timestamp = _now_iso(now)
    proposals: list[dict[str, Any]] = []

    for profile_id, profile in profiles.items():
        if not isinstance(profile, Mapping) or not profile.get("enabled", True):
            continue
        if (profile.get("type") or "table") != "table":
            continue
        config = profile.get("config")
        if not isinstance(config, Mapping):
            continue
        organization = _as_dict(profile.get("organization"))
        target_entity = organization.get("target_entity")
        if not isinstance(target_entity, str) or not target_entity.strip():
            continue
        target_entity = target_entity.strip()
        domain = target_entity.split(".", 1)[0]
        service = CONTROLLABLE_SERVICES.get(domain)
        if service is None:
            continue
        axis = _single_categorical_axis(config)
        if axis is None:
            continue
        source_entity = str(axis.get("source_entity") or "").strip()
        if not source_entity or source_entity == target_entity:
            continue
        cells = config.get("cells")
        if not isinstance(cells, Mapping):
            continue
        found = _find_off_level(axis, cells)
        if found is None:
            continue
        level, watts = found
        axis_id = str(axis.get("id"))
        proposal_id = _automation_id(str(profile_id), STANDBY_KIND, axis_id, level)
        automation_id = proposal_id
        if automation_id in active_ids:
            continue
        if proposal_id in known and known[proposal_id].get("status") == PROPOSAL_DISMISSED:
            continue
        name = str(profile.get("name") or profile_id)
        config_payload = build_standby_automation_config(
            automation_id=automation_id,
            profile_name=name,
            source_entity=source_entity,
            target_entity=target_entity,
            level=level,
            service=service,
        )
        proposal = {
            "id": proposal_id,
            "kind": STANDBY_KIND,
            "profile_id": str(profile_id),
            "profile_name": name,
            "status": PROPOSAL_PROPOSED,
            "created_at": timestamp,
            "title": f"Cut standby power for {name}",
            "summary": (
                f"{name} reports {level} yet still draws about {watts:.1f} W. "
                f"Turn {target_entity} off after it stays {level} for "
                f"{STANDBY_TRIGGER_MINUTES} minutes."
            ),
            "evidence": {
                "baseline_w": watts,
                "axis_id": axis_id,
                "axis_label": axis.get("label") or axis_id,
                "level": level,
                "source_entity": source_entity,
                "target_entity": target_entity,
                "trigger_minutes": STANDBY_TRIGGER_MINUTES,
            },
            "trigger": {
                "entity_id": source_entity,
                "to": level,
                "for_minutes": STANDBY_TRIGGER_MINUTES,
            },
            "condition": {
                "kind": "target_on",
                "entity_id": target_entity,
            },
            "action": {
                "kind": "switch_off",
                "entity_id": target_entity,
                "service": service,
            },
            "baseline": {
                "kind": "constant_power",
                "power_w": watts,
                "condition": {
                    "kind": "profile_state",
                    "profile_id": str(profile_id),
                    "axis_id": axis_id,
                    "states": [level.lower()],
                },
            },
            "automation_id": automation_id,
            "config": config_payload,
        }
        proposals.append(proposal)
    return proposals


def build_standby_automation_config(
    *,
    automation_id: str,
    profile_name: str,
    source_entity: str,
    target_entity: str,
    level: str,
    service: str,
) -> dict[str, Any]:
    """Home Assistant automation body accepted by the config API."""
    return {
        "id": automation_id,
        "alias": f"{AUTOMATION_ALIAS_PREFIX}Cut standby power for {profile_name}",
        "description": (
            "Suggested by EnergyAccountant. Turns the linked power switch off after "
            f"{source_entity} stays {level}, removing measured standby draw."
        ),
        "mode": "single",
        "trigger": [
            {
                "platform": "state",
                "entity_id": source_entity,
                "to": level,
                "for": {"minutes": STANDBY_TRIGGER_MINUTES},
            }
        ],
        "condition": [
            {
                "condition": "state",
                "entity_id": target_entity,
                "state": "on",
            }
        ],
        "action": [
            {
                "service": service,
                "target": {"entity_id": target_entity},
            }
        ],
    }


def merge_proposals(
    existing: list[dict[str, Any]],
    detected: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Merge newly detected proposals into the stored proposal list."""
    by_id = {str(item.get("id")): copy.deepcopy(item) for item in existing if isinstance(item, Mapping)}
    new_items: list[dict[str, Any]] = []
    for proposal in detected:
        proposal_id = str(proposal.get("id"))
        if proposal_id in by_id:
            continue
        record = copy.deepcopy(proposal)
        by_id[proposal_id] = record
        new_items.append(record)
    return list(by_id.values()), new_items


def new_automation_record(
    proposal: Mapping[str, Any],
    *,
    now: datetime,
    currency: str | None = None,
) -> dict[str, Any]:
    return {
        "id": str(proposal.get("automation_id") or proposal.get("id")),
        "proposal_id": str(proposal.get("id")),
        "kind": str(proposal.get("kind")),
        "path_id": proposal.get("path_id"),
        "savings_model": (proposal.get("path") or {}).get("savings_model")
        if isinstance(proposal.get("path"), Mapping)
        else None,
        "roles": copy.deepcopy(proposal.get("roles")),
        "options": copy.deepcopy(proposal.get("options")),
        "profile_id": str(proposal.get("profile_id") or ""),
        "profile_name": str(proposal.get("profile_name") or ""),
        "name": str(proposal.get("title") or ""),
        "status": AUTOMATION_PENDING,
        "created_at": _now_iso(now),
        "accepted_at": None,
        "automation_id": str(proposal.get("automation_id") or proposal.get("id")),
        "automation_config": copy.deepcopy(proposal.get("config")),
        "trigger": copy.deepcopy(proposal.get("trigger")),
        "condition": copy.deepcopy(proposal.get("condition")),
        "action": copy.deepcopy(proposal.get("action")),
        "baseline": copy.deepcopy(proposal.get("baseline")),
        "currency": currency,
        "ledger": {
            "baseline_wh": 0.0,
            "actual_wh": 0.0,
            "saved_wh": 0.0,
            "saved_cost": 0.0,
            "tracked_seconds": 0.0,
            "samples": 0,
            "started_at": None,
            "last_accrued_at": None,
            "days": {},
        },
    }


def _day_row(ledger: dict[str, Any], day_key: str) -> dict[str, float]:
    days = ledger.setdefault("days", {})
    row = days.get(day_key)
    if not isinstance(row, dict):
        row = {"baseline_wh": 0.0, "actual_wh": 0.0, "saved_wh": 0.0, "saved_cost": 0.0}
        days[day_key] = row
    return row


def accrue_savings(
    record: dict[str, Any],
    *,
    now_local: datetime,
    dt_seconds: float,
    baseline_w: float,
    actual_w: float = 0.0,
    rate: float | None = None,
) -> None:
    """Accrue one interval into a record's savings ledger in place."""
    if dt_seconds <= 0:
        return
    ledger = record.setdefault("ledger", {})
    baseline_wh = max(0.0, float(baseline_w)) * dt_seconds / 3600.0
    actual_wh = max(0.0, float(actual_w)) * dt_seconds / 3600.0
    saved_wh = baseline_wh - actual_wh
    saved_cost = (saved_wh / 1000.0) * float(rate) if isinstance(rate, (int, float)) else 0.0

    ledger["baseline_wh"] = float(ledger.get("baseline_wh", 0.0)) + baseline_wh
    ledger["actual_wh"] = float(ledger.get("actual_wh", 0.0)) + actual_wh
    ledger["saved_wh"] = float(ledger.get("saved_wh", 0.0)) + saved_wh
    ledger["saved_cost"] = float(ledger.get("saved_cost", 0.0)) + saved_cost
    ledger["tracked_seconds"] = float(ledger.get("tracked_seconds", 0.0)) + dt_seconds
    ledger["samples"] = int(ledger.get("samples", 0)) + 1
    if not ledger.get("started_at"):
        ledger["started_at"] = _now_iso(now_local)
    ledger["last_accrued_at"] = _now_iso(now_local)

    day_key = now_local.date().isoformat()
    row = _day_row(ledger, day_key)
    row["baseline_wh"] = float(row.get("baseline_wh", 0.0)) + baseline_wh
    row["actual_wh"] = float(row.get("actual_wh", 0.0)) + actual_wh
    row["saved_wh"] = float(row.get("saved_wh", 0.0)) + saved_wh
    row["saved_cost"] = float(row.get("saved_cost", 0.0)) + saved_cost

    days = ledger.get("days")
    if isinstance(days, dict) and len(days) > SAVINGS_DAY_LIMIT:
        for key in sorted(days)[: len(days) - SAVINGS_DAY_LIMIT]:
            days.pop(key, None)


def automation_confidence(record: Mapping[str, Any]) -> str:
    ledger = _as_dict(record.get("ledger"))
    days = _as_dict(ledger.get("days"))
    if record.get("status") not in (AUTOMATION_ACTIVE, AUTOMATION_PAUSED):
        return "pending"
    if len(days) >= 7 and float(ledger.get("tracked_seconds", 0.0)) >= 7 * 86400:
        return "verified"
    if days:
        return "estimated"
    return "collecting"


def automation_public(record: Mapping[str, Any], now_local: datetime) -> dict[str, Any]:
    ledger = _as_dict(record.get("ledger"))
    days = _as_dict(ledger.get("days"))
    rolling_cost = 0.0
    rolling_kwh = 0.0
    rolling_days = 0
    cutoff = now_local.date() - timedelta(days=365)
    for day_key, row in days.items():
        if not isinstance(row, Mapping):
            continue
        try:
            day = date.fromisoformat(str(day_key))
        except ValueError:
            continue
        if day < cutoff:
            continue
        rolling_days += 1
        rolling_cost += float(row.get("saved_cost", 0.0))
        rolling_kwh += float(row.get("saved_wh", 0.0)) / 1000.0
    projected_cost = (rolling_cost / rolling_days * 365.0) if rolling_days else None
    projected_kwh = (rolling_kwh / rolling_days * 365.0) if rolling_days else None
    result = copy.deepcopy(dict(record))
    result["confidence"] = automation_confidence(record)
    result["savings"] = {
        "saved_kwh": float(ledger.get("saved_wh", 0.0)) / 1000.0,
        "saved_cost": float(ledger.get("saved_cost", 0.0)),
        "baseline_kwh": float(ledger.get("baseline_wh", 0.0)) / 1000.0,
        "actual_kwh": float(ledger.get("actual_wh", 0.0)) / 1000.0,
        "tracked_seconds": float(ledger.get("tracked_seconds", 0.0)),
        "days": rolling_days,
        "projected_kwh": projected_kwh,
        "projected_cost": projected_cost,
        "currency": record.get("currency"),
    }
    return result


def savings_summary(records: Mapping[str, Mapping[str, Any]], now_local: datetime) -> dict[str, Any]:
    active = 0
    total_kwh = 0.0
    total_cost = 0.0
    projected_cost: float | None = None
    projected_kwh: float | None = None
    projected_rows = 0
    verified = 0
    estimated = 0
    collecting = 0
    for record in records.values():
        if not isinstance(record, Mapping):
            continue
        status = record.get("status")
        if status == AUTOMATION_ACTIVE:
            active += 1
        public = automation_public(record, now_local)
        savings = public["savings"]
        total_kwh += float(savings["saved_kwh"])
        total_cost += float(savings["saved_cost"])
        if savings["projected_cost"] is not None and status in (AUTOMATION_ACTIVE, AUTOMATION_PAUSED):
            projected_cost = (projected_cost or 0.0) + float(savings["projected_cost"])
            projected_kwh = (projected_kwh or 0.0) + float(savings["projected_kwh"] or 0.0)
            projected_rows += 1
        confidence = public["confidence"]
        if confidence == "verified":
            verified += 1
        elif confidence == "estimated":
            estimated += 1
        elif confidence == "collecting":
            collecting += 1
    return {
        "lifetime_saved_kwh": total_kwh,
        "lifetime_saved_cost": total_cost,
        "projected_annual_kwh": projected_kwh if projected_rows else None,
        "projected_annual_cost": projected_cost if projected_rows else None,
        "active_automations": active,
        "confidence": {
            "verified": verified,
            "estimated": estimated,
            "collecting": collecting,
        },
    }


def automation_condition_active(
    record: Mapping[str, Any],
    profiles: Mapping[str, Mapping[str, Any]],
    state_getter: Any,
) -> bool:
    """Evaluate a record's savings baseline condition for the current instant.

    Only switch-off automations with a profile-state baseline are supported.
    The baseline accrues while the profile's modeled state matches the idle
    states that the automation removes, independent of the target switch's
    current position (the switch is normally off while the saving applies).
    """
    action = _as_dict(record.get("action"))
    if action.get("kind") != "switch_off":
        return False
    baseline = _as_dict(record.get("baseline"))
    condition = _as_dict(baseline.get("condition"))
    if condition.get("kind") != "profile_state":
        return False
    profile = profiles.get(str(condition.get("profile_id")))
    if not isinstance(profile, Mapping) or not profile.get("enabled", True):
        return False
    config = _as_dict(profile.get("config"))
    raw_axes = config.get("axes")
    axes: list[Any] = list(raw_axes) if isinstance(raw_axes, list) else []
    axis = next(
        (item for item in axes if isinstance(item, Mapping) and str(item.get("id")) == str(condition.get("axis_id"))),
        None,
    )
    if axis is None:
        return False
    source_entity = str(axis.get("source_entity") or "")
    found = state_getter(source_entity)
    if found is None:
        return False
    raw_state, attributes = found
    attribute = axis.get("attribute")
    if isinstance(attribute, str) and attribute:
        value = (attributes or {}).get(attribute)
    else:
        value = raw_state
    if value is None:
        return False
    current = str(value).strip().lower()
    if current in ("unknown", "unavailable", ""):
        # A device powered through the cut-off switch commonly drops off the
        # network when the automation turns the switch off. While the target
        # switch is off, keep accruing the idle baseline.
        target = str(action.get("entity_id") or "")
        found_target = state_getter(target) if target else None
        return bool(found_target and found_target[0] == "off")
    states = [str(item).strip().lower() for item in condition.get("states") or []]
    return current in states
