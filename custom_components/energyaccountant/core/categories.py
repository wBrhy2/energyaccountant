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

CATEGORY_LIBRARY_VERSION = 3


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


def _state(
    state_id: str,
    label: str,
    *,
    typical_w: float | None = None,
    roles: list[str] | None = None,
    levels: list[str | float] | None = None,
    typical_w_param: str | None = None,
    typical_w_ratio: float | None = None,
) -> dict[str, Any]:
    state: dict[str, Any] = {
        "id": state_id,
        "label": label,
        "typical_w": typical_w,
        "roles": list(roles or []),
    }
    if levels is not None:
        state["levels"] = list(levels)
    if typical_w_param is not None:
        state["typical_w_param"] = typical_w_param
    if typical_w_ratio is not None:
        state["typical_w_ratio"] = typical_w_ratio
    return state


def _plan(
    plan_id: str,
    label: str,
    kind: str,
    *,
    automated: bool = False,
    description: str = "",
    **options: Any,
) -> dict[str, Any]:
    plan: dict[str, Any] = {
        "id": plan_id,
        "label": label,
        "kind": kind,
        "automated": automated,
        "description": description,
    }
    plan.update(options)
    return plan


def _control_entities(description: str = "On/off control or state entity for this device.") -> dict[str, Any]:
    return {
        "power_entity": _entity("Power sensor", purpose="power"),
        "control_entity": _entity(
            "Control or state entity",
            purpose="control",
            description=description,
        ),
    }


def _dryer_power(
    *,
    running_w: float,
    surge_w: float,
    stages: list[tuple[str, str, float, float]],
    period_s: float,
) -> dict[str, Any]:
    return {
        "profile": "cycle_program",
        "states": [
            _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
            _state("standby", "Standby", typical_w=2.0, roles=["standby"], levels=["standby"]),
            _state("running", "Running", typical_w=running_w, roles=["on"], levels=["on"]),
        ],
        "stages": [
            {
                "id": stage_id,
                "label": label,
                "typical_w": typical_w,
                "typical_duration_s": duration_s,
            }
            for stage_id, label, typical_w, duration_s in stages
        ],
        "surge": {"typical_w": surge_w, "duration_s": 1.0},
        "cycle": {
            "typical_period_s": period_s,
            "period_minutes_param": "cycle_duration_minutes",
        },
        "default_plan": "guided_program",
        "test_plans": [
            _plan(
                "guided_program",
                "Guided full program",
                "guided",
                description="Turn the dryer off, then start one full program and let it run.",
                steps=[
                    {
                        "id": "off",
                        "label": "Off",
                        "prompt": "Turn the clothes dryer off and leave it off.",
                        "state": "off",
                        "record_s": 20,
                    },
                    {
                        "id": "running",
                        "label": "Full program",
                        "prompt": "Start one full drying program and leave it running.",
                        "state": "on",
                        "record_s": period_s,
                        "observe_stages": True,
                    },
                ],
            ),
            _plan(
                "observe_program",
                "Watch a running program",
                "observe",
                description="Record one full program started by hand without switching the dryer.",
                duration_s=period_s,
                observe_stages=True,
            ),
        ],
    }


def _refrigerative_dehumidifier_power(period_s: float, duty: float) -> dict[str, Any]:
    return {
        "profile": "cycling_compressor",
        "states": [
            _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
            _state("standby", "Standby", typical_w=1.0, roles=["standby"], levels=["standby"]),
            _state(
                "running",
                "Dehumidifying",
                typical_w_param="running_power_w",
                roles=["on"],
                levels=["on"],
            ),
        ],
        "surge": {"typical_w": 800.0, "duration_s": 1.5},
        "cycle": {
            "typical_period_s": period_s,
            "period_minutes_param": "cycling_period_minutes",
            "typical_duty": duty,
            "duty_param": "compressor_duty",
        },
        "default_plan": "observe_cycle",
        "test_plans": [
            _plan(
                "observe_cycle",
                "Watch normal dehumidifying cycles",
                "observe",
                description="Record natural compressor cycles without changing the humidistat.",
                duration_s=7200,
            ),
            _plan(
                "guided_cycle",
                "Guided manual steps",
                "guided",
                description="Follow prompts to measure the off and dehumidifying states by hand.",
                steps=[
                    {
                        "id": "off",
                        "label": "Off",
                        "prompt": "Turn the dehumidifier off and leave it off.",
                        "state": "off",
                        "record_s": 20,
                    },
                    {
                        "id": "running",
                        "label": "Dehumidifying",
                        "prompt": "Set the humidistat to call for dehumidifying and let the compressor run.",
                        "state": "on",
                        "record_s": 120,
                    },
                ],
            ),
        ],
    }


def _desiccant_dehumidifier_power() -> dict[str, Any]:
    return {
        "profile": "on_off",
        "states": [
            _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
            _state("standby", "Standby", typical_w=2.0, roles=["standby"], levels=["standby"]),
            _state(
                "running",
                "Regenerating",
                typical_w_param="running_power_w",
                roles=["on"],
                levels=["on"],
            ),
        ],
        "default_plan": "observe",
        "test_plans": [
            _plan(
                "observe",
                "Watch normal use",
                "observe",
                description="Record normal dehumidifying and regeneration without switching the appliance.",
                duration_s=3600,
            ),
            _plan(
                "guided_step",
                "Guided manual steps",
                "guided",
                description="Follow prompts to switch the dehumidifier off and on.",
                steps=[
                    {
                        "id": "off",
                        "label": "Off",
                        "prompt": "Turn the dehumidifier off and leave it off.",
                        "state": "off",
                        "record_s": 20,
                    },
                    {
                        "id": "running",
                        "label": "Dehumidifying",
                        "prompt": "Turn the dehumidifier on and leave it running.",
                        "state": "on",
                        "record_s": 60,
                    },
                ],
            ),
        ],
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
        "power": {
            "profile": "cycling_compressor",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state("standby", "Standby", typical_w=1.0, roles=["standby"], levels=["standby"]),
                _state("running", "Compressor running", typical_w=90.0, roles=["on"], levels=["on"]),
            ],
            "surge": {"typical_w": 600.0, "duration_s": 1.2},
            "cycle": {
                "typical_period_s": 2700.0,
                "period_minutes_param": "cycling_period_minutes",
                "typical_duty": 0.35,
                "duty_param": "compressor_duty",
            },
            "default_plan": "observe_cycle",
            "test_plans": [
                _plan(
                    "observe_cycle",
                    "Watch normal cycles",
                    "observe",
                    description="Record natural compressor cycles without switching the device.",
                    duration_s=7200,
                ),
                _plan(
                    "single_start",
                    "One monitored start",
                    "step",
                    automated=True,
                    description="Switch off once, wait the minimum off time, then switch on and record.",
                    repeats=1,
                    settle_s=5,
                    record_s=60,
                    min_off_s=300,
                    max_on_s=120,
                    cooldown_s=300,
                ),
                _plan(
                    "guided_cycle",
                    "Guided manual steps",
                    "guided",
                    description="Follow prompts to measure the off and running states by hand.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Turn the compressor off and leave it off.",
                            "state": "off",
                            "record_s": 20,
                        },
                        {
                            "id": "on",
                            "label": "Running",
                            "prompt": "Turn it back on and leave it running.",
                            "state": "on",
                            "record_s": 60,
                        },
                    ],
                ),
            ],
        },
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
        "power": {
            "profile": "cycle_program",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state("standby", "Standby", typical_w=2.0, roles=["standby"], levels=["standby"]),
                _state("running", "Running", typical_w=600.0, roles=["on"], levels=["on"]),
            ],
            "stages": [
                {"id": "heat", "label": "Heating water", "typical_w": 1800.0, "typical_duration_s": 1200.0},
                {"id": "wash", "label": "Washing", "typical_w": 300.0, "typical_duration_s": 1800.0},
                {"id": "dry", "label": "Drying", "typical_w": 600.0, "typical_duration_s": 2400.0},
            ],
            "cycle": {
                "typical_period_s": 5400.0,
                "period_minutes_param": "cycle_duration_minutes",
            },
            "default_plan": "guided_program",
            "test_plans": [
                _plan(
                    "guided_program",
                    "Guided full program",
                    "guided",
                    description="Turn the appliance off, then start one full program and let it run.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Turn the dishwasher off and leave it off.",
                            "state": "off",
                            "record_s": 20,
                        },
                        {
                            "id": "running",
                            "label": "Full program",
                            "prompt": "Start one full dishwasher program and leave it running.",
                            "state": "on",
                            "record_s": 5400,
                            "observe_stages": True,
                        },
                    ],
                ),
                _plan(
                    "observe_program",
                    "Watch a running program",
                    "observe",
                    description="Record one full program started by hand.",
                    duration_s=5400,
                    observe_stages=True,
                ),
            ],
        },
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
        "power": {
            "profile": "thermostatic",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state("standby", "Standby", typical_w=2.0, roles=["standby"], levels=["standby"]),
                _state(
                    "heating",
                    "Heating",
                    typical_w_param="heating_power_w",
                    roles=["on"],
                    levels=["on"],
                ),
            ],
            "default_plan": "observe_heating",
            "test_plans": [
                _plan(
                    "observe_heating",
                    "Watch normal heating",
                    "observe",
                    description="Record normal heating cycles without switching the heater.",
                    duration_s=3600,
                ),
                _plan(
                    "step",
                    "Switch off and on",
                    "step",
                    automated=True,
                    description="Switch the heater off and back on to measure both states.",
                    repeats=1,
                    settle_s=5,
                    record_s=60,
                    min_off_s=60,
                    max_on_s=300,
                    cooldown_s=60,
                ),
                _plan(
                    "guided_heating",
                    "Guided manual steps",
                    "guided",
                    description="Follow prompts to measure off and heating states by hand.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Turn the heater off at its control and leave it off.",
                            "state": "off",
                            "record_s": 20,
                        },
                        {
                            "id": "heating",
                            "label": "Heating",
                            "prompt": "Turn heating on and leave it running.",
                            "state": "on",
                            "record_s": 60,
                        },
                    ],
                ),
            ],
        },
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
        "power": {
            "profile": "demand_heating",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state("standby", "Standby", typical_w=1.0, roles=["standby"], levels=["standby"]),
                _state(
                    "heating",
                    "Heating water",
                    typical_w_param="heating_power_w",
                    roles=["on"],
                    levels=["on"],
                ),
            ],
            "default_plan": "guided_flow",
            "test_plans": [
                _plan(
                    "guided_flow",
                    "Guided hot water draw",
                    "guided",
                    description="Turn off the heater, then open a hot tap and record while heating.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Make sure no hot water is running and the heater is idle.",
                            "state": "off",
                            "record_s": 20,
                        },
                        {
                            "id": "heating",
                            "label": "Heating",
                            "prompt": "Open a hot tap and leave it running while heating is active.",
                            "state": "on",
                            "record_s": 60,
                        },
                    ],
                ),
                _plan(
                    "observe_flow",
                    "Watch normal use",
                    "observe",
                    description="Record normal hot water use without changing anything.",
                    duration_s=1800,
                ),
            ],
        },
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
        "power": {
            "profile": "fuel_burner",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state("standby", "Standby", typical_w=2.0, roles=["standby"], levels=["standby"]),
                _state(
                    "running",
                    "Burner running electrical input",
                    roles=["on"],
                    levels=["on"],
                ),
            ],
            "default_plan": "observe_burner",
            "test_plans": [
                _plan(
                    "observe_burner",
                    "Watch normal burner use",
                    "observe",
                    description="Record electrical auxiliary power without controlling the burner.",
                    duration_s=1800,
                ),
                _plan(
                    "guided_burner",
                    "Guided manual steps",
                    "guided",
                    description="Follow prompts to measure standby and burner electrical input by hand.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Turn the appliance off at its normal control.",
                            "state": "off",
                            "record_s": 20,
                        },
                        {
                            "id": "running",
                            "label": "Running",
                            "prompt": "Start the appliance normally and leave it running.",
                            "state": "on",
                            "record_s": 60,
                        },
                    ],
                ),
            ],
        },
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
    {
        "id": "washing_machine",
        "label": "Washing machine",
        "description": (
            "A cycle-based washing machine. Run one complete program by hand and let the "
            "integration record heating, washing and spin stages."
        ),
        "energy_profile": "cycle",
        "heat_profile": "wet_appliance",
        "heat_source": False,
        "power": {
            "profile": "cycle_program",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state("standby", "Standby", typical_w=2.0, roles=["standby"], levels=["standby"]),
                _state("running", "Running", typical_w=500.0, roles=["on"], levels=["on"]),
            ],
            "stages": [
                {"id": "heat", "label": "Heating water", "typical_w": 2000.0, "typical_duration_s": 900.0},
                {"id": "wash", "label": "Washing", "typical_w": 400.0, "typical_duration_s": 1800.0},
                {"id": "spin", "label": "Spinning", "typical_w": 500.0, "typical_duration_s": 600.0},
            ],
            "cycle": {
                "typical_period_s": 3600.0,
                "period_minutes_param": "cycle_duration_minutes",
            },
            "default_plan": "guided_program",
            "test_plans": [
                _plan(
                    "guided_program",
                    "Guided full program",
                    "guided",
                    description="Turn the machine off, then start one full program and let it run.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Turn the washing machine off and leave it off.",
                            "state": "off",
                            "record_s": 20,
                        },
                        {
                            "id": "running",
                            "label": "Full program",
                            "prompt": "Start one full washing program and leave it running.",
                            "state": "on",
                            "record_s": 3600,
                            "observe_stages": True,
                        },
                    ],
                ),
                _plan(
                    "observe_program",
                    "Watch a running program",
                    "observe",
                    description="Record one full program started by hand.",
                    duration_s=3600,
                    observe_stages=True,
                ),
            ],
        },
        "parameters": {
            "cycle_duration_minutes": _parameter(
                "Typical cycle length",
                default=60.0,
                description="Approximate run time of one full programme.",
                unit="min",
                minimum=10.0,
                maximum=360.0,
                step=5.0,
            ),
        },
        "entities": {
            **_control_entities("Switch or state entity for the washing machine."),
            "cycle_state_entity": _entity(
                "Cycle running state",
                purpose="axis_categorical",
                description="Optional switch or sensor that says when a cycle is active.",
            ),
        },
    },
    {
        "id": "clothes_dryer_vented",
        "label": "Vented clothes dryer",
        "description": (
            "A batch clothes dryer with a heating element, drum motor and blower. Hot moist air is "
            "exhausted outside, carrying most of the electrical heat with it. Drawing replacement air "
            "from outside can make the net effect on the house a heat loss."
        ),
        "energy_profile": "cycle",
        "heat_profile": "vented_dryer",
        "heat_source": False,
        "power": _dryer_power(
            running_w=3000.0,
            surge_w=600.0,
            stages=[
                ("heat", "Heating", 4500.0, 1200.0),
                ("tumble", "Tumbling", 350.0, 1800.0),
                ("cool_down", "Cool-down", 250.0, 600.0),
            ],
            period_s=3600.0,
        ),
        "parameters": {
            "cycle_duration_minutes": _parameter(
                "Typical cycle length",
                default=60.0,
                description="Approximate run time of one full drying program.",
                unit="min",
                minimum=10.0,
                maximum=360.0,
                step=5.0,
            ),
            "exhaust_destination": _parameter(
                "Exhaust destination",
                kind="select",
                default="outside",
                description="Where the hot moist exhaust air goes. Exhausting into the room adds heat and moisture.",
                options=["outside", "room"],
            ),
            "heat_fraction": _parameter(
                "Heat to room share",
                default=0.2,
                description=(
                    "Share of electrical input left in the room before replacement-air losses. "
                    "Exhausting room air can make the net effect a heat loss."
                ),
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
        },
        "entities": {
            **_control_entities("Switch or state entity for the clothes dryer."),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
            "cycle_state_entity": _entity(
                "Cycle running state",
                purpose="axis_categorical",
                description="Optional switch or sensor that says when a drying cycle is active.",
            ),
        },
    },
    {
        "id": "clothes_dryer_condenser",
        "label": "Condensing clothes dryer",
        "description": (
            "A batch electric clothes dryer that recirculates air through a condenser. The heating "
            "element and motor consume electricity, most heat stays indoors, and moisture is drained "
            "or collected in a tank. A tank left indoors returns that moisture to the room."
        ),
        "energy_profile": "cycle",
        "heat_profile": "condensing_dryer",
        "heat_source": True,
        "power": _dryer_power(
            running_w=2500.0,
            surge_w=600.0,
            stages=[
                ("heat", "Heating", 3500.0, 1500.0),
                ("tumble", "Tumbling", 350.0, 2100.0),
                ("cool_down", "Cool-down", 250.0, 600.0),
            ],
            period_s=4200.0,
        ),
        "parameters": {
            "cycle_duration_minutes": _parameter(
                "Typical cycle length",
                default=70.0,
                description="Approximate run time of one full drying program.",
                unit="min",
                minimum=10.0,
                maximum=360.0,
                step=5.0,
            ),
            "heat_fraction": _parameter(
                "Heat to room share",
                default=0.95,
                description="Share of electrical input retained as room heat. Condensing moisture returns its heat indoors.",
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
            "moisture_destination": _parameter(
                "Moisture destination",
                kind="select",
                default="drain",
                description="Where condensed water goes. A tank left indoors returns moisture to the room.",
                options=["drain", "tank"],
            ),
        },
        "entities": {
            **_control_entities("Switch or state entity for the clothes dryer."),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
            "cycle_state_entity": _entity(
                "Cycle running state",
                purpose="axis_categorical",
                description="Optional switch or sensor that says when a drying cycle is active.",
            ),
        },
    },
    {
        "id": "clothes_dryer_heat_pump",
        "label": "Heat-pump clothes dryer",
        "description": (
            "A batch clothes dryer with a compressor and fans. It recovers heat inside the drying "
            "loop, so its drying efficiency is not a space-heating COP. Most electrical input becomes "
            "room heat, and moisture is drained or collected in a tank."
        ),
        "energy_profile": "cycle",
        "heat_profile": "heat_pump_dryer",
        "heat_source": True,
        "power": _dryer_power(
            running_w=700.0,
            surge_w=600.0,
            stages=[
                ("heat", "Heating", 900.0, 2700.0),
                ("tumble", "Tumbling", 500.0, 2700.0),
                ("cool_down", "Cool-down", 300.0, 600.0),
            ],
            period_s=6000.0,
        ),
        "parameters": {
            "cycle_duration_minutes": _parameter(
                "Typical cycle length",
                default=100.0,
                description="Approximate run time of one full drying program.",
                unit="min",
                minimum=10.0,
                maximum=360.0,
                step=5.0,
            ),
            "heat_fraction": _parameter(
                "Heat to room share",
                default=0.95,
                description=(
                    "Share of electrical input retained as room heat. Drying performance is not a "
                    "space-heating COP."
                ),
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
            "moisture_destination": _parameter(
                "Moisture destination",
                kind="select",
                default="drain",
                description="Where condensed water goes. A tank left indoors returns moisture to the room.",
                options=["drain", "tank"],
            ),
        },
        "entities": {
            **_control_entities("Switch or state entity for the clothes dryer."),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
            "cycle_state_entity": _entity(
                "Cycle running state",
                purpose="axis_categorical",
                description="Optional switch or sensor that says when a drying cycle is active.",
            ),
        },
    },
    {
        "id": "dehumidifier_refrigerative",
        "label": "Refrigerative dehumidifier",
        "description": (
            "A compressor-driven dehumidifier with a fan. The compressor cycles on a humidistat, "
            "condenses water from the air and rejects electrical input plus condensation heat into "
            "the room. Moisture is drained or collected in a tank."
        ),
        "energy_profile": "cycling_compressor",
        "heat_profile": "refrigerative_dehumidifier",
        "heat_source": True,
        "power": _refrigerative_dehumidifier_power(period_s=1800.0, duty=0.5),
        "parameters": {
            "running_power_w": _parameter(
                "Dehumidifying power",
                default=250.0,
                description="Typical electrical input while the compressor and fan run.",
                unit="W",
                minimum=0.0,
                maximum=10000.0,
                step=10.0,
            ),
            "heat_fraction": _parameter(
                "Heat to room share",
                default=1.0,
                description=(
                    "Share of electrical input rejected into the room. Condensing water also releases "
                    "latent heat from the air."
                ),
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
            "moisture_removal_l_per_hour": _parameter(
                "Moisture removal",
                default=1.5,
                description="Typical water removed while the compressor is running.",
                unit="L/h",
                minimum=0.0,
                maximum=20.0,
                step=0.1,
            ),
            "compressor_duty": _parameter(
                "Typical compressor duty",
                default=0.5,
                description="Average running fraction used before measured history exists.",
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
            "cycling_period_minutes": _parameter(
                "Typical cycle period",
                default=30.0,
                description="Approximate full on/off cycle length for transient heat and moisture timing.",
                unit="min",
                minimum=1.0,
                maximum=240.0,
                step=1.0,
            ),
            "moisture_destination": _parameter(
                "Moisture destination",
                kind="select",
                default="drain",
                description="Where condensed water goes. A tank left indoors returns moisture to the room.",
                options=["drain", "tank"],
            ),
        },
        "entities": {
            **_control_entities("Dehumidifier switch or state entity."),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
            "compressor_entity": _entity(
                "Compressor running state",
                purpose="axis_categorical",
                description="Optional switch or sensor that says when the compressor is running.",
            ),
        },
    },
    {
        "id": "dehumidifier_desiccant",
        "label": "Desiccant dehumidifier",
        "description": (
            "A heater, rotor motor and fans that dry process air with a desiccant wheel. Process air "
            "returns warmer and drier to the room, while warm moist regeneration air must exhaust "
            "outside. Only part of the electrical input becomes room heat."
        ),
        "energy_profile": "on_off",
        "heat_profile": "desiccant_dehumidifier",
        "heat_source": True,
        "power": _desiccant_dehumidifier_power(),
        "parameters": {
            "running_power_w": _parameter(
                "Regenerating power",
                default=600.0,
                description="Typical electrical input while the heater, rotor and fans run.",
                unit="W",
                minimum=0.0,
                maximum=10000.0,
                step=10.0,
            ),
            "heat_fraction": _parameter(
                "Heat to room share",
                default=0.6,
                description=(
                    "Share of electrical input left in the room. The rest leaves with the warm, "
                    "moist regeneration exhaust."
                ),
                unit="ratio",
                minimum=0.0,
                maximum=1.0,
                step=0.05,
            ),
            "moisture_removal_l_per_hour": _parameter(
                "Moisture removal",
                default=0.7,
                description="Typical water removed while the desiccant unit is regenerating.",
                unit="L/h",
                minimum=0.0,
                maximum=20.0,
                step=0.1,
            ),
        },
        "entities": {
            **_control_entities("Desiccant dehumidifier switch or state entity."),
            "energy_entity": _entity("Energy sensor", purpose="energy"),
        },
    },
    {
        "id": "on_off_load",
        "label": "On/off device",
        "description": "A general device with a simple on and off state and no stored program.",
        "energy_profile": "on_off",
        "heat_profile": "none",
        "heat_source": False,
        "power": {
            "profile": "on_off",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state(
                    "standby",
                    "Standby",
                    typical_w_param="typical_standby_w",
                    roles=["standby"],
                    levels=["standby"],
                ),
                _state(
                    "running",
                    "Running",
                    typical_w_param="typical_on_w",
                    roles=["on"],
                    levels=["on"],
                ),
            ],
            "default_plan": "step",
            "test_plans": [
                _plan(
                    "step",
                    "Automatic on/off steps",
                    "step",
                    automated=True,
                    description="Switch off and on in short repeated steps and measure each change.",
                    repeats=3,
                    settle_s=3,
                    record_s=20,
                    min_off_s=5,
                    max_on_s=60,
                    cooldown_s=5,
                ),
                _plan(
                    "guided_step",
                    "Guided manual steps",
                    "guided",
                    description="Follow prompts to turn the device off and on.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Turn the device off and leave it off.",
                            "state": "off",
                            "record_s": 15,
                        },
                        {
                            "id": "on",
                            "label": "On",
                            "prompt": "Turn the device on and leave it running.",
                            "state": "on",
                            "record_s": 30,
                        },
                    ],
                ),
                _plan(
                    "observe",
                    "Watch normal use",
                    "observe",
                    description="Record normal on and off changes without switching the device.",
                    duration_s=1800,
                ),
            ],
        },
        "parameters": {
            "typical_on_w": _parameter(
                "Typical running power",
                default=100.0,
                unit="W",
                minimum=0.0,
                maximum=100000.0,
                step=10.0,
            ),
            "typical_standby_w": _parameter(
                "Typical standby power",
                default=0.0,
                unit="W",
                minimum=0.0,
                maximum=10000.0,
                step=0.5,
            ),
        },
        "entities": _control_entities(),
    },
    {
        "id": "dimmable_light",
        "label": "Dimmable light",
        "description": "A light with brightness levels. Measure each level to map brightness to power.",
        "energy_profile": "settings",
        "heat_profile": "none",
        "heat_source": False,
        "power": {
            "profile": "settings",
            "states": [
                _state("brightness_0", "0%", typical_w=0.0, roles=["off"], levels=[0], typical_w_ratio=0.0),
                _state("brightness_25", "25%", roles=["on"], levels=[25], typical_w_ratio=0.25),
                _state("brightness_50", "50%", roles=["on"], levels=[50], typical_w_ratio=0.5),
                _state("brightness_75", "75%", roles=["on"], levels=[75], typical_w_ratio=0.75),
                _state("brightness_100", "100%", roles=["on"], levels=[100], typical_w_ratio=1.0),
            ],
            "default_plan": "step_levels",
            "test_plans": [
                _plan(
                    "step_levels",
                    "Automatic brightness steps",
                    "step",
                    automated=True,
                    description="Step through brightness levels and measure each stable level.",
                    levels=[0, 25, 50, 75, 100],
                    level_domain="light",
                    level_unit="percent",
                    settle_s=2,
                    record_s=15,
                ),
                _plan(
                    "guided_levels",
                    "Guided manual levels",
                    "guided",
                    description="Follow prompts to set brightness to off and full.",
                    steps=[
                        {
                            "id": "off",
                            "label": "0%",
                            "prompt": "Turn the light off.",
                            "state": "off",
                            "record_s": 15,
                        },
                        {
                            "id": "full",
                            "label": "100%",
                            "prompt": "Set the light to full brightness.",
                            "state": "on",
                            "record_s": 30,
                        },
                    ],
                ),
                _plan(
                    "observe",
                    "Watch normal use",
                    "observe",
                    description="Record normal brightness changes without switching the light.",
                    duration_s=900,
                ),
            ],
        },
        "parameters": {
            "typical_full_power_w": _parameter(
                "Typical full brightness power",
                default=10.0,
                unit="W",
                minimum=0.0,
                maximum=10000.0,
                step=0.5,
            ),
        },
        "entities": _control_entities("Light entity with brightness control."),
    },
    {
        "id": "variable_speed_pump_fan",
        "label": "Variable-speed pump or fan",
        "description": "A motor with selectable speed settings. Measure each setting separately.",
        "energy_profile": "variable_speed",
        "heat_profile": "none",
        "heat_source": False,
        "power": {
            "profile": "settings",
            "states": [
                _state("speed_0", "Off", typical_w=0.0, roles=["off"], levels=[0], typical_w_ratio=0.0),
                _state("speed_33", "Low", roles=["on"], levels=[33], typical_w_ratio=0.33),
                _state("speed_66", "Medium", roles=["on"], levels=[66], typical_w_ratio=0.66),
                _state("speed_100", "High", roles=["on"], levels=[100], typical_w_ratio=1.0),
            ],
            "default_plan": "step_levels",
            "test_plans": [
                _plan(
                    "step_levels",
                    "Automatic speed steps",
                    "step",
                    automated=True,
                    description="Step through speed settings and measure each stable level.",
                    levels=[0, 33, 66, 100],
                    level_domain="fan",
                    level_unit="percent",
                    settle_s=5,
                    record_s=30,
                ),
                _plan(
                    "guided_levels",
                    "Guided manual levels",
                    "guided",
                    description="Follow prompts to stop the motor and run it at high speed.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Turn the pump or fan off.",
                            "state": "off",
                            "record_s": 15,
                        },
                        {
                            "id": "high",
                            "label": "High",
                            "prompt": "Set the pump or fan to its highest speed.",
                            "state": "on",
                            "record_s": 30,
                        },
                    ],
                ),
                _plan(
                    "observe",
                    "Watch normal use",
                    "observe",
                    description="Record normal speed changes without switching the motor.",
                    duration_s=1800,
                ),
            ],
        },
        "parameters": {
            "typical_full_power_w": _parameter(
                "Typical full speed power",
                default=60.0,
                unit="W",
                minimum=0.0,
                maximum=100000.0,
                step=5.0,
            ),
        },
        "entities": _control_entities("Fan or switch entity for the pump or fan."),
    },
    {
        "id": "resistive_heater",
        "label": "Resistive heater",
        "description": "An electric resistance heater, oven or other heating element.",
        "energy_profile": "on_off",
        "heat_profile": "none",
        "heat_source": False,
        "power": {
            "profile": "on_off",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state(
                    "heating",
                    "Heating",
                    typical_w_param="heating_power_w",
                    roles=["on"],
                    levels=["on"],
                ),
            ],
            "surge": {"typical_w": 0.0, "duration_s": 0.0},
            "default_plan": "step",
            "test_plans": [
                _plan(
                    "step",
                    "Automatic on/off steps",
                    "step",
                    automated=True,
                    description="Switch off and on in short steps and measure both states.",
                    repeats=2,
                    settle_s=5,
                    record_s=30,
                    min_off_s=10,
                    max_on_s=60,
                    cooldown_s=10,
                ),
                _plan(
                    "guided_step",
                    "Guided manual steps",
                    "guided",
                    description="Follow prompts to switch the heater off and on.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Turn the heater off.",
                            "state": "off",
                            "record_s": 15,
                        },
                        {
                            "id": "heating",
                            "label": "Heating",
                            "prompt": "Turn the heater on and leave it running.",
                            "state": "on",
                            "record_s": 30,
                        },
                    ],
                ),
                _plan(
                    "observe",
                    "Watch normal use",
                    "observe",
                    description="Record normal heating cycles without switching the heater.",
                    duration_s=1800,
                ),
            ],
        },
        "parameters": {
            "heating_power_w": _parameter(
                "Heating input power",
                default=1500.0,
                unit="W",
                minimum=0.0,
                maximum=100000.0,
                step=50.0,
            ),
        },
        "entities": _control_entities(),
    },
    {
        "id": "computer_or_storage",
        "label": "Computer, server or storage",
        "description": (
            "A device that can lose data if power is cut. Observe it or use normal shutdown "
            "steps by hand. Never cut power automatically."
        ),
        "energy_profile": "standby",
        "heat_profile": "none",
        "heat_source": False,
        "power": {
            "profile": "standby",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state(
                    "standby",
                    "Standby or sleep",
                    typical_w_param="typical_standby_w",
                    roles=["standby"],
                    levels=["standby"],
                ),
                _state(
                    "running",
                    "Running",
                    typical_w_param="typical_on_w",
                    roles=["on"],
                    levels=["on"],
                ),
            ],
            "default_plan": "observe",
            "test_plans": [
                _plan(
                    "observe",
                    "Watch normal use",
                    "observe",
                    description="Record normal running and sleep without changing anything.",
                    duration_s=1800,
                ),
                _plan(
                    "guided_standby",
                    "Guided normal shutdown",
                    "guided",
                    description="Use the normal shutdown menu, then measure standby and running.",
                    steps=[
                        {
                            "id": "standby",
                            "label": "Standby",
                            "prompt": "Shut the device down normally and leave it plugged in and idle.",
                            "state": "off",
                            "record_s": 30,
                        },
                        {
                            "id": "running",
                            "label": "Running",
                            "prompt": "Start the device normally and leave it running.",
                            "state": "on",
                            "record_s": 60,
                        },
                    ],
                ),
            ],
        },
        "parameters": {
            "typical_on_w": _parameter(
                "Typical running power",
                default=60.0,
                unit="W",
                minimum=0.0,
                maximum=100000.0,
                step=5.0,
            ),
            "typical_standby_w": _parameter(
                "Typical standby power",
                default=3.0,
                unit="W",
                minimum=0.0,
                maximum=10000.0,
                step=0.5,
            ),
        },
        "entities": _control_entities("Computer, NAS or server state entity."),
    },
    {
        "id": "electronics_standby",
        "label": "Electronics with standby",
        "description": "A television, monitor or appliance with a remote and a standby draw.",
        "energy_profile": "standby",
        "heat_profile": "none",
        "heat_source": False,
        "power": {
            "profile": "standby",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state(
                    "standby",
                    "Standby",
                    typical_w_param="typical_standby_w",
                    roles=["standby"],
                    levels=["standby"],
                ),
                _state(
                    "running",
                    "On",
                    typical_w_param="typical_on_w",
                    roles=["on"],
                    levels=["on"],
                ),
            ],
            "default_plan": "step",
            "test_plans": [
                _plan(
                    "step",
                    "Automatic standby and on steps",
                    "step",
                    automated=True,
                    description="Switch between standby and on and measure both states.",
                    repeats=2,
                    settle_s=3,
                    record_s=20,
                    min_off_s=5,
                    max_on_s=60,
                    cooldown_s=5,
                ),
                _plan(
                    "guided_step",
                    "Guided manual steps",
                    "guided",
                    description="Follow prompts to put the device in standby and turn it on.",
                    steps=[
                        {
                            "id": "standby",
                            "label": "Standby",
                            "prompt": "Put the device in standby and leave it off.",
                            "state": "off",
                            "record_s": 15,
                        },
                        {
                            "id": "running",
                            "label": "On",
                            "prompt": "Turn the device on and leave it running.",
                            "state": "on",
                            "record_s": 30,
                        },
                    ],
                ),
                _plan(
                    "observe",
                    "Watch normal use",
                    "observe",
                    description="Record normal standby and on changes without switching the device.",
                    duration_s=1800,
                ),
            ],
        },
        "parameters": {
            "typical_on_w": _parameter(
                "Typical on power",
                default=30.0,
                unit="W",
                minimum=0.0,
                maximum=100000.0,
                step=1.0,
            ),
            "typical_standby_w": _parameter(
                "Typical standby power",
                default=5.0,
                unit="W",
                minimum=0.0,
                maximum=10000.0,
                step=0.5,
            ),
        },
        "entities": _control_entities(),
    },
    {
        "id": "ev_charger",
        "label": "EV charger",
        "description": "An electric vehicle charger with an on and off control.",
        "energy_profile": "on_off",
        "heat_profile": "none",
        "heat_source": False,
        "power": {
            "profile": "on_off",
            "states": [
                _state("off", "Off", typical_w=0.0, roles=["off"], levels=["off"]),
                _state(
                    "charging",
                    "Charging",
                    typical_w_param="typical_charging_power_w",
                    roles=["on"],
                    levels=["on"],
                ),
            ],
            "default_plan": "step",
            "test_plans": [
                _plan(
                    "step",
                    "Automatic charging step",
                    "step",
                    automated=True,
                    description="Switch charging on for one short measured step and then off.",
                    repeats=1,
                    settle_s=5,
                    record_s=60,
                    min_off_s=10,
                    max_on_s=60,
                    cooldown_s=10,
                ),
                _plan(
                    "guided_step",
                    "Guided manual steps",
                    "guided",
                    description="Follow prompts to start and stop charging.",
                    steps=[
                        {
                            "id": "off",
                            "label": "Off",
                            "prompt": "Stop charging and leave the charger off.",
                            "state": "off",
                            "record_s": 15,
                        },
                        {
                            "id": "charging",
                            "label": "Charging",
                            "prompt": "Start charging and leave it on.",
                            "state": "on",
                            "record_s": 30,
                        },
                    ],
                ),
                _plan(
                    "observe",
                    "Watch normal charging",
                    "observe",
                    description="Record a normal charging session without switching the charger.",
                    duration_s=1800,
                ),
            ],
        },
        "parameters": {
            "typical_charging_power_w": _parameter(
                "Typical charging power",
                default=7200.0,
                unit="W",
                minimum=0.0,
                maximum=100000.0,
                step=100.0,
            ),
        },
        "entities": _control_entities("Charger switch or charging state entity."),
    },
]

_BY_ID = {item["id"]: item for item in CATEGORY_DEFINITIONS}


def _resolve_power(power: Any, params: Mapping[str, Any]) -> dict[str, Any]:
    """Resolve parameter references in a device type power block."""
    if not isinstance(power, Mapping):
        return {
            "profile": "on_off",
            "states": [],
            "default_plan": "observe",
            "test_plans": [],
        }
    resolved = copy.deepcopy(dict(power))
    states: list[dict[str, Any]] = []
    for raw_state in resolved.get("states") or []:
        state = dict(raw_state)
        typical = state.get("typical_w")
        param_name = state.pop("typical_w_param", None)
        ratio = state.pop("typical_w_ratio", None)
        base: float | None = None
        if isinstance(param_name, str):
            base = to_float(params.get(param_name))
        elif ratio is not None:
            base = to_float(params.get("typical_full_power_w"))
        if base is not None:
            typical = base * float(ratio if ratio is not None else 1.0)
        state["typical_w"] = typical
        states.append(state)
    resolved["states"] = states
    cycle = resolved.get("cycle")
    if isinstance(cycle, Mapping):
        cycle_data = dict(cycle)
        period_param = cycle_data.pop("period_minutes_param", None)
        if isinstance(period_param, str):
            minutes = to_float(params.get(period_param))
            if minutes is not None:
                cycle_data["typical_period_s"] = minutes * 60.0
        duty_param = cycle_data.pop("duty_param", None)
        if isinstance(duty_param, str):
            duty = to_float(params.get(duty_param))
            if duty is not None:
                cycle_data["typical_duty"] = duty
        resolved["cycle"] = cycle_data
    return resolved


def _public_definition(item: Mapping[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(dict(item))
    defaults = {
        key: schema.get("default")
        for key, schema in (item.get("parameters") or {}).items()
        if isinstance(schema, Mapping)
    }
    result["power"] = _resolve_power(item.get("power"), defaults)
    return result


def list_category_definitions() -> dict[str, Any]:
    """Return a copy of the category library for the panel."""
    return {
        "library_version": CATEGORY_LIBRARY_VERSION,
        "categories": [_public_definition(item) for item in CATEGORY_DEFINITIONS],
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
    result["power"] = _resolve_power(definition.get("power"), normalized["params"])
    return result
