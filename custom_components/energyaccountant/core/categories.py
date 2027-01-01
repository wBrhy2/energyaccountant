"""Device category library: energy and heat profiles with typed parameters.

A category is assigned to a load profile. It records how the device behaves
energetically and whether it is a potential heat source for the house thermal
model. EnergyAccountant owns the metadata and electrical energy accounting;
room thermal dynamics stay with the thermal model that consumes this metadata.

Kept free of Home Assistant imports so the schema can be tested and shared
without Home Assistant.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

from .units import to_float

CATEGORY_LIBRARY_VERSION = 1


def _parameter(
    label: str,
    *,
    kind: str = "number",
    default: Any,
    description: str = "",
    unit: str = "",
    minimum: float | None = None,
    maximum: float | None = None,
    step: float | None = None,
    options: list[str] | None = None,
) -> dict[str, Any]:
    definition: dict[str, Any] = {
        "type": kind,
        "label": label,
        "description": description,
        "default": default,
    }
    if unit:
        definition["unit"] = unit
    if minimum is not None:
        definition["min"] = minimum
    if maximum is not None:
        definition["max"] = maximum
    if step is not None:
        definition["step"] = step
    if options is not None:
        definition["options"] = options
    return definition


def _entity(
    label: str,
    *,
    purpose: str = "any",
    description: str = "",
    optional: bool = True,
) -> dict[str, Any]:
    return {
        "label": label,
        "purpose": purpose,
        "description": description,
        "optional": optional,
    }


CATEGORY_DEFINITIONS: list[dict[str, Any]] = [
    {
        "id": "refrigerator_compressor",
        "label": "Refrigerator, freezer or compressor",
        "description": (
            "A cycling compressor load. It consumes electricity as the compressor runs and rejects "
            "the heat it removes plus its own electrical input back into the room."
        ),
        "energy_profile": "cycling_compressor",
        "heat_profile": "compressor",
        "heat_source": True,
        "parameters": {
            "heat_fraction": _parameter(
                "Heat to room share",
                default=1.0,
                description="Share of electrical input rejected into the room.",
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
            "compressor_duty": _parameter(
                "Typical compressor duty",
                default=0.35,
                description="Average running fraction used before measured history exists.",
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
            "cycling_period_minutes": _parameter(
                "Typical cycle period",
                default=45.0,
                description="Approximate full on/off cycle length for transient heat timing.",
                unit="min",
                minimum=1.0,
                maximum=240.0,
                step=1.0,
            ),
            "cop": _parameter(
                "Refrigeration COP",
                default=2.5,
                description="Cooling delivered per unit of compressor work, used for rejected heat.",
                unit="ratio",
                minimum=0.5,
                maximum=10.0,
                step=0.1,
            ),
        },
        "entities": {
            "power_entity": _entity("Power sensor", purpose="power"),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
            "compressor_entity": _entity(
                "Compressor state or switch",
                purpose="axis_categorical",
                description="Optional state that says when the compressor is running.",
            ),
        },
    },
    {
        "id": "dishwasher",
        "label": "Dishwasher or wet appliance",
        "description": (
            "A cycle-based wet appliance. Electrical energy heats water and drives pumps; a configurable "
            "share ends up as heat in the room and the rest leaves with drains or ventilation."
        ),
        "energy_profile": "cycle",
        "heat_profile": "wet_appliance",
        "heat_source": True,
        "parameters": {
            "heat_fraction": _parameter(
                "Heat to room share",
                default=0.7,
                description="Share of electrical energy released as heat in the room.",
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
            "cycle_duration_minutes": _parameter(
                "Typical cycle length",
                default=90.0,
                description="Approximate run time of one full programme.",
                unit="min",
                minimum=10.0,
                maximum=360.0,
                step=5.0,
            ),
            "hot_water_draw_l": _parameter(
                "Hot water draw",
                default=0.0,
                description="Litres of hot water taken from a stored tank per cycle, when known.",
                unit="L",
                minimum=0.0,
                maximum=100.0,
                step=1.0,
            ),
        },
        "entities": {
            "power_entity": _entity("Power sensor", purpose="power"),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
            "cycle_state_entity": _entity(
                "Cycle running state",
                purpose="axis_categorical",
                description="Optional switch or sensor that says when a cycle is active.",
            ),
        },
    },
    {
        "id": "water_heater_tank",
        "label": "Water heater with tank",
        "description": (
            "A stored hot-water tank. It stores heat in water, loses standing heat through its jacket "
            "to the room, and reheats when the tank falls below its setpoint."
        ),
        "energy_profile": "thermostatic_storage",
        "heat_profile": "storage_tank",
        "heat_source": True,
        "parameters": {
            "fuel_type": _parameter(
                "Heat source fuel",
                kind="select",
                default="electric",
                options=["electric", "gas", "heat_pump"],
            ),
            "tank_volume_l": _parameter(
                "Tank volume",
                default=180.0,
                unit="L",
                minimum=1.0,
                maximum=2000.0,
                step=1.0,
            ),
            "ua_w_k": _parameter(
                "Jacket loss coefficient",
                default=2.0,
                description="Heat lost from the tank jacket per kelvin above room temperature.",
                unit="W/K",
                minimum=0.0,
                maximum=100.0,
                step=0.1,
            ),
            "heating_power_w": _parameter(
                "Heating input power",
                default=4500.0,
                unit="W",
                minimum=0.0,
                maximum=50000.0,
                step=50.0,
            ),
            "efficiency": _parameter(
                "Efficiency",
                default=1.0,
                description="Use values above 1 for heat-pump water heaters.",
                unit="ratio",
                minimum=0.1,
                maximum=5.0,
                step=0.01,
            ),
            "target_temperature_c": _parameter(
                "Default target temperature",
                default=55.0,
                unit="°C",
                minimum=30.0,
                maximum=90.0,
                step=0.5,
            ),
        },
        "entities": {
            "power_entity": _entity("Power sensor", purpose="power"),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
            "temperature_entity": _entity(
                "Tank temperature sensor",
                purpose="axis_numeric",
                description="Water temperature in the tank, for example from a Sinope water heater.",
            ),
            "setpoint_entity": _entity(
                "Temperature setpoint",
                purpose="axis_numeric",
                description="Programmable target entity such as a water_heater or climate setpoint.",
            ),
            "heating_entity": _entity(
                "Heating state or mode",
                purpose="axis_categorical",
                description="Optional switch, binary sensor or operating mode that says heating is active.",
            ),
            "fuel_entity": _entity(
                "Gas meter or fuel energy",
                purpose="energy",
                description="For a gas water heater, the fuel input counter.",
            ),
        },
    },
    {
        "id": "water_heater_instantaneous",
        "label": "Tankless water heater",
        "description": (
            "An instantaneous or tankless water heater. It has no stored hot-water tank to decay; "
            "it heats water on demand and only a small share of input is lost to the room."
        ),
        "energy_profile": "demand_heating",
        "heat_profile": "instantaneous_water",
        "heat_source": True,
        "parameters": {
            "fuel_type": _parameter(
                "Heat source fuel",
                kind="select",
                default="electric",
                options=["electric", "gas", "heat_pump"],
            ),
            "heating_power_w": _parameter(
                "Heating input power",
                default=18000.0,
                unit="W",
                minimum=0.0,
                maximum=100000.0,
                step=100.0,
            ),
            "efficiency": _parameter(
                "Efficiency",
                default=0.95,
                unit="ratio",
                minimum=0.1,
                maximum=1.5,
                step=0.01,
            ),
            "jacket_loss_fraction": _parameter(
                "Loss to room share",
                default=0.02,
                description="Share of input released as heat near the unit.",
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.01,
            ),
        },
        "entities": {
            "power_entity": _entity("Power sensor", purpose="power"),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
            "temperature_entity": _entity(
                "Outlet temperature sensor",
                purpose="axis_numeric",
                description="Hot-water outlet or heat-exchanger temperature, when available.",
            ),
            "setpoint_entity": _entity("Temperature setpoint", purpose="axis_numeric"),
            "heating_entity": _entity(
                "Heating state or flow",
                purpose="axis_categorical",
                description="Optional flow switch or burner state that says heating is active.",
            ),
            "fuel_entity": _entity(
                "Gas meter or fuel energy",
                purpose="energy",
                description="For a gas tankless heater, the fuel input counter.",
            ),
        },
    },
    {
        "id": "gas_appliance",
        "label": "Gas appliance",
        "description": (
            "A fuel-burning appliance such as a gas furnace, boiler, range or dryer. It is tracked as "
            "fuel input with efficiency, delivered heat and losses instead of an electrical load."
        ),
        "energy_profile": "fuel_burner",
        "heat_profile": "combustion",
        "heat_source": True,
        "parameters": {
            "fuel_type": _parameter(
                "Fuel type",
                kind="select",
                default="gas",
                options=["gas", "oil", "propane"],
            ),
            "efficiency": _parameter(
                "Efficiency",
                default=0.85,
                description="Delivered heat as a share of fuel input, for example AFUE.",
                unit="ratio",
                minimum=0.1,
                maximum=1.2,
                step=0.01,
            ),
            "nominal_input_w": _parameter(
                "Nominal fuel input",
                default=10000.0,
                unit="W",
                minimum=0.0,
                maximum=100000.0,
                step=100.0,
            ),
            "vent_loss_fraction": _parameter(
                "Vent and exhaust loss share",
                default=0.1,
                description="Share of fuel input lost outside the room.",
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.01,
            ),
        },
        "entities": {
            "fuel_entity": _entity(
                "Gas meter or fuel energy",
                purpose="energy",
                description="Fuel input counter or a power sensor reporting fuel input.",
            ),
            "burner_entity": _entity(
                "Burner state or modulation",
                purpose="axis_categorical",
                description="Optional burner switch, binary sensor or modulation state.",
            ),
            "heat_output_entity": _entity(
                "Delivered heat sensor",
                purpose="power",
                description="Optional measured thermal output in W.",
            ),
            "power_entity": _entity(
                "Electric auxiliary power",
                purpose="power",
                description="Optional electrical input such as a fan or ignition.",
            ),
        },
    },
]

_BY_ID = {item["id"]: item for item in CATEGORY_DEFINITIONS}


def list_category_definitions() -> dict[str, Any]:
    """Return a copy of the category library for the panel."""
    return {
        "library_version": CATEGORY_LIBRARY_VERSION,
        "categories": copy.deepcopy(CATEGORY_DEFINITIONS),
    }


def get_category_definition(category_id: str) -> dict[str, Any] | None:
    item = _BY_ID.get(category_id)
    return copy.deepcopy(item) if item else None


def _normalize_param(value: Any, schema: Mapping[str, Any], field: str) -> Any:
    kind = str(schema.get("type") or "number")
    if kind == "select":
        text = str(value).strip() if value is not None else ""
        options = list(schema.get("options") or [])
        if text not in options:
            raise ValueError(f"{field} must be one of {', '.join(options)}")
        return text
    if kind == "bool":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in ("true", "1", "on", "yes"):
                return True
            if lowered in ("false", "0", "off", "no", ""):
                return False
        raise ValueError(f"{field} must be true or false")
    if kind == "text":
        return str(value or "").strip()
    number = to_float(value)
    if number is None:
        raise ValueError(f"{field} must be a number")
    minimum = schema.get("min")
    maximum = schema.get("max")
    if isinstance(minimum, (int, float)) and number < float(minimum):
        raise ValueError(f"{field} must be at least {minimum}")
    if isinstance(maximum, (int, float)) and number > float(maximum):
        raise ValueError(f"{field} must be at most {maximum}")
    if kind == "integer":
        if not float(number).is_integer():
            raise ValueError(f"{field} must be a whole number")
        return int(number)
    return float(number)


def normalize_category(raw: Any) -> dict[str, Any] | None:
    """Validate and normalize a profile's category assignment."""
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise ValueError("Category must be an object")
    category_id = raw.get("id")
    if category_id in (None, ""):
        return None
    if not isinstance(category_id, str) or category_id not in _BY_ID:
        raise ValueError(f"Unknown device category: {category_id!r}")
    definition = _BY_ID[category_id]
    raw_params_value = raw.get("params")
    raw_params: Mapping[str, Any] = raw_params_value if isinstance(raw_params_value, Mapping) else {}
    params: dict[str, Any] = {}
    for key, schema in definition["parameters"].items():
        value = raw_params.get(key, schema.get("default"))
        params[key] = _normalize_param(value, schema, key)
    raw_entities_value = raw.get("entities")
    raw_entities: Mapping[str, Any] = (
        raw_entities_value if isinstance(raw_entities_value, Mapping) else {}
    )
    entities: dict[str, str | None] = {}
    for key in definition["entities"]:
        value = raw_entities.get(key)
        if isinstance(value, str) and value.strip():
            entities[key] = value.strip()
        else:
            entities[key] = None
    return {"id": category_id, "params": params, "entities": entities}


def safe_normalize_category(raw: Any) -> dict[str, Any] | None:
    """Normalize legacy stored data without raising on an unknown category."""
    try:
        return normalize_category(raw)
    except ValueError:
        return None


def category_heat_source(category: Any) -> bool:
    if not isinstance(category, Mapping):
        return False
    definition = _BY_ID.get(str(category.get("id")))
    return bool(definition and definition.get("heat_source"))


def category_public(category: Any) -> dict[str, Any] | None:
    """Resolve a category to its normalized values plus library labels."""
    normalized = safe_normalize_category(category)
    if normalized is None:
        return None
    definition = _BY_ID[normalized["id"]]
    result = copy.deepcopy(normalized)
    result["label"] = definition["label"]
    result["description"] = definition["description"]
    result["energy_profile"] = definition["energy_profile"]
    result["heat_profile"] = definition["heat_profile"]
    result["heat_source"] = bool(definition["heat_source"])
    return result
