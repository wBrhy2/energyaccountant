"""Recorder history acquisition for the trainer.

Separate from the pure resampling and fitting code so another history source
(tests, imports, future providers) can replace it without touching the trainer.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


async def async_fetch_entity_states(
    hass: HomeAssistant,
    start: datetime,
    end: datetime,
    entity_ids: list[str] | tuple[str, ...],
) -> dict[str, list[dict[str, Any]]]:
    """Fetch state history samples for entities over a period.

    Returns {entity_id: [{"timestamp", "state", "attributes"}, ...]}. Returns
    an empty mapping when recorder is unavailable or the query fails.
    """
    ids = sorted({str(entity_id) for entity_id in entity_ids if entity_id})
    if not ids or end <= start:
        return {}
    try:
        from homeassistant.components.recorder import history
    except ImportError:  # pragma: no cover - recorder is optional
        return {}

    def _query() -> Any:
        return history.get_significant_states(
            hass,
            start,
            end,
            ids,
            include_start_time_state=True,
            significant_changes_only=False,
        )

    try:
        raw = await hass.async_add_executor_job(_query)
    except Exception:
        _LOGGER.debug("Recorder history query failed; trainer history unavailable", exc_info=True)
        return {}
    if not isinstance(raw, Mapping):
        return {}

    result: dict[str, list[dict[str, Any]]] = {}
    for entity_id, states in raw.items():
        if not isinstance(states, list):
            continue
        samples: list[dict[str, Any]] = []
        for state in states:
            timestamp = getattr(state, "last_updated", None) or getattr(state, "last_changed", None)
            if timestamp is None:
                continue
            samples.append(
                {
                    "timestamp": timestamp.timestamp(),
                    "state": getattr(state, "state", None),
                    "attributes": dict(getattr(state, "attributes", {}) or {}),
                }
            )
        result[str(entity_id)] = samples
    return result
