"""Unit conversions for power and energy.

Internal accounting uses watts for power and watt-hours for energy.
"""

from __future__ import annotations

import math
from typing import Any

POWER_TO_WATTS: dict[str, float] = {
    "W": 1.0,
    "kW": 1000.0,
    "MW": 1_000_000.0,
    "mW": 0.001,
}

ENERGY_TO_WH: dict[str, float] = {
    "Wh": 1.0,
    "kWh": 1000.0,
    "MWh": 1_000_000.0,
    "mWh": 0.001,
}


def to_float(value: Any) -> float | None:
    """Parse a numeric value, rejecting booleans and non-finite numbers."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        result = float(value)
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            result = float(text)
        except ValueError:
            return None
    else:
        return None
    if not math.isfinite(result):
        return None
    return result


def power_to_watts(value: Any, unit: str | None) -> float:
    """Convert a power reading to watts using its declared unit."""
    number = to_float(value)
    if number is None:
        raise ValueError(f"Invalid power value: {value!r}")
    if unit is None:
        raise ValueError("Power unit is required")
    factor = POWER_TO_WATTS.get(unit)
    if factor is None:
        raise ValueError(f"Unsupported power unit: {unit!r}")
    return number * factor


def energy_to_wh(value: Any, unit: str | None) -> float:
    """Convert an energy reading to watt-hours using its declared unit."""
    number = to_float(value)
    if number is None:
        raise ValueError(f"Invalid energy value: {value!r}")
    if unit is None:
        raise ValueError("Energy unit is required")
    factor = ENERGY_TO_WH.get(unit)
    if factor is None:
        raise ValueError(f"Unsupported energy unit: {unit!r}")
    return number * factor


def wh_to_kwh(wh: float) -> float:
    """Convert watt-hours to kilowatt-hours for publication."""
    return wh / 1000.0


def kwh_to_wh(kwh: float) -> float:
    """Convert kilowatt-hours to watt-hours."""
    return kwh * 1000.0
