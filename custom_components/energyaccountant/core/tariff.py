"""Tariff (time-of-use) settings and pure resolution helpers.

The tariff itself comes from the household's utility integration. This module
only interprets the bound source entities (or a linked ThermalAccountant
configuration) into a current tier and price. It has no Home Assistant imports
so it can be tested standalone.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any

from .units import to_float

TIER_PEAK = "peak"
TIER_MID = "mid"
TIER_OFF = "off"
TIER_ULTRA_LOW = "ultra_low"
TIER_UNKNOWN = "unknown"
TIERS = (TIER_PEAK, TIER_MID, TIER_OFF, TIER_ULTRA_LOW)

SOURCE_AUTO = "auto"
SOURCE_PERIOD = "period"
SOURCE_RATE = "rate"
SOURCE_FLAGS = "flags"
TIER_SOURCES = (SOURCE_AUTO, SOURCE_PERIOD, SOURCE_RATE, SOURCE_FLAGS)
LOOKAHEADS = ("auto", "calendar", "next_change_rate", "next_change", "none")

# Fields shared with ThermalAccountant. Kept as flat settings keys so a linked
# configuration can be copied verbatim and compared field by field.
TARIFF_FIELDS: tuple[str, ...] = (
    "tou_enabled",
    "tou_tier_source",
    "tou_lookahead",
    "tou_rate_entity",
    "tou_period_entity",
    "tou_next_change_entity",
    "tou_next_rate_entity",
    "tou_next_period_entity",
    "tou_next_change_tier",
    "tou_peak_threshold",
    "tou_mid_threshold",
    "tou_ultra_threshold",
    "tou_period_aliases",
    "tou_rate_windows",
    "tou_flag_entities",
    "tou_calendar_entities",
    "tou_extra_tiers",
)

TARIFF_DEFAULTS: dict[str, Any] = {
    "tariff_reuse_thermalaccountant": False,
    "tou_enabled": False,
    "tou_tier_source": SOURCE_AUTO,
    "tou_lookahead": "auto",
    "tou_rate_entity": None,
    "tou_period_entity": None,
    "tou_next_change_entity": None,
    "tou_next_rate_entity": None,
    "tou_next_period_entity": None,
    "tou_next_change_tier": None,
    "tou_peak_threshold": None,
    "tou_mid_threshold": None,
    "tou_ultra_threshold": None,
    "tou_period_aliases": {},
    "tou_rate_windows": [],
    "tou_flag_entities": {},
    "tou_calendar_entities": [],
    "tou_extra_tiers": [],
}

WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


def _clean_entity(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _clean_threshold(value: Any) -> float | None:
    number = to_float(value)
    if number is None or not math.isfinite(number):
        return None
    return number


def normalize_period_state(state: str) -> str:
    """Map utility period wording onto a tier.

    Order matters: an off-peak label containing both words resolves off, while
    overnight windows resolve ultra-low.
    """
    text = (state or "").strip().lower().replace("-", "_")
    if text in ("", "unknown", "unavailable", "none"):
        return TIER_UNKNOWN
    if "overnight" in text or "ultra" in text or "super_off" in text or "deep_off" in text:
        return TIER_ULTRA_LOW
    if "mid" in text:
        return TIER_MID
    if "off" in text:
        return TIER_OFF
    if "peak" in text or "high" in text or text in ("on", "expensive"):
        return TIER_PEAK
    return TIER_UNKNOWN


def normalize_tariff_settings(raw: Mapping[str, Any] | None, *, include_reuse: bool = True) -> dict[str, Any]:
    """Normalize and validate the tariff settings fields.

    Unknown formats raise ``ValueError`` so the websocket save can report the
    offending field instead of silently storing unusable config.
    """
    source = raw if isinstance(raw, Mapping) else {}
    result: dict[str, Any] = {}
    if include_reuse and "tariff_reuse_thermalaccountant" in source:
        result["tariff_reuse_thermalaccountant"] = bool(source.get("tariff_reuse_thermalaccountant"))
    if "tou_enabled" in source:
        result["tou_enabled"] = bool(source.get("tou_enabled"))

    if "tou_tier_source" in source:
        value = source.get("tou_tier_source") or SOURCE_AUTO
        if value not in TIER_SOURCES:
            raise ValueError("Unknown tariff tier source")
        result["tou_tier_source"] = value

    if "tou_lookahead" in source:
        value = source.get("tou_lookahead") or "auto"
        if value not in LOOKAHEADS:
            raise ValueError("Unknown tariff lookahead")
        result["tou_lookahead"] = value

    for key in (
        "tou_rate_entity",
        "tou_period_entity",
        "tou_next_change_entity",
        "tou_next_rate_entity",
        "tou_next_period_entity",
    ):
        if key in source:
            result[key] = _clean_entity(source.get(key))

    if "tou_next_change_tier" in source:
        value = source.get("tou_next_change_tier")
        if value in (None, ""):
            result["tou_next_change_tier"] = None
        elif value in TIERS:
            result["tou_next_change_tier"] = value
        else:
            raise ValueError("Unknown next-change tier")

    for key in ("tou_peak_threshold", "tou_mid_threshold", "tou_ultra_threshold"):
        if key in source:
            result[key] = _clean_threshold(source.get(key))

    if "tou_period_aliases" in source:
        raw_aliases = source.get("tou_period_aliases")
        if raw_aliases in (None, ""):
            aliases: dict[str, str] = {}
        elif isinstance(raw_aliases, Mapping):
            aliases = {}
            for raw_key, tier in raw_aliases.items():
                key = str(raw_key).strip().lower()
                if not key:
                    continue
                if tier not in TIERS:
                    raise ValueError(f"Unknown tier in period aliases: {tier!r}")
                aliases[key] = str(tier)
        else:
            raise ValueError("Period aliases must be an object")
        result["tou_period_aliases"] = aliases

    if "tou_flag_entities" in source:
        raw_flags = source.get("tou_flag_entities")
        if raw_flags in (None, ""):
            flags: dict[str, str] = {}
        elif isinstance(raw_flags, Mapping):
            flags = {}
            for tier, entity_id in raw_flags.items():
                if tier not in TIERS:
                    raise ValueError(f"Unknown tier in flag entities: {tier!r}")
                cleaned = _clean_entity(entity_id)
                if cleaned:
                    flags[str(tier)] = cleaned
        else:
            raise ValueError("Flag entities must be an object")
        result["tou_flag_entities"] = flags

    if "tou_rate_windows" in source:
        raw_rows = source.get("tou_rate_windows")
        if raw_rows in (None, ""):
            rows: list[dict[str, Any]] = []
        elif isinstance(raw_rows, list):
            rows = []
            for index, raw in enumerate(raw_rows):
                if not isinstance(raw, Mapping):
                    raise ValueError(f"Tariff rate window {index + 1} is not an object")
                rate = _clean_threshold(raw.get("rate"))
                if rate is None or rate < 0:
                    raise ValueError(f"Tariff rate window {index + 1} needs a non-negative rate")
                start = str(raw.get("start") or "").strip()
                end = str(raw.get("end") or "").strip()
                if _hhmm_minutes(start) is None or _hhmm_minutes(end) is None:
                    raise ValueError(f"Tariff rate window {index + 1} needs HH:MM start and end")
                days = [
                    day
                    for day in (str(item).strip().lower() for item in raw.get("days") or [])
                    if day in WEEKDAYS
                ]
                rows.append(
                    {
                        "id": str(raw.get("id") or f"window-{index + 1}"),
                        "rate": rate,
                        "start": start,
                        "end": end,
                        "days": days,
                    }
                )
        else:
            raise ValueError("Tariff rate windows must be a list")
        result["tou_rate_windows"] = rows

    for key in ("tou_calendar_entities", "tou_extra_tiers"):
        if key in source:
            value = source.get(key)
            if value in (None, ""):
                result[key] = []
            elif isinstance(value, list):
                result[key] = [dict(item) if isinstance(item, Mapping) else item for item in value]
            else:
                raise ValueError(f"{key} must be a list")

    return result


def _hhmm_minutes(value: str) -> int | None:
    parts = (value or "").split(":")
    if len(parts) < 2:
        return None
    try:
        hour = int(parts[0])
        minute = int(parts[1])
    except ValueError:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return hour * 60 + minute


def thresholds_present(config: Mapping[str, Any]) -> bool:
    return any(
        isinstance(config.get(key), (int, float)) and not isinstance(config.get(key), bool)
        for key in ("tou_peak_threshold", "tou_mid_threshold", "tou_ultra_threshold")
    )


def tier_from_rate(rate: float | None, config: Mapping[str, Any]) -> str:
    if rate is None:
        return TIER_UNKNOWN
    peak = config.get("tou_peak_threshold")
    mid = config.get("tou_mid_threshold")
    ultra = config.get("tou_ultra_threshold")
    if isinstance(peak, (int, float)) and not isinstance(peak, bool) and rate >= float(peak):
        return TIER_PEAK
    if isinstance(mid, (int, float)) and not isinstance(mid, bool) and rate >= float(mid):
        return TIER_MID
    if isinstance(ultra, (int, float)) and not isinstance(ultra, bool) and rate <= float(ultra):
        return TIER_ULTRA_LOW
    return TIER_OFF


def normalize_period_with_aliases(state: str, config: Mapping[str, Any]) -> str:
    key = (state or "").strip().lower()
    aliases = config.get("tou_period_aliases")
    if isinstance(aliases, Mapping):
        mapped = aliases.get(key)
        if mapped in TIERS:
            return str(mapped)
    return normalize_period_state(state)


def _rate_window_current(config: Mapping[str, Any], local_now: datetime) -> tuple[float | None, int | None]:
    """Return the active manual window rate and its end minute.

    Rows apply in their listed order; a row matching the current weekday and
    time wins. Windows whose end is not after the start wrap past midnight.
    """
    rows = config.get("tou_rate_windows")
    if not isinstance(rows, list) or not rows or not thresholds_present(config):
        return None, None
    weekday = WEEKDAYS[local_now.weekday()]
    minute = local_now.hour * 60 + local_now.minute
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        rate = to_float(row.get("rate"))
        start = _hhmm_minutes(str(row.get("start") or ""))
        end = _hhmm_minutes(str(row.get("end") or ""))
        if rate is None or start is None or end is None:
            continue
        days = [str(day).lower() for day in row.get("days") or []]
        applies_day = not days or weekday in days
        wrapped = end <= start
        if wrapped and minute < end:
            # The early-morning tail belongs to the previous day's window.
            previous = WEEKDAYS[(local_now.weekday() - 1) % 7]
            applies_day = not days or previous in days
        if not applies_day:
            continue
        in_window = (start <= minute < end) if not wrapped else (minute >= start or minute < end)
        if in_window:
            return rate, end
    return None, None


def resolve_tariff(
    config: Mapping[str, Any] | None,
    state_getter: Callable[[str], tuple[str, Mapping[str, Any] | None] | None],
    *,
    now_local: datetime,
    source: str = "local",
    stale: bool = False,
    live_snapshot: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolve the current tariff tier and rate from bound sources.

    ``state_getter(entity_id)`` returns ``(state, attributes)`` or None.
    A linked ThermalAccountant ``live_snapshot``, when present, is used as-is
    for tier, rate and lookahead segments; the pure local resolution remains
    the fallback for standalone use.
    """
    raw = config if isinstance(config, Mapping) else {}
    enabled = bool(raw.get("tou_enabled"))
    result: dict[str, Any] = {
        "enabled": enabled,
        "available": False,
        "source": source,
        "stale": stale,
        "tier": TIER_UNKNOWN,
        "rate": None,
        "rate_unit": "",
        "next_change": None,
        "next_tier": None,
        "segments": [],
        "reason": None,
    }
    if not enabled:
        result["reason"] = "disabled"
        return result

    if isinstance(live_snapshot, Mapping):
        tier = str(live_snapshot.get("tier") or TIER_UNKNOWN)
        live_rate = to_float(live_snapshot.get("rate"))
        result.update(
            {
                "available": live_rate is not None or tier != TIER_UNKNOWN,
                "tier": tier,
                "rate": live_rate,
                "rate_unit": str(live_snapshot.get("rate_unit") or ""),
                "next_change": live_snapshot.get("next_change"),
                "next_tier": live_snapshot.get("next_tier"),
                "segments": [
                    list(segment) for segment in live_snapshot.get("segments") or [] if isinstance(segment, (list, tuple))
                ],
                "stale": stale or bool(live_snapshot.get("rate_stale")),
                "reason": None if (live_rate is not None or tier != TIER_UNKNOWN) else "no_tariff_source",
            }
        )
        return result

    def _state(entity_id: Any) -> tuple[str, Mapping[str, Any]] | None:
        if not isinstance(entity_id, str) or not entity_id:
            return None
        found = state_getter(entity_id)
        if found is None:
            return None
        state, attributes = found
        return str(state), attributes or {}

    def _read_rate() -> tuple[float | None, str]:
        found = _state(raw.get("tou_rate_entity"))
        if found is None:
            return None, ""
        state, attributes = found
        if state.strip().lower() in ("unavailable", "unknown", ""):
            return None, ""
        value = to_float(state)
        if value is None or not math.isfinite(value):
            return None, ""
        return value, str(attributes.get("unit_of_measurement") or "")

    mode = str(raw.get("tou_tier_source") or SOURCE_AUTO)
    tier = TIER_UNKNOWN
    rate: float | None = None
    unit = ""
    reason: str | None = None

    found_period = _state(raw.get("tou_period_entity"))
    if found_period is not None and mode in (SOURCE_AUTO, SOURCE_PERIOD):
        period_state, _attributes = found_period
        if period_state.strip().lower() not in ("unavailable", "unknown", ""):
            tier = normalize_period_with_aliases(period_state, raw)
            if tier != TIER_UNKNOWN:
                rate, unit = _read_rate()

    if tier == TIER_UNKNOWN and mode in (SOURCE_AUTO, SOURCE_FLAGS):
        raw_flags = raw.get("tou_flag_entities")
        if isinstance(raw_flags, Mapping):
            for candidate, entity_id in raw_flags.items():
                found = _state(entity_id)
                if found is not None and found[0] == "on" and candidate in TIERS:
                    tier = str(candidate)
                    rate, unit = _read_rate()
                    break

    window_rate: float | None = None
    if tier == TIER_UNKNOWN and mode in (SOURCE_AUTO, SOURCE_RATE):
        window_rate, _end = _rate_window_current(raw, now_local)
        if window_rate is not None:
            rate = window_rate
            tier = tier_from_rate(rate, raw)
    else:
        window_rate, _end = _rate_window_current(raw, now_local)
        if rate is None and window_rate is not None:
            rate = window_rate

    if tier == TIER_UNKNOWN and mode in (SOURCE_AUTO, SOURCE_RATE):
        if rate is None and window_rate is None:
            rate, unit = _read_rate()
        else:
            if rate is not None and not unit:
                _rate, rate_unit = _read_rate()
                unit = rate_unit
        if rate is not None:
            tier = tier_from_rate(rate, raw)

    next_change = None
    next_tier = None
    found_next = _state(raw.get("tou_next_change_entity"))
    if found_next is not None:
        try:
            next_change = float(found_next[0])
        except ValueError:
            next_change = None
    next_tier_value = raw.get("tou_next_change_tier")
    if next_tier_value in TIERS:
        next_tier = str(next_tier_value)
    elif found_next is not None:
        found_next_period = _state(raw.get("tou_next_period_entity"))
        if found_next_period is not None:
            mapped = normalize_period_with_aliases(found_next_period[0], raw)
            if mapped != TIER_UNKNOWN:
                next_tier = mapped
    if next_tier is None:
        found_next_rate = _state(raw.get("tou_next_rate_entity"))
        if found_next_rate is not None:
            next_rate = to_float(found_next_rate[0])
            if next_rate is not None and thresholds_present(raw):
                next_tier = tier_from_rate(next_rate, raw)

    available = tier != TIER_UNKNOWN or rate is not None
    if not available:
        reason = "no_tariff_source" if not raw.get("tou_rate_entity") and not raw.get("tou_period_entity") else "tariff_unavailable"
    result.update(
        {
            "available": available,
            "tier": tier,
            "rate": rate,
            "rate_unit": unit,
            "next_change": next_change,
            "next_tier": next_tier,
            "reason": reason,
        }
    )
    return result


def effective_tariff_settings(settings: Mapping[str, Any]) -> dict[str, Any]:
    """Return just the tariff fields (without the reuse toggle)."""
    return {key: settings.get(key, TARIFF_DEFAULTS.get(key)) for key in TARIFF_FIELDS}
