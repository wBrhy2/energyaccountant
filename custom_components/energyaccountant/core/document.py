"""Versioned Store document helpers and migrations.

Kept independent of Home Assistant so document shape and migrations can be
tested without the integration runtime.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping
from typing import Any

from ..const import CURRENT_SCHEMA_VERSION
from .electrical import DEFAULT_CUSTOM_VOLTAGES, DEFAULT_ELECTRICAL_SYSTEM
from .tariff import TARIFF_DEFAULTS

Document = dict[str, Any]
Migration = Callable[[Document], Document]


def _default_settings() -> dict[str, Any]:
    settings: dict[str, Any] = {
        "reference_power_entity": None,
        "reference_energy_entity": None,
        "gas_sources": [],
        "heat_source_devices": [],
        "electrical_system": DEFAULT_ELECTRICAL_SYSTEM,
        "custom_voltages": list(DEFAULT_CUSTOM_VOLTAGES),
    }
    settings.update({key: copy.deepcopy(value) for key, value in TARIFF_DEFAULTS.items()})
    return settings


def empty_document() -> Document:
    return {
        "schema_version": CURRENT_SCHEMA_VERSION,
        "profiles": {},
        "settings": _default_settings(),
        "accounting": {},
        "calibration": {},
        "generation_history": [],
        "proposals": [],
        "calibration_proposals": [],
        "calibration_evidence": {},
        "automation_proposals": [],
        "automations": {},
        "tariff_sync": {},
        "learning": {
            "evaluations": {},
            "transitions": {},
        },
    }


def _migrate_v1_to_v2(document: Document) -> Document:
    """Add trainer proposals introduced in schema version 2."""
    result = copy.deepcopy(document)
    if not isinstance(result.get("proposals"), list):
        result["proposals"] = []
    return result


def _migrate_v2_to_v3(document: Document) -> Document:
    """Add tariff settings, automation proposals and savings ledgers."""
    result = copy.deepcopy(document)
    if not isinstance(result.get("automation_proposals"), list):
        result["automation_proposals"] = []
    if not isinstance(result.get("automations"), dict):
        result["automations"] = {}
    if not isinstance(result.get("tariff_sync"), dict):
        result["tariff_sync"] = {}
    return result


def _migrate_v3_to_v4(document: Document) -> Document:
    """Add electrical system settings, device ratings and learning reports."""
    result = copy.deepcopy(document)
    if not isinstance(result.get("learning"), dict):
        result["learning"] = {}
    result["learning"].setdefault("evaluations", {})
    result["learning"].setdefault("transitions", {})
    return result


def _migrate_shape(document: Document) -> Document:
    """Fill in structure added since early builds."""
    result = copy.deepcopy(document)
    result.setdefault("profiles", {})
    settings = result.get("settings")
    if not isinstance(settings, dict):
        settings = {}
    settings.setdefault("reference_power_entity", None)
    settings.setdefault("reference_energy_entity", None)
    settings.setdefault("gas_sources", [])
    settings.setdefault("heat_source_devices", [])
    settings.setdefault("electrical_system", DEFAULT_ELECTRICAL_SYSTEM)
    settings.setdefault("custom_voltages", list(DEFAULT_CUSTOM_VOLTAGES))
    for key, value in TARIFF_DEFAULTS.items():
        settings.setdefault(key, copy.deepcopy(value))
    result["settings"] = settings
    if not isinstance(result.get("accounting"), dict):
        result["accounting"] = {}
    if not isinstance(result.get("calibration"), dict):
        result["calibration"] = {}
    if not isinstance(result.get("generation_history"), list):
        result["generation_history"] = []
    if not isinstance(result.get("proposals"), list):
        result["proposals"] = []
    if not isinstance(result.get("calibration_proposals"), list):
        result["calibration_proposals"] = []
    if not isinstance(result.get("calibration_evidence"), dict):
        result["calibration_evidence"] = {}
    if not isinstance(result.get("automation_proposals"), list):
        result["automation_proposals"] = []
    if not isinstance(result.get("automations"), dict):
        result["automations"] = {}
    if not isinstance(result.get("tariff_sync"), dict):
        result["tariff_sync"] = {}
    learning = result.get("learning")
    if not isinstance(learning, dict):
        learning = {}
    if not isinstance(learning.get("evaluations"), dict):
        learning["evaluations"] = {}
    if not isinstance(learning.get("transitions"), dict):
        learning["transitions"] = {}
    result["learning"] = learning
    result["schema_version"] = CURRENT_SCHEMA_VERSION
    return result


# Keyed by the source schema version. Add an entry when bumping
# CURRENT_SCHEMA_VERSION: MIGRATIONS[1] upgrades a v1 document to v2.
MIGRATIONS: dict[int, Migration] = {
    1: _migrate_v1_to_v2,
    2: _migrate_v2_to_v3,
    3: _migrate_v3_to_v4,
}


def migrate_document(raw: Any) -> Document:
    """Upgrade a stored document to the current schema version."""
    if raw is None:
        return empty_document()
    if not isinstance(raw, Mapping):
        raise ValueError("Stored EnergyAccountant document is not an object")
    document = copy.deepcopy(dict(raw))
    version = document.get("schema_version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError(f"Unsupported EnergyAccountant schema version: {version!r}")
    if version > CURRENT_SCHEMA_VERSION:
        raise ValueError(
            f"Stored EnergyAccountant schema version {version} is newer than supported version {CURRENT_SCHEMA_VERSION}"
        )
    while version < CURRENT_SCHEMA_VERSION:
        migration = MIGRATIONS.get(version)
        if migration is None:
            raise ValueError(f"Missing migration from schema version {version}")
        document = migration(document)
        version += 1
        document["schema_version"] = version
    return _migrate_shape(document)
