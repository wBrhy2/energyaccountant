"""Recorder statistics query used by period reconciliation."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


async def async_fetch_statistics(
    hass: HomeAssistant,
    start: datetime,
    end: datetime,
    entity_ids: list[str],
) -> dict[str, list[dict[str, Any]]]:
    """Query hourly recorder statistics for energy entities.

    Returns an empty mapping when recorder is unavailable or the query fails;
    missing statistics remain missing in the reconciliation report.
    """
    if not entity_ids:
        return {}
    try:
        from homeassistant.components.recorder import statistics
    except ImportError:  # pragma: no cover - recorder is optional
        return {}

    def _query() -> Any:
        return statistics.statistics_during_period(
            hass,
            start,
            end,
            set(entity_ids),
            "hour",
            None,
            {"change", "state", "last_reset"},
        )

    try:
        result = await hass.async_add_executor_job(_query)
    except Exception:
        _LOGGER.debug("Recorder statistics query failed; reporting missing statistics", exc_info=True)
        return {}
    if not isinstance(result, dict):
        return {}
    clean: dict[str, list[dict[str, Any]]] = {}
    for key, rows in result.items():
        if isinstance(rows, list):
            clean[str(key)] = [dict(row) for row in rows if isinstance(row, Mapping)]
    return clean
