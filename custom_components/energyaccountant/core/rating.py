"""Device electrical ratings and nameplate checks.

Ratings describe the safe electrical envelope of a device. They never change
recorded energy. Kept free of Home Assistant imports.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .units import to_float

RATING_FIELDS = (
    "continuous_w",
    "surge_w",
    "surge_duration_s",
    "voltage_v",
    "current_a",
)
COMPUTED_RATING_FIELDS = ("continuous_w", "voltage_v", "current_a")

_RATING_LABELS = {
    "continuous_w": "Maximum continuous power",
    "surge_w": "Surge power",
    "surge_duration_s": "Surge duration",
    "voltage_v": "Voltage",
    "current_a": "Rated current",
}


def _clean_number(raw: Any) -> float | None:
    if raw in (None, ""):
        return None
    number = to_float(raw)
    if number is None:
        return None
    return float(number)


def _compute_derived(field: str, values: Mapping[str, float | None]) -> float | None:
    watts = values.get("continuous_w")
    volts = values.get("voltage_v")
    amps = values.get("current_a")
    if field == "continuous_w" and volts is not None and amps is not None:
        return round(volts * amps, 2)
    if field == "voltage_v" and watts is not None and amps is not None and amps > 0:
        return round(watts / amps, 2)
    if field == "current_a" and watts is not None and volts is not None and volts > 0:
        return round(watts / volts, 2)
    return None


def _apply_computed_fields(
    values: dict[str, float | None],
    raw_derived: Any,
) -> str | None:
    """Fill any missing watts, voltage or current from the other two."""
    derived_field: str | None = None
    if raw_derived not in (None, ""):
        if raw_derived not in COMPUTED_RATING_FIELDS:
            raise ValueError("Calculated field must be continuous power, voltage or current")
        computed = _compute_derived(str(raw_derived), values)
        if computed is None:
            if raw_derived == "voltage_v" and values.get("current_a") == 0:
                raise ValueError("Rated current must be greater than zero to calculate voltage")
            if raw_derived == "current_a" and values.get("voltage_v") == 0:
                raise ValueError("Voltage must be greater than zero to calculate current")
            return None
        values[str(raw_derived)] = computed
        return str(raw_derived)

    present = [field for field in COMPUTED_RATING_FIELDS if values.get(field) is not None]
    if len(present) == 2:
        missing = next(field for field in COMPUTED_RATING_FIELDS if field not in present)
        computed = _compute_derived(missing, values)
        if computed is not None:
            values[missing] = computed
            derived_field = missing
    return derived_field


def normalize_rating(
    raw: Any,
    *,
    available_voltages: Iterable[float] | None = None,
) -> dict[str, Any] | None:
    """Validate and normalize a device rating.

    Watts, voltage and current form a two-of-three set. When exactly two are
    present, the missing third is calculated and marked in ``derived_field``.
    Returns ``None`` when every field is empty. Raises ``ValueError`` on
    invalid numbers, negative values, contradictory surge limits or a voltage
    outside the available list.
    """
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise ValueError("Device rating must be an object")
    values: dict[str, float | None] = {}
    has_value = False
    for field in RATING_FIELDS:
        raw_value = raw.get(field)
        if raw_value in (None, ""):
            values[field] = None
            continue
        number = _clean_number(raw_value)
        if number is None:
            raise ValueError(f"{_RATING_LABELS[field]} must be a number")
        if number < 0:
            raise ValueError(f"{_RATING_LABELS[field]} cannot be negative")
        values[field] = number
        has_value = True
    if not has_value:
        return None

    derived_field = _apply_computed_fields(values, raw.get("derived_field"))

    if values["surge_duration_s"] is not None and values["surge_duration_s"] <= 0:
        raise ValueError("Surge duration must be greater than zero")
    if values["surge_w"] is not None and values["surge_duration_s"] is None:
        raise ValueError("Enter a surge duration when a surge power is set")
    continuous = values["continuous_w"]
    surge = values["surge_w"]
    if continuous is not None and surge is not None and surge < continuous:
        raise ValueError("Surge power cannot be lower than maximum continuous power")
    if values["voltage_v"] is not None and values["voltage_v"] <= 0:
        raise ValueError("Voltage must be greater than zero")

    if (
        derived_field != "voltage_v"
        and available_voltages is not None
        and values["voltage_v"] is not None
    ):
        allowed = [float(item) for item in available_voltages]
        if allowed and not any(abs(values["voltage_v"] - item) < 0.01 for item in allowed):
            options = ", ".join(f"{item:g}" for item in allowed)
            raise ValueError(f"Voltage {values['voltage_v']:g} V is not available. Use one of: {options} V")
    result: dict[str, Any] = dict(values)
    result["derived_field"] = derived_field
    return result


def safe_normalize_rating(raw: Any) -> dict[str, Any] | None:
    """Normalize stored data without raising on stale invalid settings."""
    try:
        return normalize_rating(raw)
    except ValueError:
        return None


def rating_public(rating: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """Return a clean rating mapping for API output."""
    if not isinstance(rating, Mapping):
        return None
    if all(rating.get(field) in (None, "") for field in RATING_FIELDS):
        return None
    result: dict[str, Any] = {}
    for field in RATING_FIELDS:
        number = _clean_number(rating.get(field))
        result[field] = number
    derived = rating.get("derived_field")
    result["derived_field"] = derived if derived in COMPUTED_RATING_FIELDS else None
    return result


def rating_issues(
    rating: Mapping[str, Any] | None,
    available_voltages: Iterable[float] | None = None,
) -> list[str]:
    """Return human-readable problems with a stored rating."""
    if not isinstance(rating, Mapping):
        return []
    try:
        normalize_rating(rating, available_voltages=available_voltages)
    except ValueError as exc:
        return [str(exc)]
    return []


def compare_power_to_rating(
    power_w: float | None,
    rating: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Compare a live or measured power value with a device rating."""
    result: dict[str, Any] = {
        "power_w": power_w,
        "continuous_w": None,
        "surge_w": None,
        "margin_w": None,
        "above_continuous": False,
        "above_surge": False,
    }
    if power_w is None or not isinstance(rating, Mapping):
        return result
    continuous = _clean_number(rating.get("continuous_w"))
    surge = _clean_number(rating.get("surge_w"))
    result["continuous_w"] = continuous
    result["surge_w"] = surge
    if continuous is not None:
        result["margin_w"] = continuous - power_w
        result["above_continuous"] = power_w > continuous
    if surge is not None:
        result["above_surge"] = power_w > surge
    return result
