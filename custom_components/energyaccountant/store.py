"""Home Assistant Store wrapper for the versioned EnergyAccountant document."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import CURRENT_SCHEMA_VERSION, SAVE_DELAY_SECONDS, STORAGE_KEY
from .core.document import Document, migrate_document

_LOGGER = logging.getLogger(__name__)


class _EnergyAccountantStorage(Store[Document]):
    """Store subclass that wires Home Assistant wrapper migrations to the core."""

    async def _async_migrate_func(
        self,
        old_major_version: int,
        old_minor_version: int,
        old_data: Any,
    ) -> Document:
        document = dict(old_data) if isinstance(old_data, dict) else {}
        document.setdefault("schema_version", old_major_version)
        migrated = migrate_document(document)
        _LOGGER.info(
            "Migrated EnergyAccountant storage from wrapper version %s to %s",
            old_major_version,
            CURRENT_SCHEMA_VERSION,
        )
        return migrated


class EnergyAccountantStore:
    """Load, migrate, debounce-save and flush the integration document."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[Document] = _EnergyAccountantStorage(
            hass, CURRENT_SCHEMA_VERSION, STORAGE_KEY
        )

    async def async_load(self) -> Document:
        raw = await self._store.async_load()
        document = migrate_document(raw)
        return document

    def async_delay_save(self, data_func: Any, delay: float = SAVE_DELAY_SECONDS) -> None:
        self._store.async_delay_save(data_func, delay)

    async def async_save(self, data: Document) -> None:
        await self._store.async_save(data)

    def _manager(self) -> Any | None:
        from .const import DOMAIN

        return (self._hass.data.get(DOMAIN) or {}).get("manager")

    def get_settings(self) -> dict[str, Any]:
        """Settings accessor for the config sync adapter."""
        manager = self._manager()
        if manager is None:
            return {}
        result = manager.get_settings()
        return result if isinstance(result, dict) else {}

    async def async_save_settings(self, changes: dict[str, Any]) -> dict[str, Any]:
        """Merge settings changes through the manager and persist."""
        manager = self._manager()
        if manager is None:
            return {}
        result = await manager.async_save_settings(changes)
        return result if isinstance(result, dict) else {}
