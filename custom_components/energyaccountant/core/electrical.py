"""Electrical system presets and available voltages.

Kept free of Home Assistant imports so settings and rating validation can be
tested without Home Assistant.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

from .units import to_float

ELECTRICAL_SYSTEM_CUSTOM = "custom"
DEFAULT_ELECTRICAL_SYSTEM = "north_america_split_phase"
DEFAULT_CUSTOM_VOLTAGES = [120.0, 240.0]

ELECTRICAL_SYSTEMS: list[dict[str, Any]] = [
    {
        "id": "north_america_split_phase",
        "label": "North America split-phase (120/240 V)",
        "voltages": [120.0, 240.0],
    },
    {
        "id": "north_america_three_phase",
        "label": "North America three-phase (120/208/240/277/480 V)",
        "voltages": [120.0, 208.0, 240.0, 277.0, 480.0],
    },
    {
        "id": "europe_uk_australia",
        "label": "Europe, UK and Australia (230/400 V)",
        "voltages": [230.0, 400.0],
    },
    {
        "id": ELECTRICAL_SYSTEM_CUSTOM,
        "label": "Custom voltage list",
        "voltages": [],
    },
]

_BY_ID = {item["id"]: item for item in ELECTRICAL_SYSTEMS}


def list_electrical_systems() -> list[dict[str, Any]]:
    """Return a copy of the electrical system presets."""
    return copy.deepcopy(ELECTRICAL_SYSTEMS)


def normalize_custom_voltages(raw: Any) -> list[float]:
    """Return sorted unique positive voltages."""
    if raw is None:
        return list(DEFAULT_CUSTOM_VOLTAGES)
    if not isinstance(raw, (list, tuple)):
        raise ValueError("Custom voltages must be a list of numbers")
    voltages: list[float] = []
    for item in raw:
        number = to_float(item)
        if number is None or number <= 0 or number > 100000:
            raise ValueError("Each custom voltage must be a positive number")
        voltages.append(float(number))
    if not voltages:
        raise ValueError("Enter at least one custom voltage")
    return sorted(set(voltages))


def normalize_electrical_settings(
    raw_system: Any,
    raw_custom_voltages: Any = None,
) -> tuple[str, list[float]]:
    """Validate and normalize electrical system settings."""
    system = DEFAULT_ELECTRICAL_SYSTEM if raw_system in (None, "") else str(raw_system).strip()
    if system not in _BY_ID:
        raise ValueError(f"Unknown electrical system: {raw_system!r}")
    custom = normalize_custom_voltages(raw_custom_voltages)
    return system, custom


def available_voltages(settings: Mapping[str, Any] | None) -> list[float]:
    """Return the voltages available for device rating dropdowns."""
    source = settings if isinstance(settings, Mapping) else {}
    system = source.get("electrical_system")
    if not isinstance(system, str) or system not in _BY_ID:
        system = DEFAULT_ELECTRICAL_SYSTEM
    if system == ELECTRICAL_SYSTEM_CUSTOM:
        try:
            return normalize_custom_voltages(source.get("custom_voltages"))
        except ValueError:
            return list(DEFAULT_CUSTOM_VOLTAGES)
    return list(_BY_ID[system]["voltages"])


def electrical_settings_public(settings: Mapping[str, Any] | None) -> dict[str, Any]:
    """Serialize electrical settings with presets and resolved voltages."""
    source = settings if isinstance(settings, Mapping) else {}
    try:
        system, custom = normalize_electrical_settings(
            source.get("electrical_system"),
            source.get("custom_voltages"),
        )
    except ValueError:
        system = DEFAULT_ELECTRICAL_SYSTEM
        custom = list(DEFAULT_CUSTOM_VOLTAGES)
    return {
        "electrical_system": system,
        "custom_voltages": custom,
        "available_voltages": available_voltages(
            {"electrical_system": system, "custom_voltages": custom}
        ),
        "systems": list_electrical_systems(),
    }
