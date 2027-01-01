"""Sidebar panel registration for EnergyAccountant."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.frontend import async_register_built_in_panel, async_remove_panel
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import PANEL_NAME, PANEL_URL_PATH, asset_version

_LOGGER = logging.getLogger(__name__)

PANEL_URL = "/energyaccountant/energyaccountant-panel.js"


async def async_register_panel(hass: HomeAssistant) -> None:
    """Register the static sidebar panel for EnergyAccountant."""
    data = hass.data.setdefault("energyaccountant", {})
    if data.get("panel_registered"):
        return
    panel_js = Path(__file__).parent / "frontend" / "energyaccountant-panel.js"
    if not panel_js.exists():
        _LOGGER.warning("EnergyAccountant panel JS not found at %s", panel_js)
        return
    try:
        await hass.http.async_register_static_paths([StaticPathConfig(PANEL_URL, str(panel_js), False)])
    except RuntimeError:
        _LOGGER.debug("EnergyAccountant static path already registered")
    version = asset_version(panel_js)
    try:
        async_register_built_in_panel(
            hass,
            component_name="custom",
            sidebar_title="EnergyAccountant",
            sidebar_icon="mdi:lightning-bolt",
            frontend_url_path=PANEL_URL_PATH,
            update=True,
            config={
                "_panel_custom": {
                    "name": PANEL_NAME,
                    "embed_iframe": False,
                    "trust_external": False,
                    "js_url": f"{PANEL_URL}?v={version}",
                }
            },
        )
    except ValueError:
        _LOGGER.debug("EnergyAccountant panel already registered")
    data["panel_registered"] = True


async def async_unregister_panel(hass: HomeAssistant) -> None:
    """Remove the sidebar panel when the entry unloads."""
    data = hass.data.get("energyaccountant") or {}
    if not data.get("panel_registered"):
        return
    try:
        async_remove_panel(hass, PANEL_URL_PATH)
    except Exception:  # pragma: no cover - defensive cleanup
        _LOGGER.debug("Could not remove EnergyAccountant panel", exc_info=True)
    data.pop("panel_registered", None)
