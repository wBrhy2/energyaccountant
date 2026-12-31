"""EnergyAccountant Home Assistant integration.

Home Assistant imports are intentionally lazy so the pure core modules under
``core`` can be imported and tested without Home Assistant installed.
"""

from __future__ import annotations

from typing import Any

from .const import DOMAIN

__all__ = ["DOMAIN", "async_setup", "async_setup_entry", "async_unload_entry"]


async def async_setup(hass: Any, config: Any) -> bool:
    """Register websocket commands once when the integration loads."""
    from . import websocket_api

    websocket_api.async_register_commands(hass)
    return True


async def async_setup_entry(hass: Any, entry: Any) -> bool:
    """Set up the EnergyAccountant hub entry."""
    from homeassistant.exceptions import ConfigEntryNotReady

    from . import panel, websocket_api
    from .runtime import EnergyAccountantManager
    from .store import EnergyAccountantStore

    domain_data = hass.data.setdefault(DOMAIN, {})
    websocket_api.async_register_commands(hass)
    domain_data["entry_id"] = entry.entry_id

    store = EnergyAccountantStore(hass)
    manager = EnergyAccountantManager(hass, store)
    try:
        await manager.async_load()
    except ValueError as exc:
        raise ConfigEntryNotReady(str(exc)) from exc
    domain_data["store"] = store
    domain_data["manager"] = manager

    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    await panel.async_register_panel(hass)
    return True


async def async_unload_entry(hass: Any, entry: Any) -> bool:
    """Unload the hub entry, flushing totals and removing the panel."""
    from . import panel

    domain_data = hass.data.get(DOMAIN) or {}
    manager = domain_data.get("manager")
    unload_ok = await hass.config_entries.async_unload_platforms(entry, ["sensor"])
    if manager is not None:
        await manager.async_shutdown()
    await panel.async_unregister_panel(hass)
    domain_data.pop("manager", None)
    domain_data.pop("store", None)
    domain_data.pop("entry_id", None)
    domain_data.pop("sensor_platform", None)
    return bool(unload_ok)
