"""Adapter for the versioned ThermalAccountant tariff contract.

No ThermalAccountant module is imported. The provider is discovered in
``hass.data["thermalaccountant"]["tariff_provider"]`` and checked against the
supported contract version, mirroring the electrical estimator adapter.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .core.tariff import TARIFF_FIELDS, normalize_tariff_settings

THERMALACCOUNTANT_DOMAIN = "thermalaccountant"
SUPPORTED_CONTRACT_VERSION = 1


def read_tariff_provider(hass: Any) -> dict[str, Any]:
    """Return the provider's config and snapshot, or an unavailable result."""
    container = (getattr(hass, "data", {}) or {}).get(THERMALACCOUNTANT_DOMAIN)
    provider = container.get("tariff_provider") if isinstance(container, Mapping) else None
    if provider is None:
        return {"available": False, "reason": "not_loaded", "config": None, "snapshot": None}
    contract = getattr(provider, "contract_version", None)
    if contract != SUPPORTED_CONTRACT_VERSION:
        return {
            "available": False,
            "reason": "contract_mismatch",
            "contract_version": contract,
            "config": None,
            "snapshot": None,
        }
    try:
        raw_config = provider.get_config()
        snapshot = provider.get_snapshot()
    except Exception:  # noqa: BLE001 - a broken provider must not break EnergyAccountant
        return {"available": False, "reason": "provider_error", "config": None, "snapshot": None}
    if not isinstance(raw_config, Mapping) or not isinstance(snapshot, Mapping):
        return {"available": False, "reason": "invalid_contract", "config": None, "snapshot": None}
    try:
        config = normalize_tariff_settings(
            {key: raw_config.get(key) for key in TARIFF_FIELDS},
            include_reuse=False,
        )
    except ValueError:
        return {"available": False, "reason": "invalid_config", "config": None, "snapshot": None}
    # Keep all keys present so the read-only view can show empty fields too.
    complete_config = {key: config.get(key) for key in TARIFF_FIELDS}
    return {
        "available": True,
        "reason": None,
        "contract_version": contract,
        "config": complete_config,
        "snapshot": dict(snapshot),
        "currency": raw_config.get("currency"),
    }


def state_getter(hass: Any) -> Callable[[str], tuple[str, Mapping[str, Any]] | None]:
    """Return a state lookup function suitable for pure tariff resolution."""
    states = getattr(hass, "states", None)

    def _get(entity_id: str) -> tuple[str, Mapping[str, Any]] | None:
        if states is None or not entity_id:
            return None
        state = states.get(entity_id)
        if state is None:
            return None
        return str(state.state), dict(getattr(state, "attributes", {}) or {})

    return _get
