"""Entity inventory, heuristic candidate ranking and catalog proposals.

Pure core: accepts a normalized snapshot of Home Assistant entities, devices,
areas and floors. No Home Assistant imports. The runtime adapter fills the
snapshot from the state machine and registries.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from .automation_catalog import (
    CATALOG_VERSION,
    CONFIDENCE_LIKELY,
    CONFIDENCE_POSSIBLE,
    CONFIDENCE_REVIEW,
    CONFIDENCE_STRONG,
    KIND_METADATA,
    PATH_SPECS,
    PATHS_BY_ID,
    build_automation_config,
    list_paths,
    stable_automation_id,
)
from .automations import merge_proposals

NAME_TOKEN_RE = re.compile(r"[a-z0-9]+")

PRESENCE_DIRECT = "direct"
PRESENCE_INFERRED = "inferred"

DIRECT_PRESENCE_DOMAINS = ("person", "zone")
OCCUPANCY_DEVICE_CLASSES = ("occupancy", "presence", "motion", "moving")
INFERRED_PROXY_TOKENS = {
    "light": ("light", "lamp", "office", "desk", "room"),
    "computer": ("computer", "desktop", "pc", "laptop", "monitor", "workstation"),
    "media": ("media", "tv", "television", "speaker", "console"),
    "network": ("router", "wifi", "wi-fi", "mesh", "network", "client", "connected"),
    "power": ("power", "plug", "tv", "computer", "monitor"),
    "appliance": ("washer", "dryer", "dishwasher", "appliance"),
}
EXTERIOR_LIGHT_TOKENS = {
    "exterior",
    "outside",
    "outdoor",
    "porch",
    "patio",
    "garage",
    "driveway",
    "garden",
    "yard",
    "deck",
    "balcony",
    "fence",
    "walkway",
    "pathway",
    "carport",
    "shed",
    "lantern",
    "floodlight",
    "front",
    "back",
    "side",
}
FORGOTTEN_LOAD_TOKENS = {
    "heater",
    "space",
    "iron",
    "charger",
    "oven",
    "stove",
    "cooker",
    "soldering",
    "fan",
    "pump",
    "tv",
    "computer",
    "desktop",
    "monitor",
    "dryer",
    "washer",
    "kettle",
    "humidifier",
    "dehumidifier",
}
GLOBAL_ROLES = (
    "price_sensor",
    "surplus_sensor",
    "aggregate_power_sensor",
    "battery_control",
    "event_entity",
)
ROLE_LABELS = {
    "state_source": "State source",
    "power_sensor": "Power sensor",
    "target": "Controlled load",
    "presence": "Presence source",
    "direct_presence": "Direct presence source",
    "inferred_presence": "Inferred activity source",
    "price_sensor": "Electricity price sensor",
    "surplus_sensor": "Solar or export surplus sensor",
    "aggregate_power_sensor": "Whole-home power sensor",
    "humidity_sensor": "Humidity sensor",
    "temperature_sensor": "Water temperature sensor",
    "current_target": "Current limit control",
    "phase_target": "Phase control",
    "battery_control": "Battery control",
    "notify_service": "Notification service",
    "event_entity": "Event entity",
}


def now_iso(now: datetime) -> str:
    return now.isoformat()


def _tokens(text: str | None) -> set[str]:
    return set(NAME_TOKEN_RE.findall(str(text or "").lower()))


def _text(*parts: Any) -> str:
    return " ".join(str(part) for part in parts if part not in (None, ""))


def _as_list(value: Any) -> list[Any]:
    if isinstance(value, (list, tuple, set)):
        return list(value)
    return [] if value is None else [value]


def _unit(entity: Mapping[str, Any]) -> str:
    return str(entity.get("unit") or "").strip()


def _attrs(entity: Mapping[str, Any]) -> Mapping[str, Any]:
    value = entity.get("attributes")
    return value if isinstance(value, Mapping) else {}


def _normalize_entity(entity: Mapping[str, Any]) -> dict[str, Any]:
    item = dict(entity)
    entity_id = str(item.get("entity_id") or "").strip()
    item["entity_id"] = entity_id
    item["domain"] = str(item.get("domain") or entity_id.split(".", 1)[0])
    item["name"] = str(item.get("name") or item.get("original_name") or entity_id)
    item["state"] = str(item.get("state") or "")
    item["attributes"] = dict(item.get("attributes") or {})
    item["unit"] = str(item.get("unit") or _attrs(item).get("unit_of_measurement") or "")
    item["device_class"] = str(item.get("device_class") or _attrs(item).get("device_class") or "")
    item["tokens"] = sorted(_tokens(_text(item.get("name"), item.get("device_name"), item.get("entity_id"))))
    item["labels"] = list(item.get("labels") or [])
    return item


def make_inventory(
    entities: list[Mapping[str, Any]] | Mapping[str, Mapping[str, Any]],
    *,
    devices: Mapping[str, Mapping[str, Any]] | None = None,
    areas: Mapping[str, Mapping[str, Any]] | None = None,
    floors: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a normalized inventory from loose entity snapshots."""
    if isinstance(entities, Mapping):
        raw_entities = list(entities.values())
    else:
        raw_entities = list(entities)
    normalized = {}
    for raw in raw_entities:
        item = _normalize_entity(raw)
        if item["entity_id"]:
            normalized[item["entity_id"]] = item
    return {
        "entities": normalized,
        "devices": {str(key): dict(value) for key, value in (devices or {}).items()},
        "areas": {str(key): dict(value) for key, value in (areas or {}).items()},
        "floors": {str(key): dict(value) for key, value in (floors or {}).items()},
    }


def _entity_list(inventory: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw = inventory.get("entities") or {}
    if isinstance(raw, Mapping):
        return [dict(value) for value in raw.values() if isinstance(value, Mapping)]
    return [dict(value) for value in raw if isinstance(value, Mapping)]


def _anchor_for_entity(entity: Mapping[str, Any], inventory: Mapping[str, Any]) -> dict[str, Any]:
    device_id = str(entity.get("device_id") or "")
    area_id = str(entity.get("area_id") or "")
    floor_id = str(entity.get("floor_id") or "")
    if not area_id and device_id:
        device = (inventory.get("devices") or {}).get(device_id) or {}
        area_id = str(device.get("area_id") or "")
    if not floor_id and area_id:
        area = (inventory.get("areas") or {}).get(area_id) or {}
        floor_id = str(area.get("floor_id") or "")
    return {
        "entity_id": str(entity.get("entity_id") or ""),
        "name": str(entity.get("name") or ""),
        "tokens": _tokens(_text(entity.get("name"), entity.get("device_name"))),
        "device_id": device_id,
        "area_id": area_id,
        "floor_id": floor_id,
        "profile_id": str(entity.get("profile_id") or ""),
    }


def _anchor_for_profile(profile: Mapping[str, Any], inventory: Mapping[str, Any]) -> dict[str, Any]:
    raw_organization = profile.get("organization")
    organization: Mapping[str, Any] = raw_organization if isinstance(raw_organization, Mapping) else {}
    target = str(organization.get("target_entity") or "")
    entity = (inventory.get("entities") or {}).get(target) or {}
    anchor = _anchor_for_entity(entity, inventory) if entity else {}
    return {
        "entity_id": anchor.get("entity_id") or target,
        "name": str(profile.get("name") or anchor.get("name") or ""),
        "tokens": _tokens(_text(profile.get("name"), anchor.get("name"))),
        "device_id": str(organization.get("device_id") or anchor.get("device_id") or ""),
        "area_id": str(organization.get("area_id") or anchor.get("area_id") or ""),
        "floor_id": str(anchor.get("floor_id") or ""),
        "profile_id": str(profile.get("id") or ""),
    }


def _power_unit_ok(entity: Mapping[str, Any]) -> bool:
    unit = _unit(entity).lower()
    return unit in ("w", "kw", "mw") or unit in ("watt", "watts", "kilowatt")


def _is_numeric_state(entity: Mapping[str, Any]) -> bool:
    state = str(entity.get("state") or "").strip().lower()
    if state in ("unknown", "unavailable", ""):
        return True
    try:
        float(state)
        return True
    except ValueError:
        return False


def role_compatible(role: str, entity: Mapping[str, Any], kind: str | None = None) -> bool:
    """Return whether an entity is structurally compatible with a role."""
    domain = str(entity.get("domain") or "")
    device_class = str(entity.get("device_class") or "").lower()
    name_tokens = _tokens(_text(entity.get("name"), entity.get("device_name")))
    if role in ("power_sensor", "aggregate_power_sensor"):
        if domain != "sensor":
            return False
        if device_class == "power" or _power_unit_ok(entity):
            if role == "aggregate_power_sensor" and not (name_tokens & {"home", "house", "total", "whole", "grid", "main"}):
                # Whole-home roles still allow a user-selected non-matching power
                # sensor, but rank lower through the name score.
                pass
            return _is_numeric_state(entity) or True
        return False
    if role == "humidity_sensor":
        if domain != "sensor":
            return False
        return device_class == "humidity" or _unit(entity) == "%" or bool(name_tokens & {"humidity", "humid"})
    if role == "temperature_sensor":
        if domain != "sensor":
            return False
        return device_class in ("temperature", "water_temperature") or _unit(entity).lower() in ("°c", "°f", "c", "f") or bool(name_tokens & {"temperature", "temp"})
    if role == "price_sensor":
        if domain not in ("sensor", "input_number"):
            return False
        return bool(name_tokens & {"price", "rate", "tariff", "cost", "spot", "kwh", "energy"}) or device_class == "monetary" or _unit(entity).lower() in ("$", "€", "£")
    if role == "surplus_sensor":
        if domain != "sensor":
            return False
        if not (device_class == "power" or _power_unit_ok(entity)):
            return False
        return bool(name_tokens & {"export", "surplus", "grid", "solar", "pv", "production", "generation"})
    if role == "presence":
        return presence_kind(entity) is not None
    if role == "direct_presence":
        return presence_kind(entity) == PRESENCE_DIRECT
    if role == "inferred_presence":
        return presence_kind(entity) == PRESENCE_INFERRED
    if role == "notify_service":
        return domain in ("notify", "service")
    if role == "target":
        allowed = set((KIND_METADATA.get(str(kind or "")) or {}).get("target_domains") or ())
        if not kind:
            allowed = {"switch", "input_boolean", "light", "fan", "water_heater", "humidifier"}
        if domain not in allowed:
            # Climate is allowed only for water heater or dehumidifier, and only
            # when the user can see why it is a close call.
            if domain == "climate" and kind in ("water_heater_control", "dehumidifier_control", "off_window", "price_window_run"):
                if not (name_tokens & {"water", "heater", "boiler", "humid", "dehumid", "tank"}):
                    return False
            else:
                return False
        if kind == "water_heater_control":
            if domain == "water_heater":
                return True
            if domain in ("switch", "input_boolean", "number", "select"):
                return bool(name_tokens & {"water", "heater", "boiler", "hot", "tank"})
            return domain == "climate" and bool(name_tokens & {"water", "heater", "boiler", "hot", "tank"})
        if kind == "dehumidifier_control":
            if domain == "humidifier":
                return True
            if domain in ("switch", "fan", "input_boolean", "climate"):
                return bool(name_tokens & {"dehumid", "humid"})
            return False
        if kind in ("pool_pump_schedule", "solar_surplus_run"):
            if domain not in allowed:
                return False
            if kind == "pool_pump_schedule":
                return bool(name_tokens & {"pool", "pump", "filter"}) or domain in ("switch", "input_boolean", "select")
        return True
    if role == "state_source":
        return bool(domain)
    if role == "current_target":
        return domain == "number"
    if role == "phase_target":
        return domain == "select"
    if role == "battery_control":
        return domain in ("select", "number", "switch", "input_boolean")
    if role == "event_entity":
        return domain in ("event", "calendar")
    return bool(domain)


def presence_kind(entity: Mapping[str, Any]) -> str | None:
    """Classify direct vs inferred presence for an entity."""
    domain = str(entity.get("domain") or "")
    device_class = str(entity.get("device_class") or "").lower()
    name_tokens = _tokens(_text(entity.get("name"), entity.get("device_name")))
    platform = str(entity.get("platform") or "")
    if domain == "person":
        return PRESENCE_DIRECT
    if domain == "zone":
        return PRESENCE_DIRECT
    if domain == "binary_sensor" and device_class in OCCUPANCY_DEVICE_CLASSES:
        return PRESENCE_DIRECT
    if domain == "device_tracker":
        if name_tokens & {"phone", "mobile", "person"}:
            return PRESENCE_DIRECT
        return PRESENCE_INFERRED
    if domain in ("light",):
        return PRESENCE_INFERRED
    if domain in ("media_player",):
        return PRESENCE_INFERRED
    if domain == "switch":
        if name_tokens & {"computer", "desktop", "laptop", "pc", "monitor", "office", "tv", "media", "console"}:
            return PRESENCE_INFERRED
    if domain == "sensor" and (entity.get("device_class") or "").lower() == "power":
        if name_tokens & {"computer", "desktop", "laptop", "pc", "monitor", "tv", "media", "appliance"}:
            return PRESENCE_INFERRED
    if domain == "binary_sensor":
        if name_tokens & {"connected", "online", "network", "wifi", "client", "router"}:
            return PRESENCE_INFERRED
        if platform in ("router", "unifi", "netgear", "fritz", "asuswrt") and device_class in ("connectivity", "presence"):
            return PRESENCE_INFERRED
    return None


def proxy_type(entity: Mapping[str, Any]) -> str:
    tokens = _tokens(_text(entity.get("name"), entity.get("device_name"), entity.get("entity_id")))
    if entity.get("domain") == "light":
        return "light"
    for key, words in INFERRED_PROXY_TOKENS.items():
        if tokens & set(words):
            return key
    return "activity"


def _role_label(role: str) -> str:
    return ROLE_LABELS.get(role, role.replace("_", " ").title())


def _location_score(candidate: Mapping[str, Any], anchor: Mapping[str, Any], role: str) -> tuple[float, list[str]]:
    score = 0.0
    reasons: list[str] = []
    c_entity = str(candidate.get("entity_id") or "")
    if c_entity and c_entity == str(anchor.get("entity_id") or ""):
        score += 8.0
        reasons.append("same entity as the anchor")
    c_device = str(candidate.get("device_id") or "")
    a_device = str(anchor.get("device_id") or "")
    if c_device and a_device and c_device == a_device:
        score += 55.0
        reasons.append("same device")
    c_area = str(candidate.get("area_id") or "")
    a_area = str(anchor.get("area_id") or "")
    if c_area and a_area and c_area == a_area:
        score += 35.0
        reasons.append("same area")
    elif role not in GLOBAL_ROLES and c_area and a_area:
        score -= 8.0
        reasons.append("different area")
    c_floor = str(candidate.get("floor_id") or "")
    a_floor = str(anchor.get("floor_id") or "")
    if c_floor and a_floor and c_floor == a_floor and c_area != a_area:
        score += 12.0
        reasons.append("same floor")
    if role in GLOBAL_ROLES and c_area and a_area:
        score += 2.0
        reasons.append("global role, area is not required")
    return score, reasons


def _name_score(candidate: Mapping[str, Any], anchor: Mapping[str, Any], role: str) -> tuple[float, list[str]]:
    anchor_tokens = set(anchor.get("tokens") or [])
    candidate_tokens = set(candidate.get("tokens") or [])
    overlap = anchor_tokens & candidate_tokens
    score = 0.0
    reasons: list[str] = []
    if overlap:
        score += min(24.0, 8.0 * len(overlap))
        reasons.append("name overlap: " + ", ".join(sorted(overlap)))
    text = _text(candidate.get("name"), candidate.get("entity_id")).lower()
    if role == "surplus_sensor" and any(word in text for word in ("export", "surplus")):
        score += 18.0
        reasons.append("name indicates export or surplus")
    if role == "price_sensor" and any(word in text for word in ("price", "rate", "tariff", "spot")):
        score += 18.0
        reasons.append("name indicates a price or tariff sensor")
    if role == "aggregate_power_sensor" and any(word in text for word in ("home", "house", "whole", "total", "main")):
        score += 18.0
        reasons.append("name indicates whole-home power")
    if role == "humidity_sensor" and any(word in text for word in ("humidity", "humid")):
        score += 14.0
        reasons.append("name indicates humidity")
    if role == "temperature_sensor" and any(word in text for word in ("temperature", "temp", "tank")):
        score += 14.0
        reasons.append("name indicates temperature")
    return score, reasons


def _attribute_score(candidate: Mapping[str, Any], role: str) -> tuple[float, list[str]]:
    score = 0.0
    reasons: list[str] = []
    device_class = str(candidate.get("device_class") or "").lower()
    if role in ("power_sensor", "aggregate_power_sensor", "surplus_sensor") and device_class == "power":
        score += 24.0
        reasons.append("power device class")
    if role == "humidity_sensor" and device_class == "humidity":
        score += 24.0
        reasons.append("humidity device class")
    if role == "temperature_sensor" and device_class == "temperature":
        score += 24.0
        reasons.append("temperature device class")
    if role == "price_sensor" and device_class == "monetary":
        score += 16.0
        reasons.append("monetary device class")
    if role == "target" and candidate.get("domain") in ("water_heater", "humidifier"):
        score += 20.0
        reasons.append("native controllable domain")
    if role in ("direct_presence", "presence") and device_class in OCCUPANCY_DEVICE_CLASSES:
        score += 22.0
        reasons.append("occupancy device class")
    return score, reasons


def _confidence(score: float) -> str:
    if score >= 85:
        return CONFIDENCE_STRONG
    if score >= 55:
        return CONFIDENCE_LIKELY
    if score >= 28:
        return CONFIDENCE_POSSIBLE
    return CONFIDENCE_REVIEW


def rank_candidates(
    inventory: Mapping[str, Any],
    role: str,
    anchor: Mapping[str, Any],
    *,
    kind: str | None = None,
    exclude: set[str] | None = None,
    presence_scope: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Return every compatible candidate, ranked with explainable evidence."""
    ranked: list[dict[str, Any]] = []
    for entity in _entity_list(inventory):
        entity_id = str(entity.get("entity_id") or "")
        if not entity_id or entity_id in (exclude or set()):
            continue
        if not role_compatible(role, entity, kind):
            continue
        if presence_scope and presence_kind(entity) != presence_scope:
            continue
        score, reasons = _location_score(entity, anchor, role)
        name_score, name_reasons = _name_score(entity, anchor, role)
        attribute_score, attribute_reasons = _attribute_score(entity, role)
        score += name_score + attribute_score
        reasons.extend(name_reasons)
        reasons.extend(attribute_reasons)
        if role in ("presence", "direct_presence", "inferred_presence"):
            kind_value = presence_kind(entity)
            if kind_value == PRESENCE_DIRECT:
                score += 14.0
                reasons.append("direct presence")
            elif kind_value == PRESENCE_INFERRED:
                score += 4.0
                reasons.append("inferred activity, verify before use")
                ptype = proxy_type(entity)
                reasons.append(f"proxy type: {ptype}")
        if entity.get("state") in ("unavailable", "unknown"):
            score -= 12.0
            reasons.append("currently unavailable or unknown")
        if entity.get("disabled_by") or entity.get("hidden_by"):
            score -= 20.0
            reasons.append("disabled or hidden in Home Assistant")
        ranked.append(
            {
                "entity_id": entity_id,
                "name": str(entity.get("name") or entity_id),
                "domain": str(entity.get("domain") or ""),
                "device_class": str(entity.get("device_class") or ""),
                "unit": str(entity.get("unit") or ""),
                "area_id": entity.get("area_id"),
                "area_name": entity.get("area_name"),
                "floor_id": entity.get("floor_id"),
                "floor_name": entity.get("floor_name"),
                "device_id": entity.get("device_id"),
                "confidence": _confidence(score),
                "score": round(score, 1),
                "reasons": reasons or ["compatible entity"],
                "presence_kind": presence_kind(entity),
                "proxy_type": proxy_type(entity) if presence_kind(entity) == PRESENCE_INFERRED else None,
                "state": entity.get("state"),
            }
        )
    ranked.sort(key=lambda item: (-float(item["score"]), str(item["entity_id"])))
    if limit is not None:
        ranked = ranked[:limit]
    return ranked


def _tokens_any(tokens: set[str], values: tuple[str, ...] | list[str]) -> bool:
    return bool(tokens & set(values))


def classify_load(entity: Mapping[str, Any]) -> str:
    tokens = _tokens(_text(entity.get("name"), entity.get("device_name"), entity.get("entity_id")))
    domain = str(entity.get("domain") or "")
    if domain in ("water_heater",) or (
        _tokens_any(tokens, ("water", "boiler", "tank"))
        and _tokens_any(tokens, ("heater", "heating", "boiler", "tank", "water"))
    ):
        return "water_heater"
    if domain == "humidifier" or "dehumid" in tokens or "dehumidifier" in tokens:
        return "dehumidifier"
    if _tokens_any(tokens, ("pool", "pump", "filter")) and "pool" in tokens:
        return "pool_pump"
    if _tokens_any(tokens, ("ev", "charger", "wallbox", "charge")):
        return "ev_charger"
    if _tokens_any(tokens, ("washer", "washing", "dryer", "dishwasher", "appliance")):
        return "appliance"
    if domain == "light":
        if tokens & EXTERIOR_LIGHT_TOKENS:
            return "exterior_light"
        return "lighting"
    if domain in ("switch", "input_boolean", "fan"):
        return "plug"
    return "generic"


def _is_exterior_light(entity: Mapping[str, Any], inventory: Mapping[str, Any]) -> bool:
    domain = str(entity.get("domain") or "")
    if domain not in ("light", "switch", "input_boolean"):
        return False
    tokens = _tokens(_text(entity.get("name"), entity.get("device_name"), entity.get("entity_id")))
    area = (inventory.get("areas") or {}).get(str(entity.get("area_id") or "")) or {}
    area_tokens = _tokens(area.get("name"))
    if domain == "light":
        return bool(tokens & EXTERIOR_LIGHT_TOKENS or area_tokens & EXTERIOR_LIGHT_TOKENS)
    # A switch or input_boolean must explicitly name a light or lantern. Being
    # in a yard is not enough, otherwise a pool pump looks like exterior lighting.
    light_words = {"light", "lights", "lamp", "lantern", "floodlight", "sconce", "string"}
    return bool(tokens & light_words and (tokens & EXTERIOR_LIGHT_TOKENS or area_tokens & EXTERIOR_LIGHT_TOKENS))


def _target_entities(inventory: Mapping[str, Any], kind: str | None = None) -> list[dict[str, Any]]:
    result = []
    for entity in _entity_list(inventory):
        if entity.get("domain") in ("switch", "input_boolean", "light", "fan", "water_heater", "humidifier", "climate"):
            if role_compatible("target", entity, kind):
                result.append(entity)
    return result


def _candidate_list(
    inventory: Mapping[str, Any],
    role: str,
    anchor: Mapping[str, Any],
    *,
    kind: str | None,
    exclude: set[str] | None = None,
    presence_scope: str | None = None,
    limit: int = 8,
) -> list[dict[str, Any]]:
    return rank_candidates(
        inventory,
        role,
        anchor,
        kind=kind,
        exclude=exclude,
        presence_scope=presence_scope,
        limit=limit,
    )


def _related_to_anchor(item: Mapping[str, Any], anchor: Mapping[str, Any]) -> bool:
    device_id = str(anchor.get("device_id") or "")
    area_id = str(anchor.get("area_id") or "")
    item_device = str(item.get("device_id") or "")
    item_area = str(item.get("area_id") or "")
    if device_id and item_device and device_id == item_device:
        return True
    if area_id and item_area and area_id == item_area:
        return True
    return False


def _local_candidates(
    inventory: Mapping[str, Any],
    role: str,
    anchor: Mapping[str, Any],
    *,
    kind: str | None,
    limit: int = 8,
    presence_scope: str | None = None,
    exclude: set[str] | None = None,
) -> list[dict[str, Any]]:
    candidates = _candidate_list(
        inventory,
        role,
        anchor,
        kind=kind,
        presence_scope=presence_scope,
        limit=max(limit * 4, 20),
    )
    related = [
        item
        for item in candidates
        if _related_to_anchor(item, anchor) and str(item.get("entity_id")) not in (exclude or set())
    ]
    return (related or [])[:limit]


def _selected_ids(candidates: Sequence[Mapping[str, Any]], max_count: int = 1) -> list[str]:
    return [str(item["entity_id"]) for item in candidates[:max_count]]


def _role_payload(
    inventory: Mapping[str, Any],
    role: str,
    anchor: Mapping[str, Any],
    *,
    kind: str,
    multi: bool = False,
    exclude: set[str] | None = None,
    presence_scope: str | None = None,
    limit: int = 8,
    selected: list[str] | None = None,
    local: bool = False,
) -> dict[str, Any]:
    candidates = (
        _local_candidates(
            inventory,
            role,
            anchor,
            kind=kind,
            presence_scope=presence_scope,
            exclude=exclude,
            limit=limit,
        )
        if local
        else _candidate_list(
            inventory,
            role,
            anchor,
            kind=kind,
            exclude=exclude,
            presence_scope=presence_scope,
            limit=limit,
        )
    )
    selected_ids = list(selected) if selected is not None else _selected_ids(candidates, 1)
    for candidate in candidates:
        candidate["selected"] = candidate["entity_id"] in selected_ids
    return {
        "role": role,
        "label": _role_label(role),
        "multi": multi,
        "selected": selected_ids,
        "candidates": candidates,
    }


def _target_candidate_payload(target: Mapping[str, Any], *, selected: bool = True, confidence: str = CONFIDENCE_STRONG, score: float = 100.0, reasons: list[str] | None = None) -> dict[str, Any]:
    return {
        "entity_id": str(target.get("entity_id") or ""),
        "name": str(target.get("name") or target.get("entity_id") or ""),
        "domain": target.get("domain"),
        "device_class": target.get("device_class"),
        "unit": target.get("unit"),
        "area_id": target.get("area_id"),
        "area_name": target.get("area_name"),
        "floor_id": target.get("floor_id"),
        "floor_name": target.get("floor_name"),
        "device_id": target.get("device_id"),
        "confidence": confidence,
        "score": score,
        "reasons": list(reasons or ["selected load anchor"]),
        "selected": selected,
    }


def _role_from_candidates(
    role: str,
    candidates: list[dict[str, Any]],
    *,
    multi: bool = False,
    selected: list[str] | None = None,
) -> dict[str, Any]:
    selected_ids = list(selected) if selected is not None else _selected_ids(candidates, 1)
    for candidate in candidates:
        candidate["selected"] = candidate["entity_id"] in selected_ids
    return {
        "role": role,
        "label": _role_label(role),
        "multi": multi,
        "selected": selected_ids,
        "candidates": candidates,
    }


def _notify_role() -> dict[str, Any]:
    return {
        "role": "notify_service",
        "label": _role_label("notify_service"),
        "multi": False,
        "selected": ["persistent_notification.create"],
        "candidates": [
            {
                "entity_id": "persistent_notification.create",
                "name": "Persistent notification",
                "domain": "service",
                "confidence": CONFIDENCE_LIKELY,
                "score": 80.0,
                "reasons": ["always available fallback", "mobile notify services can be supplied by an LLM mapping"],
                "selected": True,
            }
        ],
    }


def _options_payload(path: Mapping[str, Any]) -> dict[str, Any]:
    options = {}
    for option in path.get("options") or []:
        options[str(option["id"])] = {
            "value": option.get("default"),
            "default": option.get("default"),
            "values": list(option.get("values") or []),
            "type": option.get("type"),
            "unit": option.get("unit"),
            "label": option.get("label"),
        }
    return options


def _binding_values(roles: Mapping[str, Any]) -> dict[str, Any]:
    bindings: dict[str, Any] = {}
    for role, payload in roles.items():
        if not isinstance(payload, Mapping):
            continue
        selected = payload.get("selected") or []
        if payload.get("multi"):
            bindings[str(role)] = list(selected)
        elif isinstance(selected, list):
            bindings[str(role)] = selected[0] if selected else None
        else:
            bindings[str(role)] = selected
    return bindings


def _proposal(
    *,
    path_id: str,
    anchor_id: str,
    anchor: Mapping[str, Any],
    title: str,
    summary: str,
    roles: dict[str, Any],
    options: Mapping[str, Any],
    now: datetime,
    profile_id: str = "",
    profile_name: str = "",
    evidence: Mapping[str, Any] | None = None,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    path = PATHS_BY_ID[path_id]
    bindings = _binding_values(roles)
    options_values = {key: value.get("value") for key, value in options.items()}
    primary_targets = bindings.get("target") if isinstance(bindings.get("target"), list) else []
    if not primary_targets and isinstance(bindings.get("target"), str):
        primary_targets = [bindings["target"]]
    automation_id = stable_automation_id(anchor_id, path_id, primary_targets)
    config = build_automation_config(
        path_id,
        automation_id=automation_id,
        bindings=bindings,
        options=options_values,
        name=title,
    )
    base_evidence = dict(evidence or {})
    base_evidence.setdefault("path_id", path_id)
    base_evidence.setdefault("target_entity", primary_targets[0] if primary_targets else "")
    base_evidence.setdefault("source_entity", "")
    base_evidence.setdefault("baseline_w", 0.0)
    base_evidence.setdefault("level", path["variant"])
    base_evidence.setdefault("trigger_minutes", int(options_values.get("dwell_minutes") or 0))
    return {
        "id": automation_id,
        "kind": path["kind"],
        "catalog_version": CATALOG_VERSION,
        "path_id": path_id,
        "path": {
            "id": path_id,
            "family": path["family"],
            "variant": path["variant"],
            "savings_model": path["savings_model"],
            "safety": list(path.get("safety") or []),
            "helpers": list(path.get("helpers") or []),
        },
        "family": path["family"],
        "profile_id": profile_id,
        "profile_name": profile_name,
        "anchor": dict(anchor),
        "anchor_id": anchor_id,
        "status": "proposed",
        "created_at": now_iso(now),
        "title": title,
        "summary": summary,
        "evidence": base_evidence,
        "roles": roles,
        "options": dict(options),
        "selected_bindings": bindings,
        "automation_id": automation_id,
        "config": config,
        "warnings": list(warnings or []),
    }


def _target_anchor(target: Mapping[str, Any], inventory: Mapping[str, Any]) -> dict[str, Any]:
    anchor = _anchor_for_entity(target, inventory)
    anchor["target_entity_id"] = str(target.get("entity_id") or "")
    return anchor


def _area_anchor(area_id: str, inventory: Mapping[str, Any], name: str = "") -> dict[str, Any]:
    area = (inventory.get("areas") or {}).get(area_id) or {}
    return {
        "entity_id": "",
        "name": name or str(area.get("name") or area_id or "Home"),
        "tokens": _tokens(_text(name, area.get("name"))),
        "device_id": "",
        "area_id": area_id,
        "floor_id": str(area.get("floor_id") or ""),
        "profile_id": "",
    }


def _area_name(area_id: str, inventory: Mapping[str, Any]) -> str:
    area = (inventory.get("areas") or {}).get(area_id) or {}
    return str(area.get("name") or area_id or "")


def _profile_by_target(profiles: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    result = {}
    for profile in profiles.values():
        if not isinstance(profile, Mapping) or not profile.get("enabled", True):
            continue
        raw_organization = profile.get("organization")
        organization: Mapping[str, Any] = raw_organization if isinstance(raw_organization, Mapping) else {}
        target = str(organization.get("target_entity") or "")
        if target:
            result[target] = dict(profile)
    return result


def _existing_ids(existing_proposals: list[dict[str, Any]] | None, existing_automations: Mapping[str, Any] | None) -> tuple[set[str], set[str], set[str]]:
    proposal_ids = set()
    dismissed_ids = set()
    automation_ids = set(existing_automations or {})
    for item in existing_proposals or []:
        if not isinstance(item, Mapping):
            continue
        proposal_ids.add(str(item.get("id")))
        if item.get("status") == "dismissed":
            dismissed_ids.add(str(item.get("id")))
        if item.get("automation_id"):
            automation_ids.add(str(item.get("automation_id")))
    return proposal_ids, dismissed_ids, automation_ids


def detect_catalog_proposals(
    inventory: Mapping[str, Any],
    *,
    profiles: Mapping[str, Mapping[str, Any]] | None = None,
    existing_proposals: list[dict[str, Any]] | None = None,
    existing_automations: Mapping[str, Any] | None = None,
    now: datetime,
) -> list[dict[str, Any]]:
    """Generate catalog proposals from the HA inventory and EA profiles."""
    existing_proposal_ids, dismissed_ids, existing_automation_ids = _existing_ids(existing_proposals, existing_automations)
    proposals: list[dict[str, Any]] = []
    seen: set[str] = set()
    profile_map = _profile_by_target(profiles or {})

    def add(proposal: dict[str, Any]) -> None:
        proposal_id = str(proposal.get("id"))
        if proposal_id in seen or proposal_id in existing_proposal_ids or proposal_id in dismissed_ids:
            return
        if str(proposal.get("automation_id")) in existing_automation_ids:
            return
        seen.add(proposal_id)
        proposals.append(proposal)

    targets = _target_entities(inventory)
    by_area: dict[str, list[dict[str, Any]]] = {}
    for target in targets:
        anchor = _target_anchor(target, inventory)
        area_id = str(anchor.get("area_id") or "")
        by_area.setdefault(area_id, []).append(target)

    # Per-load suggestions.
    for target in targets:
        anchor = _target_anchor(target, inventory)
        target_id = str(target.get("entity_id") or "")
        if not target_id:
            continue
        load_type = classify_load(target)
        profile = profile_map.get(target_id)
        profile_id = str((profile or {}).get("id") or "")
        profile_name = str((profile or {}).get("name") or target.get("name") or target_id)
        base_name = profile_name
        target_candidates = [
            {
                "entity_id": target_id,
                "name": str(target.get("name") or target_id),
                "domain": target.get("domain"),
                "device_class": target.get("device_class"),
                "unit": target.get("unit"),
                "area_id": target.get("area_id"),
                "area_name": target.get("area_name"),
                "floor_id": target.get("floor_id"),
                "floor_name": target.get("floor_name"),
                "device_id": target.get("device_id"),
                "confidence": CONFIDENCE_STRONG,
                "score": 100.0,
                "reasons": ["selected load anchor"],
                "selected": True,
            }
        ]

        # Idle cutoff and appliance cycle notifications use a power sensor.
        power_candidates = _local_candidates(inventory, "power_sensor", anchor, kind="idle_cutoff", limit=8)
        if power_candidates and load_type != "water_heater":
            path_id = "cycle_complete_notify.power_drop" if load_type == "appliance" else "idle_cutoff.power_threshold"
            path = PATHS_BY_ID[path_id]
            roles = {
                "power_sensor": _role_payload(inventory, "power_sensor", anchor, kind=path["kind"], limit=8, local=True),
            }
            if path_id != "cycle_complete_notify.power_drop":
                roles["target"] = {
                    "role": "target",
                    "label": _role_label("target"),
                    "multi": False,
                    "selected": [target_id],
                    "candidates": target_candidates,
                }
                title = f"Cut idle power for {base_name}"
                summary = (
                    f"Turn {target_id} off after its power sensor stays below "
                    f"{path['options'][1]['default']} W for {path['options'][0]['default']} minutes."
                )
            else:
                roles["notify_service"] = {
                    "role": "notify_service",
                    "label": _role_label("notify_service"),
                    "multi": False,
                    "selected": ["persistent_notification.create"],
                    "candidates": [
                        {
                            "entity_id": "persistent_notification.create",
                            "name": "Persistent notification",
                            "domain": "service",
                            "confidence": CONFIDENCE_LIKELY,
                            "score": 80.0,
                            "reasons": ["always available fallback"],
                            "selected": True,
                        }
                    ],
                }
                title = f"Notify when {base_name} finishes"
                summary = f"Send a notification after {target_id} stays below the power threshold."
            options = _options_payload(path)
            state_value = power_candidates[0].get("state")
            baseline_w = float(state_value) if isinstance(state_value, (int, float)) else 0.0
            proposal = _proposal(
                path_id=path_id,
                anchor_id=target_id,
                anchor=anchor,
                title=title,
                summary=summary,
                roles=roles,
                options=options,
                now=now,
                profile_id=profile_id,
                profile_name=profile_name,
                evidence={
                    "source_entity": (roles.get("power_sensor", {}).get("selected") or [""])[0],
                    "target_entity": target_id,
                    "baseline_w": baseline_w,
                    "trigger_minutes": 10,
                    "level": path["variant"],
                },
                warnings=[] if load_type != "appliance" else ["Advisory notification only; no measured savings."],
            )
            add(proposal)

        # Dehumidifier humidity control.
        if load_type == "dehumidifier":
            humidity = _local_candidates(inventory, "humidity_sensor", anchor, kind="dehumidifier_control", limit=8)
            if humidity:
                path_id = "dehumidifier_control.humidity_setpoint"
                path = PATHS_BY_ID[path_id]
                roles = {
                    "humidity_sensor": _role_payload(inventory, "humidity_sensor", anchor, kind="dehumidifier_control", limit=8, local=True),
                    "target": {
                        "role": "target",
                        "label": _role_label("target"),
                        "multi": False,
                        "selected": [target_id],
                        "candidates": target_candidates,
                    },
                }
                proposal = _proposal(
                    path_id=path_id,
                    anchor_id=target_id,
                    anchor=anchor,
                    title=f"Control humidity with {base_name}",
                    summary="Run the dehumidifier above the high humidity bound and stop it below the low bound.",
                    roles=roles,
                    options=_options_payload(path),
                    now=now,
                    profile_id=profile_id,
                    profile_name=profile_name,
                    evidence={"source_entity": humidity[0]["entity_id"], "target_entity": target_id, "level": path["variant"]},
                    warnings=["Verify drainage and humidity bounds before adding."],
                )
                add(proposal)

        # Water heater suggestions.
        if load_type == "water_heater":
            path_id = "water_heater_control.off_window"
            path = PATHS_BY_ID[path_id]
            roles = {
                "target": {
                    "role": "target",
                    "label": _role_label("target"),
                    "multi": False,
                    "selected": [target_id],
                    "candidates": target_candidates,
                },
            }
            temperature = _local_candidates(inventory, "temperature_sensor", anchor, kind="water_heater_control", limit=8)
            if temperature:
                roles["temperature_sensor"] = _role_payload(inventory, "temperature_sensor", anchor, kind="water_heater_control", limit=8, local=True)
            proposal = _proposal(
                path_id=path_id,
                anchor_id=target_id,
                anchor=anchor,
                title=f"Shift water heating for {base_name}",
                summary="Turn the water heater off during the selected window and restore it afterward.",
                roles=roles,
                options=_options_payload(path),
                now=now,
                profile_id=profile_id,
                profile_name=profile_name,
                evidence={"target_entity": target_id, "level": path["variant"]},
                warnings=["Keep a maximum off time and a Legionella cycle in place."],
            )
            add(proposal)

        # Pool pump schedule and solar surplus.
        if load_type == "pool_pump":
            path_id = "pool_pump_schedule.daily_runtime"
            path = PATHS_BY_ID[path_id]
            roles = {
                "target": {
                    "role": "target",
                    "label": _role_label("target"),
                    "multi": False,
                    "selected": [target_id],
                    "candidates": target_candidates,
                },
            }
            proposal = _proposal(
                path_id=path_id,
                anchor_id=target_id,
                anchor=anchor,
                title=f"Schedule pool pump {base_name}",
                summary="Run the pump during a configured daily window.",
                roles=roles,
                options=_options_payload(path),
                now=now,
                profile_id=profile_id,
                profile_name=profile_name,
                evidence={"target_entity": target_id, "level": path["variant"]},
                warnings=["Check minimum daily turnover before reducing run time."],
            )
            add(proposal)

        if load_type in ("pool_pump", "ev_charger"):
            surplus = _candidate_list(inventory, "surplus_sensor", anchor, kind="solar_surplus_run", limit=8)
            if surplus:
                path_id = "ev_charge.solar" if load_type == "ev_charger" else "solar_surplus_run.threshold"
                path = PATHS_BY_ID[path_id]
                roles = {
                    "surplus_sensor": _role_payload(inventory, "surplus_sensor", anchor, kind=path["kind"], limit=8),
                    "target": {
                        "role": "target",
                        "label": _role_label("target"),
                        "multi": False,
                        "selected": [target_id],
                        "candidates": target_candidates,
                    },
                }
                proposal = _proposal(
                    path_id=path_id,
                    anchor_id=target_id,
                    anchor=anchor,
                    title=f"Run {base_name} on solar surplus",
                    summary="Start the load above the surplus threshold and stop it when the surplus fades.",
                    roles=roles,
                    options=_options_payload(path),
                    now=now,
                    profile_id=profile_id,
                    profile_name=profile_name,
                    evidence={"source_entity": surplus[0]["entity_id"], "target_entity": target_id, "level": path["variant"]},
                    warnings=["Verify the export sensor sign convention."],
                )
                add(proposal)

        # Price-based load shifting for high-value loads.
        if load_type in ("water_heater", "ev_charger", "appliance"):
            prices = _candidate_list(inventory, "price_sensor", anchor, kind="price_window_run", limit=8)
            if prices:
                path_id = "water_heater_control.price_window" if load_type == "water_heater" else "price_window_run.below_threshold"
                path = PATHS_BY_ID[path_id]
                roles = {
                    "price_sensor": _role_payload(inventory, "price_sensor", anchor, kind=path["kind"], limit=8),
                    "target": {
                        "role": "target",
                        "label": _role_label("target"),
                        "multi": False,
                        "selected": [target_id],
                        "candidates": target_candidates,
                    },
                }
                proposal = _proposal(
                    path_id=path_id,
                    anchor_id=target_id,
                    anchor=anchor,
                    title=f"Run {base_name} when price is low",
                    summary="Use a price sensor to enable the load below the threshold and stop it above the threshold.",
                    roles=roles,
                    options=_options_payload(path),
                    now=now,
                    profile_id=profile_id,
                    profile_name=profile_name,
                    evidence={"source_entity": prices[0]["entity_id"], "target_entity": target_id, "level": path["variant"]},
                    warnings=["Price thresholds are currency-dependent; review the default."],
                )
                add(proposal)

    # Forgotten-load prompts use logical evidence rather than a plain clock:
    # direct or inferred presence, high power while away, cycle end, or activity
    # stopping. These are advisory notifications; they never cut power.
    home_anchor = {
        "entity_id": "",
        "name": "Home",
        "tokens": _tokens("home house"),
        "device_id": "",
        "area_id": "",
        "floor_id": "",
        "profile_id": "",
    }
    global_direct = _candidate_list(
        inventory,
        "presence",
        home_anchor,
        kind="forgotten_load",
        presence_scope=PRESENCE_DIRECT,
        limit=12,
    )
    global_inferred = _candidate_list(
        inventory,
        "presence",
        home_anchor,
        kind="forgotten_load",
        presence_scope=PRESENCE_INFERRED,
        limit=20,
    )
    for target in targets:
        target_id = str(target.get("entity_id") or "")
        if not target_id:
            continue
        load_type = classify_load(target)
        if load_type in ("exterior_light", "water_heater", "dehumidifier", "pool_pump", "ev_charger"):
            continue
        tokens = _tokens(_text(target.get("name"), target.get("device_name"), target.get("entity_id")))
        risky = bool(tokens & FORGOTTEN_LOAD_TOKENS) or load_type in ("appliance", "plug")
        if not risky:
            continue
        anchor = _target_anchor(target, inventory)
        target_role = _role_from_candidates("target", [_target_candidate_payload(target)])
        profile = profile_map.get(target_id)
        profile_id = str((profile or {}).get("id") or "")
        profile_name = str((profile or {}).get("name") or target.get("name") or target_id)
        base_name = profile_name

        if global_direct:
            power_candidates = _local_candidates(inventory, "power_sensor", anchor, kind="forgotten_load", limit=6)
            if power_candidates:
                path_id = "forgotten_load.high_power_alone_prompt"
                path = PATHS_BY_ID[path_id]
                roles = {
                    "power_sensor": _role_from_candidates("power_sensor", power_candidates),
                    "presence": _role_from_candidates("presence", copy.deepcopy(global_direct)),
                    "target": target_role,
                }
                summary = (
                    "Notify when this load is still on and drawing above the threshold while the selected "
                    "presence source says the area is empty."
                )
            else:
                path_id = "forgotten_load.empty_home_prompt"
                path = PATHS_BY_ID[path_id]
                roles = {
                    "presence": _role_from_candidates("presence", copy.deepcopy(global_direct)),
                    "target": target_role,
                }
                summary = (
                    "Notify when this load is still on and the selected direct presence source says "
                    "the area is empty."
                )
            proposal = _proposal(
                path_id=path_id,
                anchor_id=target_id,
                anchor=anchor,
                title=f"Prompt about {base_name} left on",
                summary=summary,
                roles=roles,
                options=_options_payload(path),
                now=now,
                profile_id=profile_id,
                profile_name=profile_name,
                evidence={
                    "source_entity": (roles.get("presence", {}).get("selected") or [""])[0],
                    "target_entity": target_id,
                    "level": path["variant"],
                },
                warnings=["Prompt only. EnergyAccountant will not turn the load off."],
            )
            add(proposal)
        else:
            inferred_candidates = [
                item for item in copy.deepcopy(global_inferred)
                if str(item.get("entity_id")) != target_id
            ]
            if inferred_candidates:
                path_id = "forgotten_load.no_activity_prompt"
                path = PATHS_BY_ID[path_id]
                roles = {
                    "inferred_presence": _role_from_candidates("inferred_presence", inferred_candidates),
                    "target": target_role,
                }
                proposal = _proposal(
                    path_id=path_id,
                    anchor_id=target_id,
                    anchor=anchor,
                    title=f"Prompt about {base_name} when activity stops",
                    summary=(
                        "Notify when this load is still on and selected activity proxies such as lights, "
                        "computers, media or network clients all go quiet."
                    ),
                    roles=roles,
                    options=_options_payload(path),
                    now=now,
                    profile_id=profile_id,
                    profile_name=profile_name,
                    evidence={
                        "source_entity": (roles.get("inferred_presence", {}).get("selected") or [""])[0],
                        "target_entity": target_id,
                        "level": path["variant"],
                    },
                    warnings=[
                        "Prompt only. Inferred activity can be wrong when a light follows a schedule."
                    ],
                )
                add(proposal)

    # Exterior lights matched by outdoor keywords or outdoor area names.
    exterior_targets = [
        target for target in targets
        if _is_exterior_light(target, inventory)
    ]
    if exterior_targets:
        path_id = "exterior_lighting.sunrise_prompt"
        path = PATHS_BY_ID[path_id]
        exterior_candidates = [
            _target_candidate_payload(
                target,
                selected=True,
                confidence=CONFIDENCE_LIKELY,
                score=70.0,
                reasons=["name or area suggests exterior lighting"],
            )
            for target in exterior_targets
        ]
        roles = {
            "target": _role_from_candidates(
                "target",
                exterior_candidates,
                multi=True,
                selected=[item["entity_id"] for item in exterior_candidates],
            ),
            "notify_service": _notify_role(),
        }
        proposal = _proposal(
            path_id=path_id,
            anchor_id="exterior_lighting",
            anchor=_area_anchor("", inventory, "Exterior lighting"),
            title="Turn off exterior lights after sunrise",
            summary=(
                "Send a prompt after sunrise when exterior lights are still on. Targets are matched "
                "from outdoor words in the name or area; verify the selections."
            ),
            roles=roles,
            options=_options_payload(path),
            now=now,
            evidence={
                "target_entity": exterior_targets[0].get("entity_id") or "",
                "level": path["variant"],
            },
            warnings=[
                "Sunlight timing uses Home Assistant's home location. Confirm exterior matches before adding."
            ],
        )
        add(proposal)

    # Area-level occupancy proposals. Group lights and plugs so one plan can
    # apply to several loads with checkboxes and close-call candidates.
    for area_id, area_targets in by_area.items():
        if not area_id:
            continue
        controllable = [
            target for target in area_targets
            if str(target.get("domain") or "") in ("light", "switch", "input_boolean", "fan")
            and classify_load(target) in ("lighting", "plug")
        ]
        if not controllable:
            continue
        area_anchor = _area_anchor(area_id, inventory)
        direct = _local_candidates(inventory, "presence", area_anchor, kind="occupancy_auto_off", presence_scope=PRESENCE_DIRECT, limit=6)
        inferred = _local_candidates(inventory, "presence", area_anchor, kind="occupancy_auto_off", presence_scope=PRESENCE_INFERRED, limit=6)
        if not direct and not inferred:
            continue
        target_candidates = []
        for target in controllable[:12]:
            target_candidates.append(
                {
                    "entity_id": target["entity_id"],
                    "name": target.get("name") or target["entity_id"],
                    "domain": target.get("domain"),
                    "area_id": target.get("area_id"),
                    "area_name": target.get("area_name"),
                    "floor_id": target.get("floor_id"),
                    "floor_name": target.get("floor_name"),
                    "device_id": target.get("device_id"),
                    "confidence": CONFIDENCE_LIKELY,
                    "score": 60.0,
                    "reasons": ["in the same area"],
                    "selected": target["entity_id"] == controllable[0]["entity_id"],
                }
            )
        if direct:
            path_id = "occupancy_auto_off.direct_presence"
            presence_role = "presence"
            presence_payload = _role_payload(
                inventory,
                "presence",
                area_anchor,
                kind="occupancy_auto_off",
                presence_scope=PRESENCE_DIRECT,
                limit=8,
                local=True,
                exclude={str(controllable[0]["entity_id"])},
            )
            title = f"Turn off loads in {_area_name(area_id, inventory)} when empty"
            summary = "Use direct presence entities to turn off selected loads after the area is empty."
            warnings = []
        else:
            path_id = "occupancy_auto_off.inferred_presence"
            presence_role = "presence"
            presence_payload = _role_payload(
                inventory,
                "presence",
                area_anchor,
                kind="occupancy_auto_off",
                presence_scope=PRESENCE_INFERRED,
                limit=8,
                local=True,
                exclude={str(controllable[0]["entity_id"])},
            )
            title = f"Turn off loads in {_area_name(area_id, inventory)} using activity proxies"
            summary = "Infer an empty area from lights, computers, media or network activity. Verify the proxies before adding."
            warnings = ["Inferred presence is a heuristic. A light used by a schedule can look like activity."]
        path = PATHS_BY_ID[path_id]
        roles = {
            presence_role: presence_payload,
            "target": {
                "role": "target",
                "label": _role_label("target"),
                "multi": True,
                "selected": [target["entity_id"] for target in controllable[:1]],
                "candidates": target_candidates,
            },
        }
        proposal = _proposal(
            path_id=path_id,
            anchor_id=f"area:{area_id}",
            anchor=area_anchor,
            title=title,
            summary=summary,
            roles=roles,
            options=_options_payload(path),
            now=now,
            evidence={"source_entity": (presence_payload.get("selected") or [""])[0], "target_entity": controllable[0]["entity_id"], "level": path["variant"]},
            warnings=warnings,
        )
        add(proposal)

    # Whole-home load shedding when an aggregate sensor and several loads exist.
    aggregate = _candidate_list(
        inventory,
        "aggregate_power_sensor",
        {"name": "Home", "tokens": {"home"}, "entity_id": "", "device_id": "", "area_id": "", "floor_id": ""},
        kind="load_shed",
        limit=8,
    )
    non_critical_targets = [
        target for target in targets
        if str(target.get("domain") or "") in ("switch", "input_boolean", "light", "fan")
        and classify_load(target) not in ("water_heater", "dehumidifier", "appliance")
    ]
    if aggregate and len(non_critical_targets) >= 2:
        path_id = "load_shed.fixed_stages"
        path = PATHS_BY_ID[path_id]
        anchor = _area_anchor("", inventory, "Home")
        target_candidates = [
            {
                "entity_id": target["entity_id"],
                "name": target.get("name") or target["entity_id"],
                "domain": target.get("domain"),
                "area_id": target.get("area_id"),
                "area_name": target.get("area_name"),
                "confidence": CONFIDENCE_POSSIBLE,
                "score": 40.0,
                "reasons": ["eligible non-critical load"],
                "selected": index < 2,
            }
            for index, target in enumerate(non_critical_targets[:20])
        ]
        roles = {
            "aggregate_power_sensor": _role_payload(inventory, "aggregate_power_sensor", anchor, kind="load_shed", limit=8),
            "target": {
                "role": "target",
                "label": _role_label("target"),
                "multi": True,
                "selected": [item["entity_id"] for item in target_candidates if item["selected"]],
                "candidates": target_candidates,
            },
        }
        proposal = _proposal(
            path_id=path_id,
            anchor_id="home",
            anchor=anchor,
            title="Shed non-critical loads above a power threshold",
            summary="Turn selected loads off when whole-home power is high and restore them after the load falls.",
            roles=roles,
            options=_options_payload(path),
            now=now,
            evidence={"source_entity": aggregate[0]["entity_id"], "target_entity": target_candidates[0]["entity_id"] if target_candidates else "", "level": path["variant"]},
            warnings=["Review priority, restore delay and protected loads before adding."],
        )
        add(proposal)

    return proposals


def apply_proposal_selection(
    proposal: Mapping[str, Any],
    *,
    selections: Mapping[str, Any] | None = None,
    options: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a proposal copy with user-selected entities and option overrides."""
    result = copy.deepcopy(dict(proposal))
    path_id = str(result.get("path_id") or "")
    if path_id not in PATHS_BY_ID:
        return result
    raw_roles = result.get("roles")
    roles: Mapping[str, Any] = raw_roles if isinstance(raw_roles, Mapping) else {}
    for role, payload in roles.items():
        if not isinstance(payload, dict):
            continue
        value = (selections or {}).get(role)
        if value is None:
            continue
        selected = _as_list(value)
        selected = [str(item) for item in selected if str(item).strip()]
        payload["selected"] = selected
        for candidate in payload.get("candidates") or []:
            if isinstance(candidate, dict):
                candidate["selected"] = str(candidate.get("entity_id")) in selected
    raw_option_payloads = result.get("options")
    option_payloads: Mapping[str, Any] = raw_option_payloads if isinstance(raw_option_payloads, Mapping) else {}
    for key, value in (options or {}).items():
        if key in option_payloads and isinstance(option_payloads[key], dict):
            option_payloads[key]["value"] = value
    bindings = _binding_values(roles)
    option_values = {
        str(key): value.get("value")
        for key, value in option_payloads.items()
        if isinstance(value, Mapping)
    }
    targets = bindings.get("target")
    if isinstance(targets, str):
        targets = [targets]
    if not isinstance(targets, list):
        targets = []
    automation_id = stable_automation_id(str(result.get("anchor_id") or result.get("anchor", {}).get("entity_id") or ""), path_id, targets)
    result["automation_id"] = automation_id
    result["id"] = automation_id
    result["selected_bindings"] = bindings
    result["config"] = build_automation_config(
        path_id,
        automation_id=automation_id,
        bindings=bindings,
        options=option_values,
        name=str(result.get("title") or ""),
    )
    return result


def mapping_guidance_payload(
    inventory: Mapping[str, Any],
    *,
    proposals: Sequence[Mapping[str, Any]] | None = None,
    catalog: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a compact payload an external LLM can use to map entities to paths."""
    entities = []
    for entity in _entity_list(inventory):
        entities.append(
            {
                "entity_id": entity.get("entity_id"),
                "name": entity.get("name"),
                "domain": entity.get("domain"),
                "device_class": entity.get("device_class"),
                "unit": entity.get("unit"),
                "state": entity.get("state"),
                "device_id": entity.get("device_id"),
                "device_name": entity.get("device_name"),
                "area_id": entity.get("area_id"),
                "area_name": entity.get("area_name"),
                "floor_id": entity.get("floor_id"),
                "floor_name": entity.get("floor_name"),
                "platform": entity.get("platform"),
                "attributes": entity.get("attributes") or {},
                "presence_kind": presence_kind(entity),
                "proxy_type": proxy_type(entity) if presence_kind(entity) == PRESENCE_INFERRED else None,
            }
        )
    return {
        "catalog_version": CATALOG_VERSION,
        "instructions": (
            "Map the user's entities and devices to a catalog path. Use attributes, "
            "device identity, area and floor first. Treat inferred presence proxies "
            "(lights, computers, media, network clients, power activity) as weaker "
            "than direct presence. Return every plausible alternative, not only the "
            "top candidate. Use object_id and name overlap as hints, never as proof. "
            "Check units, device_class, supported domains and current availability. "
            "If a role can accept several entities, return a list and mark the "
            "recommended subset. Ask the user before using a close call that could "
            "control a critical load."
        ),
        "catalog": dict(catalog) if catalog is not None else {"paths": list_paths()},
        "entities": entities,
        "proposals": copy.deepcopy(list(proposals or [])),
        "role_contracts": [
            {
                "path_id": path["id"],
                "roles": path["roles"],
                "multi_targets": bool(path.get("multi_targets")),
                "options": path.get("options"),
                "savings_model": path.get("savings_model"),
                "safety": path.get("safety"),
            }
            for path in PATH_SPECS
        ],
        "heuristic_rules": [
            "Same device outranks same area, same floor and name overlap.",
            "Global roles such as price, solar surplus and whole-home power are not penalized by area.",
            "Room roles such as presence and humidity prefer the same area.",
            "Direct presence outranks inferred activity for occupancy rules.",
            "Keep close-call candidates visible with reasons and a confidence band.",
            "A generated config is only a proposal until the user approves it.",
        ],
    }


def merge_catalog_proposals(
    existing: list[dict[str, Any]],
    detected: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Merge catalog proposals without losing user edits."""
    return merge_proposals(existing, detected)


def catalog_summary() -> dict[str, Any]:
    kinds = sorted({path["kind"] for path in PATH_SPECS})
    return {
        "version": CATALOG_VERSION,
        "path_count": len(PATH_SPECS),
        "kind_count": len(kinds),
        "kinds": kinds,
        "families": sorted({path["family"] for path in PATH_SPECS}),
    }
