"""Declarative automation catalog and Home Assistant config builders.

Pure core: no Home Assistant imports. Every catalog path has a declared
compatibility contract, option schema, helper requirement, savings model and
safety policy. Builders accept explicit entity bindings so the panel, websocket
API and MCP tools can pre-map a proposal and let the user change the mapping.
"""

from __future__ import annotations

import copy
import hashlib
import itertools
from collections.abc import Mapping
from typing import Any

from .automations import AUTOMATION_ALIAS_PREFIX, AUTOMATION_ID_PREFIX

CATALOG_VERSION = 1

CONFIDENCE_STRONG = "strong"
CONFIDENCE_LIKELY = "likely"
CONFIDENCE_POSSIBLE = "possible"
CONFIDENCE_REVIEW = "needs_review"

DIRECT = "direct"
SHIFT = "shift"
OPTIMIZE = "optimize"
ADVISORY = "advisory"

SAVINGS_IDLE = "idle_baseline"
SAVINGS_RUNTIME = "runtime_avoided"
SAVINGS_COST = "cost_shift"
SAVINGS_SOLAR = "solar_self_consumption"
SAVINGS_THERMAL = "thermal_energy_and_cost_shift"
SAVINGS_DEMAND = "demand_reduction"
SAVINGS_ARBITRAGE = "arbitrage"
SAVINGS_ADVISORY = "advisory"
SAVINGS_BEHAVIORAL = "behavioral_prompt"
SAVINGS_NONE = "none"

CONTROLLABLE_DOMAINS = (
    "switch",
    "input_boolean",
    "light",
    "fan",
    "water_heater",
    "humidifier",
)
GENERIC_TARGET_DOMAINS = CONTROLLABLE_DOMAINS + ("climate", "number", "select")

KIND_METADATA: dict[str, dict[str, Any]] = {
    "standby_cutoff": {
        "family": DIRECT,
        "title": "Cut standby power",
        "description": "Turn a linked target off after a device reports an off or standby state.",
        "target_domains": ("switch", "input_boolean", "light", "fan"),
        "savings_model": SAVINGS_IDLE,
    },
    "idle_cutoff": {
        "family": DIRECT,
        "title": "Cut idle power",
        "description": "Turn off a load after its power sensor stays below a threshold.",
        "target_domains": ("switch", "input_boolean", "light", "fan"),
        "savings_model": SAVINGS_IDLE,
    },
    "occupancy_auto_off": {
        "family": DIRECT,
        "title": "Turn loads off when the area is empty",
        "description": "Use direct presence or inferred activity to turn off lights and plug loads.",
        "target_domains": ("light", "switch", "input_boolean", "fan"),
        "savings_model": SAVINGS_RUNTIME,
    },
    "max_runtime": {
        "family": DIRECT,
        "title": "Limit continuous run time",
        "description": "Turn a load off after a maximum continuous run time.",
        "target_domains": ("switch", "input_boolean", "light", "fan"),
        "savings_model": SAVINGS_RUNTIME,
    },
    "off_window": {
        "family": SHIFT,
        "title": "Block a load during an off window",
        "description": "Turn a load off during a configured window and restore it afterward.",
        "target_domains": ("switch", "input_boolean", "water_heater", "humidifier", "climate"),
        "savings_model": SAVINGS_COST,
    },
    "price_window_run": {
        "family": SHIFT,
        "title": "Run when electricity is cheap",
        "description": "Turn a load on below a price threshold and off above it.",
        "target_domains": ("switch", "input_boolean", "water_heater", "humidifier", "climate"),
        "savings_model": SAVINGS_COST,
    },
    "solar_surplus_run": {
        "family": OPTIMIZE,
        "title": "Run on solar surplus",
        "description": "Run a load above a surplus threshold and stop it when the surplus fades.",
        "target_domains": ("switch", "input_boolean", "water_heater", "climate", "number", "select"),
        "savings_model": SAVINGS_SOLAR,
    },
    "pool_pump_schedule": {
        "family": SHIFT,
        "title": "Schedule a pool pump",
        "description": "Run a pool pump for a daily window with a season or solar option.",
        "target_domains": ("switch", "input_boolean", "select"),
        "savings_model": SAVINGS_RUNTIME,
    },
    "ev_charge": {
        "family": OPTIMIZE,
        "title": "Manage EV charging",
        "description": "Shift EV charging to an off-peak or solar window or cap charging current.",
        "target_domains": ("switch", "input_boolean", "number", "select"),
        "savings_model": SAVINGS_COST,
    },
    "water_heater_control": {
        "family": SHIFT,
        "title": "Control a water heater",
        "description": "Manage water heating with off windows, setpoints, price, solar or Legionella guard paths.",
        "target_domains": ("water_heater", "switch", "input_boolean", "climate", "number", "select"),
        "savings_model": SAVINGS_THERMAL,
    },
    "dehumidifier_control": {
        "family": DIRECT,
        "title": "Control a dehumidifier",
        "description": "Run a dehumidifier against humidity bounds, a schedule or away mode.",
        "target_domains": ("humidifier", "fan", "switch", "input_boolean", "climate"),
        "savings_model": SAVINGS_RUNTIME,
    },
    "appliance_defer": {
        "family": SHIFT,
        "title": "Defer an appliance cycle",
        "description": "Notify or start an appliance when price or solar conditions are favourable.",
        "target_domains": ("switch", "input_boolean", "select"),
        "savings_model": SAVINGS_COST,
    },
    "cycle_complete_notify": {
        "family": ADVISORY,
        "title": "Notify when an appliance cycle ends",
        "description": "Detect a power drop after a cycle and send a notification.",
        "target_domains": (),
        "savings_model": SAVINGS_ADVISORY,
    },
    "load_shed": {
        "family": OPTIMIZE,
        "title": "Shed loads above a power threshold",
        "description": "Turn off selected loads above an aggregate power threshold and restore below a lower threshold.",
        "target_domains": ("switch", "input_boolean", "light", "fan"),
        "savings_model": SAVINGS_DEMAND,
    },
    "forgotten_load": {
        "family": ADVISORY,
        "title": "Prompt about a forgotten load",
        "description": "Notify the user when logical evidence suggests a device was left on, such as an empty area, no activity, a finished cycle, or high power while away.",
        "target_domains": ("switch", "input_boolean", "light", "fan"),
        "savings_model": SAVINGS_BEHAVIORAL,
    },
    "exterior_lighting": {
        "family": ADVISORY,
        "title": "Handle exterior lighting with sunlight times",
        "description": "Use sunrise and sunset times to prompt about or turn off exterior lights that match outdoor names, with optional presence guards.",
        "target_domains": ("light", "switch", "input_boolean"),
        "savings_model": SAVINGS_BEHAVIORAL,
    },
    "battery_dispatch": {
        "family": OPTIMIZE,
        "title": "Dispatch a battery",
        "description": "Charge from cheap or solar power and discharge at peak or during a saving event.",
        "target_domains": ("number", "select", "switch", "input_boolean"),
        "savings_model": SAVINGS_ARBITRAGE,
    },
}


def _opt(
    option_id: str,
    default: Any,
    values: list[Any],
    *,
    unit: str | None = None,
    kind: str = "number",
    label: str | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": option_id,
        "type": kind,
        "default": default,
        "values": values,
        "label": label or option_id.replace("_", " ").title(),
    }
    if unit:
        item["unit"] = unit
    return item


DWELL = _opt("dwell_minutes", 10, [1, 5, 10, 15, 30, 60], unit="min", label="Idle delay")
SHORT_DWELL = _opt("dwell_minutes", 5, [1, 2, 5, 10, 15, 30], unit="min", label="Delay")
LONG_DWELL = _opt("dwell_minutes", 15, [5, 10, 15, 30, 60, 120], unit="min", label="Empty delay")
THRESHOLD_W = _opt(
    "threshold_w",
    5.0,
    [1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 250.0, 500.0, 1000.0],
    unit="W",
    label="Power threshold",
)
MAX_RUNTIME = _opt("max_minutes", 60, [15, 30, 60, 120, 240, 480], unit="min", label="Maximum run time")
WINDOW_START = _opt("start_time", "22:00", ["20:00", "21:00", "22:00", "23:00", "00:00"], kind="time", label="Start time")
WINDOW_END = _opt("end_time", "06:00", ["04:00", "05:00", "06:00", "07:00", "08:00"], kind="time", label="End time")
SUNRISE_OFFSET = _opt("sunrise_offset_minutes", 0, [-60, -30, 0, 15, 30, 60], unit="min", label="Minutes from sunrise")
SUNSET_OFFSET = _opt("sunset_offset_minutes", 0, [-60, -30, 0, 15, 30, 60], unit="min", label="Minutes from sunset")
PRICE_THRESHOLD = _opt(
    "price_threshold",
    0.12,
    [0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.30],
    label="Price threshold",
)
PRICE_MARGIN = _opt("price_margin", 0.02, [0.0, 0.01, 0.02, 0.05, 0.10], label="Price margin")
SOLAR_MARGIN_W = _opt(
    "surplus_threshold_w",
    1500.0,
    [200.0, 500.0, 1000.0, 1500.0, 2500.0, 4000.0],
    unit="W",
    label="Surplus threshold",
)
SOLAR_STOP_W = _opt("stop_threshold_w", 200.0, [0.0, 100.0, 200.0, 500.0, 1000.0], unit="W", label="Stop threshold")
HYSTERESIS_W = _opt("hysteresis_w", 150.0, [0.0, 50.0, 100.0, 200.0, 500.0], unit="W", label="Hysteresis")
HUMIDITY_HIGH = _opt("high_humidity", 60.0, [50.0, 55.0, 60.0, 65.0, 70.0], unit="%", label="High humidity")
HUMIDITY_LOW = _opt("low_humidity", 45.0, [35.0, 40.0, 45.0, 50.0, 55.0], unit="%", label="Low humidity")
MIN_RUN = _opt("min_run_minutes", 10, [0, 5, 10, 15, 30], unit="min", label="Minimum run")
MAX_OFF = _opt("max_off_minutes", 120, [30, 60, 120, 240, 480], unit="min", label="Maximum off time")
SETPOINT = _opt("target_temperature", 50.0, [45.0, 48.0, 50.0, 52.0, 55.0, 60.0], label="Target temperature")
LEGIONELLA_TEMP = _opt("legionella_temperature", 60.0, [55.0, 60.0, 65.0, 70.0], label="Legionella temperature")
KEEP_TEMP = _opt("keep_temperature", 50.0, [45.0, 48.0, 50.0, 52.0, 55.0], label="Normal temperature")
MAX_DAILY = _opt("max_daily_hours", 8.0, [2.0, 4.0, 6.0, 8.0, 12.0, 24.0], unit="h", label="Daily run limit")
RUNTIME_HOURS = _opt("daily_hours", 8.0, [2.0, 4.0, 6.0, 8.0, 12.0], unit="h", label="Daily run time")
CURRENT_LIMIT = _opt("max_current", 16.0, [6.0, 8.0, 10.0, 13.0, 16.0, 32.0], unit="A", label="Current limit")
SOC_MIN = _opt("soc_min", 20.0, [10.0, 20.0, 30.0, 40.0], unit="%", label="Minimum state of charge")
SOC_MAX = _opt("soc_max", 90.0, [70.0, 80.0, 90.0, 95.0, 100.0], unit="%", label="Maximum state of charge")
RESTORE = _opt("restore_mode", "previous", ["previous", "on", "off"], kind="select", label="Restore mode")
SHED_STAGES = _opt("stages", 2, [1, 2, 3, 4], kind="number", label="Shed stages")


def _path_spec(
    path_id: str,
    kind: str,
    variant: str,
    *,
    roles: list[str],
    options: list[dict[str, Any]],
    helpers: list[str] | None = None,
    savings: str | None = None,
    safety: list[str] | None = None,
    multi_targets: bool = False,
    title: str | None = None,
    description: str | None = None,
    buildable: bool = True,
) -> dict[str, Any]:
    meta = KIND_METADATA[kind]
    return {
        "id": path_id,
        "kind": kind,
        "variant": variant,
        "family": meta["family"],
        "title": title or f"{meta['title']} ({variant.replace('_', ' ')})",
        "description": description or meta["description"],
        "roles": roles,
        "multi_targets": multi_targets,
        "options": options,
        "helpers": helpers or [],
        "savings_model": savings or meta["savings_model"],
        "safety": safety or [],
        "target_domains": list(meta.get("target_domains", ())),
        "buildable": buildable,
    }


PATH_SPECS: list[dict[str, Any]] = [
    _path_spec(
        "standby_cutoff.off_level",
        "standby_cutoff",
        "off_level",
        roles=["state_source", "target"],
        options=[DWELL, RESTORE],
        savings=SAVINGS_IDLE,
    ),
    _path_spec(
        "idle_cutoff.power_threshold",
        "idle_cutoff",
        "power_threshold",
        roles=["power_sensor", "target"],
        options=[DWELL, THRESHOLD_W, RESTORE],
        savings=SAVINGS_IDLE,
    ),
    _path_spec(
        "idle_cutoff.cycle_end",
        "idle_cutoff",
        "cycle_end",
        roles=["power_sensor", "target"],
        options=[DWELL, THRESHOLD_W, RESTORE],
        savings=SAVINGS_RUNTIME,
    ),
    _path_spec(
        "occupancy_auto_off.direct_presence",
        "occupancy_auto_off",
        "direct_presence",
        roles=["presence", "target"],
        options=[LONG_DWELL, RESTORE],
        multi_targets=True,
        savings=SAVINGS_RUNTIME,
        safety=["keep_critical_loads", "allow_manual_override"],
    ),
    _path_spec(
        "occupancy_auto_off.inferred_presence",
        "occupancy_auto_off",
        "inferred_presence",
        roles=["presence", "target"],
        options=[LONG_DWELL, RESTORE, _opt("require_any", True, [True, False], kind="boolean", label="Any activity keeps occupied")],
        multi_targets=True,
        savings=SAVINGS_RUNTIME,
        safety=["inferred_presence_is_weak", "allow_manual_override"],
    ),
    _path_spec(
        "occupancy_auto_off.mixed_presence",
        "occupancy_auto_off",
        "mixed_presence",
        roles=["direct_presence", "inferred_presence", "target"],
        options=[LONG_DWELL, RESTORE],
        multi_targets=True,
        savings=SAVINGS_RUNTIME,
        safety=["inferred_presence_is_weak", "allow_manual_override"],
    ),
    _path_spec(
        "max_runtime.continuous",
        "max_runtime",
        "continuous",
        roles=["target"],
        options=[MAX_RUNTIME, RESTORE],
        savings=SAVINGS_RUNTIME,
        safety=["not_for_critical_loads"],
    ),
    _path_spec(
        "off_window.fixed",
        "off_window",
        "fixed",
        roles=["target"],
        options=[WINDOW_START, WINDOW_END, MAX_OFF, RESTORE],
        multi_targets=True,
        savings=SAVINGS_COST,
        safety=["restore_after_window"],
    ),
    _path_spec(
        "off_window.price_block",
        "off_window",
        "price_block",
        roles=["price_sensor", "target"],
        options=[PRICE_THRESHOLD, MAX_OFF, RESTORE],
        multi_targets=True,
        savings=SAVINGS_COST,
        safety=["restore_after_window"],
    ),
    _path_spec(
        "price_window_run.cheapest_hours",
        "price_window_run",
        "cheapest_hours",
        roles=["price_sensor", "target"],
        options=[_opt("duration_hours", 2.0, [1.0, 2.0, 3.0, 4.0, 6.0], unit="h", label="Run duration"), PRICE_MARGIN, MAX_DAILY, RESTORE],
        helpers=["schedule"],
        savings=SAVINGS_COST,
        safety=["deadline_guard"],
    ),
    _path_spec(
        "price_window_run.below_threshold",
        "price_window_run",
        "below_threshold",
        roles=["price_sensor", "target"],
        options=[PRICE_THRESHOLD, PRICE_MARGIN, MAX_DAILY, RESTORE],
        savings=SAVINGS_COST,
    ),
    _path_spec(
        "solar_surplus_run.threshold",
        "solar_surplus_run",
        "threshold",
        roles=["surplus_sensor", "target"],
        options=[SOLAR_MARGIN_W, SOLAR_STOP_W, HYSTERESIS_W, MIN_RUN, RESTORE],
        savings=SAVINGS_SOLAR,
        safety=["hysteresis", "max_daily_limit"],
    ),
    _path_spec(
        "solar_surplus_run.dynamic_current",
        "solar_surplus_run",
        "dynamic_current",
        roles=["surplus_sensor", "current_target"],
        options=[SOLAR_MARGIN_W, HYSTERESIS_W, CURRENT_LIMIT, MIN_RUN],
        helpers=["input_number"],
        savings=SAVINGS_SOLAR,
        safety=["hysteresis", "current_bounds"],
    ),
    _path_spec(
        "pool_pump_schedule.daily_runtime",
        "pool_pump_schedule",
        "daily_runtime",
        roles=["target"],
        options=[WINDOW_START, WINDOW_END, RUNTIME_HOURS, _opt("season_mode", "always", ["always", "summer", "winter"], kind="select", label="Season mode")],
        savings=SAVINGS_RUNTIME,
        safety=["minimum_turnover"],
    ),
    _path_spec(
        "pool_pump_schedule.solar_window",
        "pool_pump_schedule",
        "solar_window",
        roles=["surplus_sensor", "target"],
        options=[SOLAR_MARGIN_W, SOLAR_STOP_W, RUNTIME_HOURS, MAX_DAILY],
        savings=SAVINGS_SOLAR,
        safety=["minimum_turnover", "hysteresis"],
    ),
    _path_spec(
        "ev_charge.off_peak",
        "ev_charge",
        "off_peak",
        roles=["target"],
        options=[WINDOW_START, WINDOW_END, MAX_DAILY, RESTORE],
        savings=SAVINGS_COST,
        safety=["departure_deadline", "circuit_limit"],
    ),
    _path_spec(
        "ev_charge.solar",
        "ev_charge",
        "solar",
        roles=["surplus_sensor", "target"],
        options=[SOLAR_MARGIN_W, HYSTERESIS_W, MIN_RUN, SOC_MAX, MAX_DAILY],
        savings=SAVINGS_SOLAR,
        safety=["departure_deadline", "hysteresis"],
    ),
    _path_spec(
        "ev_charge.current_limit",
        "ev_charge",
        "current_limit",
        roles=["current_target"],
        options=[CURRENT_LIMIT, HYSTERESIS_W],
        savings=SAVINGS_COST,
        safety=["current_bounds", "circuit_limit"],
    ),
    _path_spec(
        "ev_charge.phase_switch",
        "ev_charge",
        "phase_switch",
        roles=["phase_target"],
        options=[SOLAR_MARGIN_W, HYSTERESIS_W, _opt("phases", 1, [1, 3], kind="number", label="Phases")],
        savings=SAVINGS_COST,
        safety=["phases_when_surplus"],
    ),
    _path_spec(
        "water_heater_control.off_window",
        "water_heater_control",
        "off_window",
        roles=["target"],
        options=[WINDOW_START, WINDOW_END, MAX_OFF, RESTORE],
        savings=SAVINGS_THERMAL,
        safety=["max_off_time", "legionella_guard", "freeze_protection"],
    ),
    _path_spec(
        "water_heater_control.setpoint",
        "water_heater_control",
        "setpoint",
        roles=["target", "temperature_sensor"],
        options=[SETPOINT, KEEP_TEMP, _opt("schedule_window", "night", ["always", "night", "away"], kind="select", label="Apply window")],
        savings=SAVINGS_THERMAL,
        safety=["min_temperature", "legionella_guard", "scald_guard"],
    ),
    _path_spec(
        "water_heater_control.price_window",
        "water_heater_control",
        "price_window",
        roles=["price_sensor", "target"],
        options=[PRICE_THRESHOLD, SETPOINT, MAX_OFF, KEEP_TEMP],
        savings=SAVINGS_THERMAL,
        safety=["max_off_time", "legionella_guard"],
    ),
    _path_spec(
        "water_heater_control.solar_surplus",
        "water_heater_control",
        "solar_surplus",
        roles=["surplus_sensor", "target", "temperature_sensor"],
        options=[SOLAR_MARGIN_W, HYSTERESIS_W, SETPOINT, MIN_RUN],
        savings=SAVINGS_SOLAR,
        safety=["min_temperature", "legionella_guard", "hysteresis"],
    ),
    _path_spec(
        "water_heater_control.legionella_guard",
        "water_heater_control",
        "legionella_guard",
        roles=["target", "temperature_sensor"],
        options=[LEGIONELLA_TEMP, KEEP_TEMP, _opt("weekday", "sun", ["mon", "wed", "fri", "sun"], kind="select", label="Cycle day")],
        savings=SAVINGS_NONE,
        safety=["temperature_floor", "legionella_schedule"],
    ),
    _path_spec(
        "dehumidifier_control.humidity_setpoint",
        "dehumidifier_control",
        "humidity_setpoint",
        roles=["humidity_sensor", "target"],
        options=[HUMIDITY_HIGH, HUMIDITY_LOW, MIN_RUN, MAX_OFF],
        savings=SAVINGS_RUNTIME,
        safety=["humidity_bounds", "min_run_time", "drainage_fault"],
    ),
    _path_spec(
        "dehumidifier_control.schedule",
        "dehumidifier_control",
        "schedule",
        roles=["target"],
        options=[WINDOW_START, WINDOW_END, HUMIDITY_HIGH],
        savings=SAVINGS_RUNTIME,
        safety=["max_off_time", "humidity_bounds"],
    ),
    _path_spec(
        "dehumidifier_control.away",
        "dehumidifier_control",
        "away",
        roles=["presence", "target"],
        options=[LONG_DWELL, HUMIDITY_HIGH],
        savings=SAVINGS_RUNTIME,
        safety=["humidity_bounds", "manual_override"],
    ),
    _path_spec(
        "dehumidifier_control.max_runtime",
        "dehumidifier_control",
        "max_runtime",
        roles=["target"],
        options=[MAX_RUNTIME, MIN_RUN],
        savings=SAVINGS_RUNTIME,
        safety=["max_off_time", "min_run_time"],
    ),
    _path_spec(
        "appliance_defer.notify",
        "appliance_defer",
        "notify",
        roles=["price_sensor", "notify_service"],
        options=[PRICE_THRESHOLD, _opt("deadline_hours", 8.0, [2.0, 4.0, 8.0, 12.0, 24.0], unit="h", label="Deadline")],
        savings=SAVINGS_ADVISORY,
        safety=["notify_only"],
    ),
    _path_spec(
        "appliance_defer.auto_start",
        "appliance_defer",
        "auto_start",
        roles=["price_sensor", "target"],
        options=[PRICE_THRESHOLD, _opt("cycle_hours", 2.0, [1.0, 2.0, 3.0, 4.0, 6.0], unit="h", label="Cycle duration"), MAX_DAILY],
        savings=SAVINGS_COST,
        safety=["remote_start_required", "manual_override"],
    ),
    _path_spec(
        "cycle_complete_notify.power_drop",
        "cycle_complete_notify",
        "power_drop",
        roles=["power_sensor", "notify_service"],
        options=[SHORT_DWELL, THRESHOLD_W],
        savings=SAVINGS_ADVISORY,
        safety=["notify_only"],
    ),
    _path_spec(
        "load_shed.fixed_stages",
        "load_shed",
        "fixed_stages",
        roles=["aggregate_power_sensor", "target"],
        options=[THRESHOLD_W, _opt("restore_hysteresis_w", 500.0, [200.0, 500.0, 1000.0, 1500.0], unit="W", label="Restore hysteresis"), SHED_STAGES, _opt("restore_delay_minutes", 5, [1, 5, 10, 15, 30], unit="min", label="Restore delay")],
        multi_targets=True,
        helpers=["input_number", "timer"],
        savings=SAVINGS_DEMAND,
        safety=["priority_order", "restore_delay", "hysteresis"],
    ),
    _path_spec(
        "load_shed.dynamic_threshold",
        "load_shed",
        "dynamic_threshold",
        roles=["aggregate_power_sensor", "target"],
        options=[THRESHOLD_W, SHED_STAGES, _opt("restore_delay_minutes", 5, [1, 5, 10, 15, 30], unit="min", label="Restore delay")],
        multi_targets=True,
        helpers=["input_number", "timer"],
        savings=SAVINGS_DEMAND,
        safety=["priority_order", "restore_delay", "hysteresis"],
    ),
    _path_spec(
        "forgotten_load.empty_area_prompt",
        "forgotten_load",
        "empty_area_prompt",
        roles=["presence", "target"],
        options=[LONG_DWELL, RESTORE],
        multi_targets=True,
        savings=SAVINGS_BEHAVIORAL,
        safety=["prompt_only", "allow_manual_override"],
        title="Prompt about a load left on in an empty area",
    ),
    _path_spec(
        "forgotten_load.empty_home_prompt",
        "forgotten_load",
        "empty_home_prompt",
        roles=["presence", "target"],
        options=[LONG_DWELL, RESTORE],
        multi_targets=True,
        savings=SAVINGS_BEHAVIORAL,
        safety=["prompt_only", "allow_manual_override"],
        title="Prompt about a load left on while the home is empty",
    ),
    _path_spec(
        "forgotten_load.no_activity_prompt",
        "forgotten_load",
        "no_activity_prompt",
        roles=["inferred_presence", "target"],
        options=[LONG_DWELL, _opt("require_any", True, [True, False], kind="boolean", label="Any activity keeps occupied")],
        multi_targets=True,
        savings=SAVINGS_BEHAVIORAL,
        safety=["prompt_only", "inferred_presence_is_weak"],
        title="Prompt about a load left on when activity stops",
    ),
    _path_spec(
        "forgotten_load.high_power_alone_prompt",
        "forgotten_load",
        "high_power_alone_prompt",
        roles=["power_sensor", "presence", "target"],
        options=[THRESHOLD_W, DWELL],
        savings=SAVINGS_BEHAVIORAL,
        safety=["prompt_only", "allow_manual_override"],
        title="Prompt about a high-power load when the area is empty",
    ),
    _path_spec(
        "forgotten_load.cycle_finished_prompt",
        "forgotten_load",
        "cycle_finished_prompt",
        roles=["power_sensor", "target", "notify_service"],
        options=[SHORT_DWELL, THRESHOLD_W],
        savings=SAVINGS_BEHAVIORAL,
        safety=["prompt_only"],
        title="Prompt when an appliance cycle finishes while the load is still on",
    ),
    _path_spec(
        "exterior_lighting.sunrise_prompt",
        "exterior_lighting",
        "sunrise_prompt",
        roles=["target", "notify_service"],
        options=[SUNRISE_OFFSET, _opt("weekday_mask", "all", ["all", "weekdays", "weekends"], kind="select", label="Days")],
        multi_targets=True,
        savings=SAVINGS_BEHAVIORAL,
        safety=["prompt_only", "sunlight_time"],
        title="Prompt to turn off exterior lights after sunrise",
    ),
    _path_spec(
        "exterior_lighting.sunrise_off",
        "exterior_lighting",
        "sunrise_off",
        roles=["target"],
        options=[SUNRISE_OFFSET, _opt("weekday_mask", "all", ["all", "weekdays", "weekends"], kind="select", label="Days")],
        multi_targets=True,
        savings=SAVINGS_RUNTIME,
        safety=["sunlight_time", "allow_manual_override"],
        title="Turn off exterior lights after sunrise",
    ),
    _path_spec(
        "exterior_lighting.sunrise_off_when_away",
        "exterior_lighting",
        "sunrise_off_when_away",
        roles=["target", "presence"],
        options=[SUNRISE_OFFSET, LONG_DWELL],
        multi_targets=True,
        savings=SAVINGS_RUNTIME,
        safety=["sunlight_time", "prompt_after_sunrise_confirmed"],
        title="Turn off exterior lights after sunrise when away",
    ),
    _path_spec(
        "exterior_lighting.sunset_on_sunrise_off",
        "exterior_lighting",
        "sunset_on_sunrise_off",
        roles=["target"],
        options=[SUNSET_OFFSET, SUNRISE_OFFSET],
        multi_targets=True,
        savings=SAVINGS_RUNTIME,
        safety=["sunlight_time", "allow_manual_override"],
        title="Run exterior lights from sunset to sunrise",
    ),
    _path_spec(
        "battery_dispatch.charge_cheap",
        "battery_dispatch",
        "charge_cheap",
        roles=["price_sensor", "battery_control"],
        options=[PRICE_THRESHOLD, SOC_MIN, SOC_MAX, CURRENT_LIMIT],
        helpers=["input_number"],
        savings=SAVINGS_ARBITRAGE,
        safety=["soc_limits", "inverter_adapter_required", "reserve_guard"],
    ),
    _path_spec(
        "battery_dispatch.charge_solar",
        "battery_dispatch",
        "charge_solar",
        roles=["surplus_sensor", "battery_control"],
        options=[SOLAR_MARGIN_W, SOC_MIN, SOC_MAX, CURRENT_LIMIT],
        savings=SAVINGS_ARBITRAGE,
        safety=["soc_limits", "inverter_adapter_required"],
    ),
    _path_spec(
        "battery_dispatch.discharge_peak",
        "battery_dispatch",
        "discharge_peak",
        roles=["price_sensor", "battery_control"],
        options=[PRICE_THRESHOLD, SOC_MIN, CURRENT_LIMIT],
        savings=SAVINGS_ARBITRAGE,
        safety=["soc_limits", "reserve_guard", "inverter_adapter_required"],
    ),
    _path_spec(
        "battery_dispatch.discharge_event",
        "battery_dispatch",
        "discharge_event",
        roles=["event_entity", "battery_control"],
        options=[SOC_MIN, CURRENT_LIMIT, _opt("event_hours", 1.0, [0.5, 1.0, 1.5, 2.0], unit="h", label="Event duration")],
        savings=SAVINGS_ARBITRAGE,
        safety=["soc_limits", "event_window", "inverter_adapter_required"],
    ),
]


PATHS_BY_ID: dict[str, dict[str, Any]] = {path["id"]: path for path in PATH_SPECS}


def catalog_payload() -> dict[str, Any]:
    """Return the full catalog with stable path IDs and option schemas."""
    paths = []
    total_permutations = 0
    for path in PATH_SPECS:
        item = copy.deepcopy(path)
        option_count = 1
        for option in item["options"]:
            option_count *= max(1, len(option.get("values") or []))
        item["option_permutations"] = option_count
        total_permutations += option_count
        paths.append(item)
    return {
        "version": CATALOG_VERSION,
        "kinds": copy.deepcopy(KIND_METADATA),
        "paths": paths,
        "path_count": len(paths),
        "option_permutation_count": total_permutations,
    }


def list_paths(family: str | None = None, kind: str | None = None) -> list[dict[str, Any]]:
    paths = PATH_SPECS
    if family:
        paths = [path for path in paths if path["family"] == family]
    if kind:
        paths = [path for path in paths if path["kind"] == kind]
    return [copy.deepcopy(path) for path in paths]


def _path(path_id: str) -> dict[str, Any]:
    try:
        return PATHS_BY_ID[path_id]
    except KeyError as exc:
        raise ValueError(f"Unknown automation path: {path_id}") from exc


def _option(path: Mapping[str, Any], option_id: str) -> Any:
    for option in path.get("options") or []:
        if option.get("id") == option_id:
            return option.get("default")
    return None


def _options(path: Mapping[str, Any], overrides: Mapping[str, Any] | None) -> dict[str, Any]:
    result = {str(option["id"]): option.get("default") for option in path.get("options") or []}
    if overrides:
        for key, value in overrides.items():
            if key in result:
                result[str(key)] = value
    return result


def _binding(bindings: Mapping[str, Any], role: str) -> Any:
    value = bindings.get(role)
    if isinstance(value, (list, tuple, set)):
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        return cleaned[0] if len(cleaned) == 1 else cleaned
    if isinstance(value, str):
        return value.strip()
    return value


def _first(bindings: Mapping[str, Any], role: str) -> str:
    value = _binding(bindings, role)
    if isinstance(value, list):
        return value[0] if value else ""
    return str(value or "")


def _target_list(bindings: Mapping[str, Any], role: str = "target") -> list[str]:
    value = bindings.get(role)
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return []


def _domain(entity_id: str) -> str:
    return entity_id.split(".", 1)[0] if "." in entity_id else ""


def _turn_off_action(entity_id: str) -> dict[str, Any]:
    domain = _domain(entity_id)
    if domain == "water_heater":
        service = "water_heater.turn_off"
    elif domain == "humidifier":
        service = "humidifier.turn_off"
    elif domain == "climate":
        service = "climate.turn_off"
    elif domain == "input_boolean":
        service = "input_boolean.turn_off"
    elif domain == "light":
        service = "light.turn_off"
    elif domain == "fan":
        service = "fan.turn_off"
    else:
        service = "switch.turn_off"
    return {"service": service, "target": {"entity_id": entity_id}}


def _turn_on_action(entity_id: str) -> dict[str, Any]:
    domain = _domain(entity_id)
    if domain == "water_heater":
        service = "water_heater.turn_on"
    elif domain == "humidifier":
        service = "humidifier.turn_on"
    elif domain == "climate":
        service = "climate.turn_on"
    elif domain == "input_boolean":
        service = "input_boolean.turn_on"
    elif domain == "light":
        service = "light.turn_on"
    elif domain == "fan":
        service = "fan.turn_on"
    else:
        service = "switch.turn_on"
    return {"service": service, "target": {"entity_id": entity_id}}


def _target_actions(targets: list[str], turn_on: bool) -> list[dict[str, Any]]:
    return [_turn_on_action(target) if turn_on else _turn_off_action(target) for target in targets]


def _state_condition(entity_id: str, state: str = "on") -> dict[str, Any]:
    return {"condition": "state", "entity_id": entity_id, "state": state}


def _targets_on_expression(targets: list[str]) -> str:
    if not targets:
        return "false"
    return "(" + " or ".join(f"is_state({target!r}, 'on')" for target in targets) + ")"


def _notify_action(bindings: Mapping[str, Any], *, title: str, message: str) -> dict[str, Any]:
    service = _first(bindings, "notify_service") or "persistent_notification.create"
    if service in ("notify", "notify.notify"):
        service = "persistent_notification.create"
    return {
        "service": service,
        "data": {
            "title": title,
            "message": message,
        },
    }


def _sun_offset(minutes: Any) -> dict[str, int]:
    try:
        return {"minutes": int(float(minutes))}
    except (TypeError, ValueError):
        return {"minutes": 0}


def _presence_condition_expr(entity_ids: list[str], preferences: Mapping[str, Any] | None = None) -> str:
    """Return a Jinja expression that is true when all selected presences are empty."""
    expressions: list[str] = []
    for entity_id in entity_ids:
        domain = _domain(entity_id)
        if domain in ("person", "device_tracker", "zone"):
            expressions.append(f"not is_state({entity_id!r}, 'home')")
        else:
            expressions.append(f"is_state({entity_id!r}, 'off')")
    if not expressions:
        return "true"
    require_any = bool((preferences or {}).get("require_any", True))
    if require_any:
        # All selected proxies must be absent for the area to be considered empty.
        return " and ".join(expressions)
    return " or ".join(expressions)


def _int_options(path: Mapping[str, Any], options: Mapping[str, Any]) -> dict[str, Any]:
    resolved = _options(path, options)
    for key in ("dwell_minutes", "max_minutes", "min_run_minutes", "max_off_minutes", "duration_hours", "daily_hours", "max_daily_hours", "shed_stages", "restore_delay_minutes", "cycle_hours", "event_hours"):
        if key in resolved:
            try:
                resolved[key] = float(resolved[key]) if key.endswith("hours") else int(float(resolved[key]))
            except (TypeError, ValueError):
                resolved[key] = _option(path, key)
    return resolved


def build_automation_config(
    path_id: str,
    *,
    automation_id: str,
    bindings: Mapping[str, Any],
    options: Mapping[str, Any] | None = None,
    name: str | None = None,
    alias_prefix: str = AUTOMATION_ALIAS_PREFIX,
) -> dict[str, Any]:
    """Build a Home Assistant automation config from a catalog path and bindings."""
    path = _path(path_id)
    resolved = _int_options(path, options or {})
    targets = _target_list(bindings, "target")
    title = name or path["title"]
    config: dict[str, Any] = {
        "id": automation_id,
        "alias": f"{alias_prefix}{title}",
        "description": (
            "Suggested by EnergyAccountant. Catalog path "
            f"{path_id} v{CATALOG_VERSION}."
        ),
        "mode": "restart",
        "trigger": [],
        "condition": [],
        "action": [],
    }
    kind = path["kind"]
    variant = path["variant"]

    if kind == "standby_cutoff":
        source = _first(bindings, "state_source")
        target = _first(bindings, "target")
        config["mode"] = "single"
        config["trigger"] = [
            {
                "platform": "state",
                "entity_id": source,
                "to": str(bindings.get("level") or "off"),
                "for": {"minutes": int(resolved.get("dwell_minutes", 10))},
            }
        ]
        config["condition"] = [_state_condition(target, "on")]
        config["action"] = _target_actions([target], False)
    elif kind == "idle_cutoff":
        source = _first(bindings, "power_sensor")
        config["trigger"] = [
            {
                "platform": "numeric_state",
                "entity_id": source,
                "below": float(resolved.get("threshold_w", 5.0)),
                "for": {"minutes": int(resolved.get("dwell_minutes", 10))},
            }
        ]
        config["condition"] = [_state_condition(target, "on") for target in targets]
        config["action"] = _target_actions(targets, False)
    elif kind == "occupancy_auto_off":
        direct = _binding(bindings, "presence")
        inferred = _binding(bindings, "inferred_presence")
        presence: list[str] = []
        if isinstance(direct, list):
            presence.extend(direct)
        elif direct:
            presence.append(str(direct))
        if isinstance(inferred, list):
            presence.extend(inferred)
        elif inferred:
            presence.append(str(inferred))
        expression = _presence_condition_expr(presence, resolved)
        config["trigger"] = [
            {
                "platform": "template",
                "value_template": "{{ " + expression + " }}",
                "for": {"minutes": int(resolved.get("dwell_minutes", 15))},
            }
        ]
        config["condition"] = [_state_condition(target, "on") for target in targets]
        config["action"] = _target_actions(targets, False)
    elif kind == "max_runtime":
        config["trigger"] = [
            {
                "platform": "state",
                "entity_id": target,
                "to": "on",
                "for": {"minutes": int(resolved.get("max_minutes", 60))},
            }
            for target in targets
        ]
        config["action"] = _target_actions(targets, False)
    elif kind == "off_window":
        start = str(resolved.get("start_time", "22:00"))
        end = str(resolved.get("end_time", "06:00"))
        config["trigger"] = [
            {"platform": "time", "at": start, "id": "cut"},
            {"platform": "time", "at": end, "id": "restore"},
        ]
        config["action"] = [
            {
                "choose": [
                    {
                        "conditions": [{"condition": "trigger", "id": "cut"}],
                        "sequence": _target_actions(targets, False),
                    },
                    {
                        "conditions": [{"condition": "trigger", "id": "restore"}],
                        "sequence": _target_actions(targets, True),
                    },
                ]
            }
        ]
    elif kind == "price_window_run":
        price = _first(bindings, "price_sensor")
        threshold = float(resolved.get("price_threshold", 0.12))
        config["trigger"] = [
            {"platform": "numeric_state", "entity_id": price, "below": threshold, "id": "cheap"},
            {"platform": "numeric_state", "entity_id": price, "above": threshold, "id": "expensive"},
        ]
        config["action"] = [
            {
                "choose": [
                    {
                        "conditions": [{"condition": "trigger", "id": "cheap"}],
                        "sequence": _target_actions(targets, True),
                    },
                    {
                        "conditions": [{"condition": "trigger", "id": "expensive"}],
                        "sequence": _target_actions(targets, False),
                    },
                ]
            }
        ]
    elif kind == "solar_surplus_run":
        sensor = _first(bindings, "surplus_sensor")
        start_w = float(resolved.get("surplus_threshold_w", 1500.0))
        stop_w = float(resolved.get("stop_threshold_w", 200.0))
        config["trigger"] = [
            {"platform": "numeric_state", "entity_id": sensor, "above": start_w, "id": "run"},
            {"platform": "numeric_state", "entity_id": sensor, "below": stop_w, "id": "stop"},
        ]
        current_target = _binding(bindings, "current_target")
        if current_target:
            config["action"] = [
                {
                    "choose": [
                        {
                            "conditions": [{"condition": "trigger", "id": "run"}],
                            "sequence": [
                                {
                                    "service": "number.set_value",
                                    "target": {"entity_id": current_target},
                                    "data": {"value": float(resolved.get("max_current", 16.0))},
                                }
                            ],
                        },
                        {
                            "conditions": [{"condition": "trigger", "id": "stop"}],
                            "sequence": [
                                {
                                    "service": "number.set_value",
                                    "target": {"entity_id": current_target},
                                    "data": {"value": 0.0},
                                }
                            ],
                        },
                    ]
                }
            ]
        else:
            config["action"] = [
                {
                    "choose": [
                        {
                            "conditions": [{"condition": "trigger", "id": "run"}],
                            "sequence": _target_actions(targets, True),
                        },
                        {
                            "conditions": [{"condition": "trigger", "id": "stop"}],
                            "sequence": _target_actions(targets, False),
                        },
                    ]
                }
            ]
    elif kind == "pool_pump_schedule":
        start = str(resolved.get("start_time", "22:00"))
        end = str(resolved.get("end_time", "06:00"))
        config["trigger"] = [
            {"platform": "time", "at": start, "id": "run"},
            {"platform": "time", "at": end, "id": "stop"},
        ]
        config["action"] = [
            {
                "choose": [
                    {
                        "conditions": [{"condition": "trigger", "id": "run"}],
                        "sequence": _target_actions(targets, True),
                    },
                    {
                        "conditions": [{"condition": "trigger", "id": "stop"}],
                        "sequence": _target_actions(targets, False),
                    },
                ]
            }
        ]
    elif kind == "ev_charge":
        if variant in ("off_peak",):
            start = str(resolved.get("start_time", "22:00"))
            end = str(resolved.get("end_time", "06:00"))
            config["trigger"] = [
                {"platform": "time", "at": start, "id": "start"},
                {"platform": "time", "at": end, "id": "stop"},
            ]
            config["action"] = [
                {
                    "choose": [
                        {"conditions": [{"condition": "trigger", "id": "start"}], "sequence": _target_actions(targets, True)},
                        {"conditions": [{"condition": "trigger", "id": "stop"}], "sequence": _target_actions(targets, False)},
                    ]
                }
            ]
        elif variant == "solar":
            sensor = _first(bindings, "surplus_sensor")
            start_w = float(resolved.get("surplus_threshold_w", 1500.0))
            stop_w = float(resolved.get("stop_threshold_w", 200.0))
            config["trigger"] = [
                {"platform": "numeric_state", "entity_id": sensor, "above": start_w, "id": "start"},
                {"platform": "numeric_state", "entity_id": sensor, "below": stop_w, "id": "stop"},
            ]
            config["action"] = [
                {
                    "choose": [
                        {"conditions": [{"condition": "trigger", "id": "start"}], "sequence": _target_actions(targets, True)},
                        {"conditions": [{"condition": "trigger", "id": "stop"}], "sequence": _target_actions(targets, False)},
                    ]
                }
            ]
        elif variant == "current_limit":
            target = _first(bindings, "current_target")
            config["trigger"] = [{"platform": "homeassistant", "event": "start", "id": "start"}]
            config["action"] = [
                {
                    "service": "number.set_value",
                    "target": {"entity_id": target},
                    "data": {"value": float(resolved.get("max_current", 16.0))},
                }
            ]
        elif variant == "phase_switch":
            target = _first(bindings, "phase_target")
            config["trigger"] = [{"platform": "homeassistant", "event": "start", "id": "start"}]
            config["action"] = [
                {
                    "service": "select.select_option",
                    "target": {"entity_id": target},
                    "data": {"option": str(resolved.get("phases", 1))},
                }
            ]
    elif kind == "water_heater_control":
        primary = _first(bindings, "target")
        temp_sensor = _first(bindings, "temperature_sensor")
        if variant == "off_window":
            start = str(resolved.get("start_time", "22:00"))
            end = str(resolved.get("end_time", "06:00"))
            config["trigger"] = [
                {"platform": "time", "at": start, "id": "cut"},
                {"platform": "time", "at": end, "id": "restore"},
            ]
            config["action"] = [
                {
                    "choose": [
                        {"conditions": [{"condition": "trigger", "id": "cut"}], "sequence": [_turn_off_action(primary)]},
                        {"conditions": [{"condition": "trigger", "id": "restore"}], "sequence": [_turn_on_action(primary)]},
                    ]
                }
            ]
        elif variant in ("setpoint", "legionella_guard"):
            service = "water_heater.set_temperature" if _domain(primary) == "water_heater" else "climate.set_temperature"
            temp = float(resolved.get("legionella_temperature", resolved.get("target_temperature", 50.0)))
            keep = float(resolved.get("keep_temperature", 50.0))
            if variant == "legionella_guard":
                day = str(resolved.get("weekday", "sun"))
                config["trigger"] = [{"platform": "time", "at": "03:00", "id": "boost"}]
                config["condition"] = [{"condition": "time", "weekday": [day]}]
                config["action"] = [
                    {"service": service, "target": {"entity_id": primary}, "data": {"temperature": temp}},
                    {"delay": {"hours": 2}},
                    {"service": service, "target": {"entity_id": primary}, "data": {"temperature": keep}},
                ]
            else:
                config["trigger"] = [{"platform": "homeassistant", "event": "start", "id": "start"}]
                config["action"] = [
                    {"service": service, "target": {"entity_id": primary}, "data": {"temperature": float(resolved.get("target_temperature", 50.0))}}
                ]
            if temp_sensor:
                config["condition"] = list(config.get("condition") or []) + [
                    {"condition": "template", "value_template": f"{{{{ states({temp_sensor!r}) | float(0) > 35 }}}}"}
                ]
        elif variant == "price_window":
            price = _first(bindings, "price_sensor")
            config["trigger"] = [
                {"platform": "numeric_state", "entity_id": price, "below": float(resolved.get("price_threshold", 0.12)), "id": "heat"},
                {"platform": "numeric_state", "entity_id": price, "above": float(resolved.get("price_threshold", 0.12)), "id": "hold"},
            ]
            config["action"] = [
                {
                    "choose": [
                        {"conditions": [{"condition": "trigger", "id": "heat"}], "sequence": [_turn_on_action(primary)]},
                        {"conditions": [{"condition": "trigger", "id": "hold"}], "sequence": [_turn_off_action(primary)]},
                    ]
                }
            ]
        elif variant == "solar_surplus":
            sensor = _first(bindings, "surplus_sensor")
            config["trigger"] = [
                {"platform": "numeric_state", "entity_id": sensor, "above": float(resolved.get("surplus_threshold_w", 1500.0)), "id": "heat"},
                {"platform": "numeric_state", "entity_id": sensor, "below": float(resolved.get("stop_threshold_w", 200.0)), "id": "hold"},
            ]
            config["action"] = [
                {
                    "choose": [
                        {"conditions": [{"condition": "trigger", "id": "heat"}], "sequence": [_turn_on_action(primary)]},
                        {"conditions": [{"condition": "trigger", "id": "hold"}], "sequence": [_turn_off_action(primary)]},
                    ]
                }
            ]
    elif kind == "dehumidifier_control":
        humidity = _first(bindings, "humidity_sensor")
        high = float(resolved.get("high_humidity", 60.0))
        low = float(resolved.get("low_humidity", 45.0))
        if variant == "humidity_setpoint":
            config["trigger"] = [
                {"platform": "numeric_state", "entity_id": humidity, "above": high, "for": {"minutes": int(resolved.get("min_run_minutes", 10))}, "id": "run"},
                {"platform": "numeric_state", "entity_id": humidity, "below": low, "for": {"minutes": int(resolved.get("min_run_minutes", 10))}, "id": "stop"},
            ]
            config["action"] = [
                {
                    "choose": [
                        {"conditions": [{"condition": "trigger", "id": "run"}], "sequence": _target_actions(targets, True)},
                        {"conditions": [{"condition": "trigger", "id": "stop"}], "sequence": _target_actions(targets, False)},
                    ]
                }
            ]
        elif variant == "schedule":
            start = str(resolved.get("start_time", "22:00"))
            end = str(resolved.get("end_time", "06:00"))
            config["trigger"] = [
                {"platform": "time", "at": start, "id": "run"},
                {"platform": "time", "at": end, "id": "stop"},
            ]
            config["action"] = [
                {
                    "choose": [
                        {"conditions": [{"condition": "trigger", "id": "run"}], "sequence": _target_actions(targets, True)},
                        {"conditions": [{"condition": "trigger", "id": "stop"}], "sequence": _target_actions(targets, False)},
                    ]
                }
            ]
        elif variant == "away":
            presence = _binding(bindings, "presence")
            presence_ids = presence if isinstance(presence, list) else ([presence] if presence else [])
            config["trigger"] = [
                {
                    "platform": "template",
                    "value_template": "{{ " + _presence_condition_expr([str(item) for item in presence_ids], resolved) + " }}",
                    "for": {"minutes": int(resolved.get("dwell_minutes", 15))},
                }
            ]
            config["action"] = _target_actions(targets, False)
        elif variant == "max_runtime":
            config["trigger"] = [
                {"platform": "state", "entity_id": target, "to": "on", "for": {"minutes": int(resolved.get("max_minutes", 60))}}
                for target in targets
            ]
            config["action"] = _target_actions(targets, False)
    elif kind == "appliance_defer":
        price = _first(bindings, "price_sensor")
        threshold = float(resolved.get("price_threshold", 0.12))
        if variant == "notify":
            service = _first(bindings, "notify_service") or "persistent_notification.create"
            if service == "notify":
                service = "persistent_notification.create"
            config["trigger"] = [{"platform": "numeric_state", "entity_id": price, "below": threshold}]
            if service == "persistent_notification.create":
                config["action"] = [
                    {
                        "service": service,
                        "data": {
                            "title": "EnergyAccountant: cheap power window",
                            "message": "Electricity is below the configured threshold. Start the appliance if it still needs a run.",
                        },
                    }
                ]
            else:
                config["action"] = [{"service": service, "data": {"message": "Electricity is cheap now."}}]
        else:
            config["trigger"] = [{"platform": "numeric_state", "entity_id": price, "below": threshold}]
            config["action"] = _target_actions(targets, True)
    elif kind == "cycle_complete_notify":
        power = _first(bindings, "power_sensor")
        service = _first(bindings, "notify_service") or "persistent_notification.create"
        if service == "notify":
            service = "persistent_notification.create"
        config["trigger"] = [
            {
                "platform": "numeric_state",
                "entity_id": power,
                "below": float(resolved.get("threshold_w", 5.0)),
                "for": {"minutes": int(resolved.get("dwell_minutes", 5))},
            }
        ]
        if service == "persistent_notification.create":
            config["action"] = [
                {
                    "service": service,
                    "data": {
                        "title": "EnergyAccountant: cycle complete",
                        "message": f"{power} has been below the power threshold.",
                    },
                }
            ]
        else:
            config["action"] = [{"service": service, "data": {"message": "Appliance cycle may be complete."}}]
    elif kind == "load_shed":
        aggregate = _first(bindings, "aggregate_power_sensor")
        high = float(resolved.get("threshold_w", 5000.0))
        low = max(0.0, high - float(resolved.get("restore_hysteresis_w", 500.0)))
        config["trigger"] = [
            {"platform": "numeric_state", "entity_id": aggregate, "above": high, "for": {"minutes": 1}, "id": "shed"},
            {"platform": "numeric_state", "entity_id": aggregate, "below": low, "for": {"minutes": int(resolved.get("restore_delay_minutes", 5))}, "id": "restore"},
        ]
        config["action"] = [
            {
                "choose": [
                    {"conditions": [{"condition": "trigger", "id": "shed"}], "sequence": _target_actions(targets, False)},
                    {"conditions": [{"condition": "trigger", "id": "restore"}], "sequence": _target_actions(targets, True)},
                ]
            }
        ]
    elif kind == "forgotten_load":
        if variant in ("empty_area_prompt", "empty_home_prompt", "no_activity_prompt"):
            presence_role = "inferred_presence" if variant == "no_activity_prompt" else "presence"
            presence = _binding(bindings, presence_role)
            presence_ids = presence if isinstance(presence, list) else ([presence] if presence else [])
            absence = _presence_condition_expr([str(item) for item in presence_ids], resolved)
            config["trigger"] = [
                {
                    "platform": "template",
                    "value_template": "{{ " + _targets_on_expression(targets) + " and (" + absence + ") }}",
                    "for": {"minutes": int(resolved.get("dwell_minutes", 15))},
                }
            ]
            config["action"] = [
                _notify_action(
                    bindings,
                    title="EnergyAccountant: load left on",
                    message="These loads are still on while the area appears empty: " + ", ".join(targets),
                )
            ]
        elif variant == "high_power_alone_prompt":
            power = _first(bindings, "power_sensor")
            presence = _binding(bindings, "presence")
            presence_ids = presence if isinstance(presence, list) else ([presence] if presence else [])
            absence = _presence_condition_expr([str(item) for item in presence_ids], resolved)
            threshold = float(resolved.get("threshold_w", 5.0))
            config["trigger"] = [
                {
                    "platform": "template",
                    "value_template": (
                        "{{ "
                        + _targets_on_expression(targets)
                        + f" and states({power!r}) | float(0) > {threshold}"
                        + " and (" + absence + ") }}"
                    ),
                    "for": {"minutes": int(resolved.get("dwell_minutes", 10))},
                }
            ]
            config["action"] = [
                _notify_action(
                    bindings,
                    title="EnergyAccountant: high-power load while away",
                    message=(
                        f"{power} reports above {threshold} W and these loads are still on while the area appears empty: "
                        + ", ".join(targets)
                    ),
                )
            ]
        elif variant == "cycle_finished_prompt":
            power = _first(bindings, "power_sensor")
            config["trigger"] = [
                {
                    "platform": "numeric_state",
                    "entity_id": power,
                    "below": float(resolved.get("threshold_w", 5.0)),
                    "for": {"minutes": int(resolved.get("dwell_minutes", 5))},
                }
            ]
            config["condition"] = [
                {"condition": "template", "value_template": "{{ " + _targets_on_expression(targets) + " }}"}
            ]
            config["action"] = [
                _notify_action(
                    bindings,
                    title="EnergyAccountant: cycle finished",
                    message=(
                        f"{power} dropped below {float(resolved.get('threshold_w', 5.0))} W. "
                        "The load is still on. Turn it off if the cycle is complete: " + ", ".join(targets)
                    ),
                )
            ]
    elif kind == "exterior_lighting":
        sunrise = _sun_offset(resolved.get("sunrise_offset_minutes", 0))
        sunset = _sun_offset(resolved.get("sunset_offset_minutes", 0))
        if variant == "sunrise_prompt":
            config["trigger"] = [{"platform": "sun", "event": "sunrise", "offset": sunrise}]
            config["condition"] = [
                {"condition": "template", "value_template": "{{ " + _targets_on_expression(targets) + " }}"}
            ]
            config["action"] = [
                _notify_action(
                    bindings,
                    title="EnergyAccountant: exterior lights after sunrise",
                    message="Exterior lights are still on after sunrise: " + ", ".join(targets),
                )
            ]
        elif variant == "sunrise_off":
            config["trigger"] = [{"platform": "sun", "event": "sunrise", "offset": sunrise}]
            config["condition"] = [
                {"condition": "template", "value_template": "{{ " + _targets_on_expression(targets) + " }}"}
            ]
            config["action"] = _target_actions(targets, False)
        elif variant == "sunrise_off_when_away":
            presence = _binding(bindings, "presence")
            presence_ids = presence if isinstance(presence, list) else ([presence] if presence else [])
            absence = _presence_condition_expr([str(item) for item in presence_ids], resolved)
            config["trigger"] = [{"platform": "sun", "event": "sunrise", "offset": sunrise}]
            config["condition"] = [
                {"condition": "template", "value_template": "{{ " + absence + " }}"}
            ]
            config["action"] = _target_actions(targets, False)
        elif variant == "sunset_on_sunrise_off":
            config["trigger"] = [
                {"platform": "sun", "event": "sunset", "offset": sunset, "id": "on"},
                {"platform": "sun", "event": "sunrise", "offset": sunrise, "id": "off"},
            ]
            config["action"] = [
                {
                    "choose": [
                        {"conditions": [{"condition": "trigger", "id": "on"}], "sequence": _target_actions(targets, True)},
                        {"conditions": [{"condition": "trigger", "id": "off"}], "sequence": _target_actions(targets, False)},
                    ]
                }
            ]
    elif kind == "battery_dispatch":
        control = _first(bindings, "battery_control")
        if variant == "charge_cheap" or variant == "discharge_peak":
            price = _first(bindings, "price_sensor")
            config["trigger"] = [{"platform": "numeric_state", "entity_id": price, "below": float(resolved.get("price_threshold", 0.12)) if variant == "charge_cheap" else float(resolved.get("price_threshold", 0.25))}]
        elif variant == "charge_solar":
            sensor = _first(bindings, "surplus_sensor")
            config["trigger"] = [{"platform": "numeric_state", "entity_id": sensor, "above": float(resolved.get("surplus_threshold_w", 1500.0))}]
        else:
            event = _first(bindings, "event_entity")
            config["trigger"] = [{"platform": "state", "entity_id": event, "to": "on"}]
        # Inverter controls are integration-specific. The explicit service is
        # supplied by the adapter mapping and preserved as the action.
        service = str(bindings.get("battery_service") or "select.select_option")
        data: dict[str, Any]
        if service.startswith("select."):
            data = {"option": str(bindings.get("battery_option") or variant)}
        elif service.startswith("number."):
            data = {"value": float(bindings.get("battery_value") or resolved.get("max_current", 16.0))}
        else:
            data = {}
        action: dict[str, Any] = {"service": service}
        if control:
            action["target"] = {"entity_id": control}
        if data:
            action["data"] = data
        config["action"] = [action]
    else:
        raise ValueError(f"Unsupported automation kind: {kind}")

    if not config["trigger"]:
        config["trigger"] = [{"platform": "homeassistant", "event": "start"}]
    return config


def stable_automation_id(anchor: str, path_id: str, targets: list[str] | None = None) -> str:
    """Return a stable automation ID for a proposal anchor and path."""
    digest_input = f"{anchor}|{path_id}|{'|'.join(sorted(targets or []))}"
    digest = hashlib.sha1(digest_input.encode(), usedforsecurity=False).hexdigest()[:12]
    return f"{AUTOMATION_ID_PREFIX}{digest}"


def option_permutations(path_id: str) -> list[dict[str, Any]]:
    """Expand one path's option values. Used by catalog validation and tests."""
    path = _path(path_id)
    option_ids = [str(option["id"]) for option in path.get("options") or []]
    value_lists = [list(option.get("values") or [option.get("default")]) for option in path.get("options") or []]
    if not option_ids:
        return [{}]
    return [dict(zip(option_ids, values, strict=True)) for values in itertools.product(*value_lists)]


def build_sample_bindings(path_id: str) -> dict[str, Any]:
    """Return a minimal binding fixture for a path.

    Used only by catalog validation and tests. It proves every path can compile
    without claiming the fixture is suitable for a real installation.
    """
    path = _path(path_id)
    kind = path["kind"]
    bindings: dict[str, Any] = {}
    for role in path["roles"]:
        if role == "target":
            bindings[role] = ["switch.sample_plug"]
        elif role == "state_source":
            bindings[role] = "media_player.sample_tv"
        elif role == "level":
            bindings[role] = "off"
        elif role == "power_sensor":
            bindings[role] = "sensor.sample_power"
        elif role == "presence":
            bindings[role] = "person.sample"
        elif role == "direct_presence":
            bindings[role] = "person.sample"
        elif role == "inferred_presence":
            bindings[role] = ["light.sample_office", "switch.sample_computer"]
        elif role == "price_sensor":
            bindings[role] = "sensor.sample_price"
        elif role == "surplus_sensor":
            bindings[role] = "sensor.sample_grid_export"
        elif role == "temperature_sensor":
            bindings[role] = "sensor.sample_water_temperature"
        elif role == "humidity_sensor":
            bindings[role] = "sensor.sample_humidity"
        elif role == "aggregate_power_sensor":
            bindings[role] = "sensor.sample_home_power"
        elif role == "notify_service":
            bindings[role] = "persistent_notification.create"
        elif role == "current_target":
            bindings[role] = "number.sample_current"
        elif role == "phase_target":
            bindings[role] = "select.sample_phases"
        elif role == "battery_control":
            bindings[role] = "select.sample_battery_mode"
        elif role == "event_entity":
            bindings[role] = "event.sample_saving_session"
        else:
            bindings[role] = f"sensor.sample_{role}"
    if kind in ("water_heater_control",):
        if "target" in bindings:
            bindings["target"] = ["water_heater.sample_tank"]
    elif kind == "dehumidifier_control":
        if "target" in bindings:
            bindings["target"] = ["humidifier.sample_dehumidifier"]
    elif kind in ("battery_dispatch",):
        bindings["battery_service"] = "select.select_option"
        bindings["battery_option"] = path["variant"]
    return bindings
