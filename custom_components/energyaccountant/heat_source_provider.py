"""Optional read-only heat source provider consumed by ThermalAccountant.

EnergyAccountant publishes this object at
``hass.data["energyaccountant"]["heat_source_provider"]``. It carries device
category metadata plus live readings. It never writes ThermalAccountant model
state and imports no ThermalAccountant modules.
"""

from __future__ import annotations

import math
import time
from collections.abc import Mapping
from typing import Any

from .core.categories import category_public

HEAT_SOURCE_PROVIDER_CONTRACT = 1

_MODEL_BY_CATEGORY = {
    "water_heater_tank": "stored_water_heater",
    "water_heater_instantaneous": "instantaneous_water_heater",
    "gas_appliance": "gas_appliance",
    "refrigerator_compressor": "refrigeration",
}

_PLANT_BY_FUEL = {
    "electric": "resistance",
    "gas": "gas",
    "heat_pump": "heat_pump",
    "oil": "gas",
    "propane": "gas",
}


def _as_dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _entity_state(manager: Any, entity_id: str | None) -> Any | None:
    if not isinstance(entity_id, str) or not entity_id:
        return None
    states = getattr(manager.hass, "states", None)
    if states is None:
        return None
    state = states.get(entity_id)
    if state is None:
        return None
    if str(state.state).strip().lower() in ("unknown", "unavailable", ""):
        return None
    return state


def _entity_temperature_c(manager: Any, entity_id: str | None) -> float | None:
    state = _entity_state(manager, entity_id)
    if state is None:
        return None
    attributes = getattr(state, "attributes", {}) or {}
    domain = str(entity_id).split(".", 1)[0]
    raw = attributes.get("current_temperature") if domain in ("water_heater", "climate") else state.state
    value = _number(raw)
    if value is None:
        return None
    unit = str(attributes.get("unit_of_measurement") or "°C").strip().upper()
    if unit in ("F", "°F"):
        return (value - 32.0) * 5.0 / 9.0
    if unit == "K":
        return value - 273.15
    return value


def _entity_power_w(manager: Any, entity_id: str | None) -> float | None:
    state = _entity_state(manager, entity_id)
    if state is None:
        return None
    attributes = getattr(state, "attributes", {}) or {}
    value = _number(state.state)
    if value is None:
        return None
    unit = str(attributes.get("unit_of_measurement") or "W").strip().upper()
    if unit == "MW":
        return value * 1_000_000.0
    if unit == "KW":
        return value * 1000.0
    if unit == "W":
        return value
    return None


def _entity_binary(manager: Any, entity_id: str | None) -> bool | None:
    state = _entity_state(manager, entity_id)
    if state is None:
        return None
    raw = str(state.state).strip().lower()
    if raw in ("off", "standby", "none", "false", "0"):
        return False
    domain = str(entity_id).split(".", 1)[0]
    if domain == "water_heater":
        return raw in ("electric", "gas", "heat_pump", "high_demand", "performance", "eco", "boost", "on", "heating")
    attributes = getattr(state, "attributes", {}) or {}
    if str(attributes.get("hvac_action") or "").lower() == "heating":
        return True
    return True


def _entity_energy_wh(manager: Any, entity_id: str | None) -> float | None:
    state = _entity_state(manager, entity_id)
    if state is None:
        return None
    attributes = getattr(state, "attributes", {}) or {}
    value = _number(state.state)
    if value is None:
        return None
    unit = str(attributes.get("unit_of_measurement") or "").strip().upper()
    if unit == "WH":
        return value
    if unit == "KWH":
        return value * 1000.0
    if unit == "MWH":
        return value * 1_000_000.0
    return None


def _plant(fuel: Any) -> str:
    return _PLANT_BY_FUEL.get(str(fuel or "electric"), "resistance")


def _category_name(category_id: str, fuel: Any) -> str:
    if category_id == "water_heater_tank":
        base = _plant(fuel)
        if base == "resistance":
            return "electric_water_heater"
        return f"{base}_water_heater"
    if category_id == "water_heater_instantaneous":
        base = _plant(fuel)
        if base == "resistance":
            return "electric_instantaneous_water_heater"
        return f"{base}_instantaneous_water_heater"
    if category_id == "refrigerator_compressor":
        return "refrigeration"
    if category_id == "gas_appliance":
        return str(fuel or "gas") + "_appliance"
    return category_id


def build_heat_source_description(profile: Mapping[str, Any]) -> dict[str, Any] | None:
    """Build the shared metadata block for a categorized profile."""
    category = category_public(profile.get("category"))
    if not category:
        return None
    category_id = str(category.get("id") or "")
    model = _MODEL_BY_CATEGORY.get(category_id)
    if model is None:
        return None
    params = _as_dict(category.get("params"))
    entities = _as_dict(category.get("entities"))
    fuel = params.get("fuel_type") or ("gas" if category_id == "gas_appliance" else "electric")
    plant = _plant(fuel)
    source_parameters: dict[str, Any] = {}
    entity_map: dict[str, Any] = {}
    if model == "stored_water_heater":
        source_parameters = {
            "plant": plant,
            "volume_l": _number(params.get("tank_volume_l")),
            "ua_w_k": _number(params.get("ua_w_k")),
            "rated_input_w": _number(params.get("heating_power_w")),
            "steady_efficiency": _number(params.get("efficiency")),
            "initial_temp_c": _number(params.get("target_temperature_c")),
        }
        if plant == "heat_pump":
            source_parameters["cop"] = _number(params.get("efficiency"))
        entity_map = {
            "tank_temp_c": entities.get("temperature_entity"),
            "setpoint_c": entities.get("setpoint_entity"),
            "heating_on": entities.get("heating_entity"),
            "input_power_w": entities.get("power_entity"),
            "fuel_power_w": entities.get("fuel_entity"),
        }
    elif model == "instantaneous_water_heater":
        source_parameters = {
            "plant": plant,
            "rated_input_w": _number(params.get("heating_power_w")),
            "steady_efficiency": _number(params.get("efficiency")),
            "jacket_loss_room_fraction": _number(params.get("jacket_loss_fraction")),
        }
        if plant == "heat_pump":
            source_parameters["cop"] = _number(params.get("efficiency"))
        entity_map = {
            "setpoint_c": entities.get("setpoint_entity"),
            "heating_on": entities.get("heating_entity"),
            "input_power_w": entities.get("power_entity"),
            "fuel_power_w": entities.get("fuel_entity"),
        }
    elif model == "gas_appliance":
        source_parameters = {
            "rated_input_w": _number(params.get("nominal_input_w")),
            "steady_efficiency": _number(params.get("efficiency")),
            "useful_destination": "room",
            "loss_room_fraction": _number(params.get("vent_loss_fraction")),
        }
        entity_map = {
            "burner_on": entities.get("burner_entity"),
            "fuel_power_w": entities.get("fuel_entity"),
            "input_power_w": entities.get("power_entity"),
        }
    elif model == "refrigeration":
        source_parameters = {"cop": _number(params.get("cop"))}
        entity_map = {"electric_power_w": entities.get("power_entity")}
    org = _as_dict(profile.get("organization"))
    description: dict[str, Any] = {
        "source_id": str(profile.get("id")),
        "area_id": org.get("area_id"),
        "model": model,
        "category": _category_name(category_id, fuel),
        "parameters": {key: value for key, value in source_parameters.items() if value is not None},
        "enabled": bool(profile.get("enabled", True)),
    }
    mapped_entities = {
        key: str(value) for key, value in entity_map.items() if isinstance(value, str) and value.strip()
    }
    if mapped_entities:
        description["entities"] = mapped_entities
    return description


class HeatSourceProvider:
    """Versioned read-only heat source view for ThermalAccountant."""

    contract_version = HEAT_SOURCE_PROVIDER_CONTRACT

    def __init__(self, manager: Any) -> None:
        self._manager = manager
        self._meter_state: dict[tuple[str, str], tuple[float, float]] = {}

    def _fuel_power_w(self, source_id: str, entity_id: str | None, now: float) -> float | None:
        direct = _entity_power_w(self._manager, entity_id)
        if direct is not None:
            return direct
        energy_wh = _entity_energy_wh(self._manager, entity_id)
        if energy_wh is None or not isinstance(entity_id, str):
            return None
        key = (source_id, entity_id)
        previous = self._meter_state.get(key)
        self._meter_state[key] = (energy_wh, now)
        if previous is None or now <= previous[1] or energy_wh < previous[0]:
            return None
        return (energy_wh - previous[0]) * 3600.0 / (now - previous[1])

    def _readings(self, source: Mapping[str, Any], profile: Mapping[str, Any], now: float) -> dict[str, Any]:
        entities = _as_dict(source.get("entities"))
        model = str(source.get("model") or "")
        category = category_public(profile.get("category")) or {}
        category_id = str(category.get("id") or "")
        status = self._manager.get_status(str(profile.get("id")))
        profile_power = float(status.power_w) if status.available and status.power_w is not None else None
        tank_temp = _entity_temperature_c(self._manager, entities.get("tank_temp_c"))
        electric_power = _entity_power_w(self._manager, entities.get("electric_power_w"))
        if electric_power is None and entities.get("electric_power_w"):
            electric_power = profile_power
        input_power = _entity_power_w(self._manager, entities.get("input_power_w"))
        fuel_power = self._fuel_power_w(str(profile.get("id")), entities.get("fuel_power_w"), now)
        if model in ("stored_water_heater", "instantaneous_water_heater", "gas_appliance"):
            if input_power is None:
                input_power = profile_power
        readings: dict[str, Any] = {
            "tank_temp_c": tank_temp,
            "electric_power_w": electric_power if electric_power is not None else 0.0,
            "fuel_power_w": fuel_power if fuel_power is not None else 0.0,
            "rejected_heat_w": 0.0,
        }
        if model == "refrigeration":
            electric = electric_power if electric_power is not None else (profile_power or 0.0)
            readings["electric_power_w"] = electric
            params = _as_dict(source.get("parameters"))
            cop = _number(params.get("cop")) or 0.0
            readings["rejected_heat_w"] = electric * (1.0 + cop)
        elif category_id == "water_heater_tank":
            readings["tank_temp_c"] = tank_temp
        if model in ("stored_water_heater", "instantaneous_water_heater", "gas_appliance"):
            if input_power is not None:
                readings["electric_power_w"] = input_power
            elif profile_power is not None:
                readings["electric_power_w"] = profile_power
        return readings

    def get_heat_sources(self) -> list[dict[str, Any]]:
        manager = self._manager
        now = time.time()
        sources: list[dict[str, Any]] = []
        raw_profiles = getattr(manager, "_profiles", {})
        profiles: Mapping[str, Any] = raw_profiles if isinstance(raw_profiles, Mapping) else {}
        for profile_id, profile in profiles.items():
            if not isinstance(profile, Mapping) or not profile.get("enabled", True):
                continue
            description = build_heat_source_description(profile)
            if description is None:
                continue
            description["source_id"] = str(description.get("source_id") or profile_id)
            readings = self._readings(description, profile, now)
            sources.append(
                {
                    "source_id": description["source_id"],
                    "area_id": description.get("area_id"),
                    "model": description["model"],
                    "category": description["category"],
                    "parameters": description.get("parameters") or {},
                    "readings": readings,
                }
            )
        return sources
