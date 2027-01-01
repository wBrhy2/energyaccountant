"""EnergyAccountant Home Assistant integration.

Home Assistant imports are intentionally lazy so the pure core modules under
``core`` can be imported and tested without Home Assistant installed.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from .const import DOMAIN, VERSION

__all__ = ["DOMAIN", "async_setup_entry", "async_unload_entry"]

_LOGGER = logging.getLogger(__name__)


async def _async_check_version_mismatch(hass: Any) -> None:
    """Compare in-memory VERSION (from boot) with manifest.json on disk."""
    from homeassistant.helpers import issue_registry as ir

    manifest_path = Path(__file__).parent / "manifest.json"
    try:
        disk_version: str = await hass.async_add_executor_job(
            lambda: json.loads(manifest_path.read_text(encoding="utf-8"))["version"]
        )
    except Exception:  # noqa: BLE001
        return

    if disk_version != VERSION:
        ir.async_create_issue(
            hass,
            DOMAIN,
            "restart_required",
            is_fixable=True,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="restart_required",
            translation_placeholders={"version": disk_version},
        )
        _LOGGER.warning(
            "EnergyAccountant on disk is %s but running %s - restart required",
            disk_version,
            VERSION,
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, "restart_required")


async def async_setup_entry(hass: Any, entry: Any) -> bool:
    """Set up the EnergyAccountant hub entry."""
    import voluptuous as vol
    from homeassistant.core import ServiceCall, SupportsResponse
    from homeassistant.exceptions import ConfigEntryNotReady

    from . import panel, websocket_api
    from .assistant import async_register_assistant
    from .heat_source_provider import HeatSourceProvider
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
    domain_data["heat_source_provider"] = HeatSourceProvider(manager)

    async def _config_sync_exchange(call: ServiceCall) -> dict[str, Any]:
        if call.data.get("protocol_version") != 1:
            return {
                "protocol_version": 1,
                "operations": [],
                "acks": [],
                "error": "protocol_mismatch",
            }
        current = (hass.data.get(DOMAIN) or {}).get("manager")
        if current is None:
            return {"protocol_version": 1, "operations": [], "acks": []}
        result: dict[str, Any] = await current._config_sync.async_receive(
            list(call.data.get("operations") or []),
            [str(item) for item in call.data.get("acks") or []],
        )
        return result

    if not hass.services.has_service(DOMAIN, "config_sync_exchange"):
        hass.services.async_register(
            DOMAIN,
            "config_sync_exchange",
            _config_sync_exchange,
            schema=vol.Schema(
                {
                    vol.Required("protocol_version"): int,
                    vol.Optional("operations", default=[]): list,
                    vol.Optional("acks", default=[]): list,
                }
            ),
            supports_response=SupportsResponse.ONLY,
        )

    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    await panel.async_register_panel(hass)
    unregister_assistant = async_register_assistant(hass)
    if unregister_assistant is not None:
        domain_data["assistant_api_unregister"] = unregister_assistant
    await _async_check_version_mismatch(hass)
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
    unregister_assistant = domain_data.pop("assistant_api_unregister", None)
    if callable(unregister_assistant):
        unregister_assistant()
    domain_data.pop("manager", None)
    domain_data.pop("store", None)
    domain_data.pop("entry_id", None)
    domain_data.pop("sensor_platform", None)
    domain_data.pop("heat_source_provider", None)
    return bool(unload_ok)
