"""Sensors for EnergyAccountant-owned profiles."""

from __future__ import annotations

import asyncio
import hashlib
from collections.abc import Callable
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, NAME, PROFILE_TYPE_EXTERNAL_ENERGY, VERSION
from .core.profile import profile_ownership
from .runtime import EnergyAccountantManager, ProfileStatus


class EnergyAccountantEntity(SensorEntity):
    """Base entity bound to one profile and one EnergyAccountant device."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: EnergyAccountantManager, profile_id: str) -> None:
        self._manager = manager
        self._profile_id = profile_id

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self._manager.add_profile_listener(self._profile_id, self.async_write_ha_state)
        )
        self.async_write_ha_state()

    @property
    def device_info(self) -> DeviceInfo | None:
        profile = self._manager.get_profile(self._profile_id)
        if profile is None:
            return None
        organization = profile.get("organization") or {}
        model = {
            "table": "Measured device",
            "external_energy": "Existing sensors",
            "estimator": "Integration estimate",
        }.get(str(profile.get("type") or "table"), "Device profile")
        return DeviceInfo(
            identifiers={(DOMAIN, self._profile_id)},
            name=profile.get("name") or "EnergyAccountant device",
            manufacturer=NAME,
            model=model,
            sw_version=VERSION,
            entry_type=DeviceEntryType.SERVICE,
            suggested_area=organization.get("area_id"),
        )


class PowerSensor(EnergyAccountantEntity):
    """Current estimated electrical power for a table profile."""

    _attr_translation_key = "power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 2

    def __init__(self, manager: EnergyAccountantManager, profile_id: str) -> None:
        super().__init__(manager, profile_id)
        self._attr_unique_id = f"{profile_id}_power"

    @property
    def available(self) -> bool:
        profile = self._manager.get_profile(self._profile_id)
        if profile is None or not profile.get("enabled", True):
            return False
        return self._manager.get_status(self._profile_id).available

    @property
    def native_value(self) -> float | None:
        status: ProfileStatus = self._manager.get_status(self._profile_id)
        return status.power_w if status.available else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        profile = self._manager.get_profile(self._profile_id) or {}
        status = self._manager.get_status(self._profile_id)
        attributes: dict[str, Any] = {
            "profile_id": self._profile_id,
            "profile_revision": profile.get("revision"),
            "unavailable_reason": status.reason,
        }
        if status.unavailable_axes:
            attributes["unavailable_axes"] = status.unavailable_axes
        if status.missing_corners:
            attributes["missing_corners"] = status.missing_corners
        if status.resolved:
            attributes["resolved_inputs"] = status.resolved
        if status.details:
            attributes["status_details"] = status.details
        return attributes


class EnergySensor(EnergyAccountantEntity):
    """Cumulative energy for a table profile, in kWh."""

    _attr_translation_key = "energy"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 3

    def __init__(self, manager: EnergyAccountantManager, profile_id: str) -> None:
        super().__init__(manager, profile_id)
        self._attr_unique_id = f"{profile_id}_energy"

    @property
    def available(self) -> bool:
        return self._manager.get_profile(self._profile_id) is not None

    @property
    def native_value(self) -> float | None:
        accounter = self._manager.get_accounter(self._profile_id)
        if accounter is None:
            return None
        return round(accounter.kwh, 4)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        accounter = self._manager.get_accounter(self._profile_id)
        attributes: dict[str, Any] = {"profile_id": self._profile_id}
        if accounter is not None:
            attributes["generation"] = accounter.generation
            attributes["generation_started_at"] = accounter.generation_started_at
            if accounter.breakdown_axis_id is not None:
                attributes["breakdown_axis_id"] = accounter.breakdown_axis_id
        return attributes


class BreakdownEnergySensor(EnergyAccountantEntity):
    """Cumulative energy for one breakdown level (or the unattributed bucket)."""

    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 3

    def __init__(
        self,
        manager: EnergyAccountantManager,
        profile_id: str,
        axis_id: str,
        level: str | None,
    ) -> None:
        super().__init__(manager, profile_id)
        self._axis_id = axis_id
        self._level = level
        token = "unattributed" if level is None else hashlib.sha1(level.encode("utf-8")).hexdigest()[:10]
        self._attr_unique_id = f"{profile_id}_breakdown_{axis_id}_{token}"

    @property
    def name(self) -> str | None:
        profile = self._manager.get_profile(self._profile_id) or {}
        axis_label = self._axis_id
        for axis in (profile.get("config") or {}).get("axes") or []:
            if axis.get("id") == self._axis_id:
                axis_label = axis.get("label") or axis.get("id") or self._axis_id
                break
        suffix = "Unattributed" if self._level is None else self._level
        return f"{axis_label} {suffix}"

    @property
    def available(self) -> bool:
        accounter = self._manager.get_accounter(self._profile_id)
        if accounter is None or accounter.breakdown_axis_id != self._axis_id:
            return False
        if self._level is None:
            return True
        return self._level in accounter.breakdown_totals_wh

    @property
    def native_value(self) -> float | None:
        accounter = self._manager.get_accounter(self._profile_id)
        if accounter is None or accounter.breakdown_axis_id != self._axis_id:
            return None
        value_wh: float | None
        if self._level is None:
            value_wh = accounter.breakdown_unattributed_wh
        else:
            value_wh = accounter.breakdown_totals_wh.get(self._level)
            if value_wh is None:
                return None
        return round(value_wh / 1000.0, 4)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "profile_id": self._profile_id,
            "breakdown_axis_id": self._axis_id,
            "level": self._level,
            "unattributed": self._level is None,
        }


class EnergyAccountantHubEntity(SensorEntity):
    """Base diagnostic entity on the EnergyAccountant hub device."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, manager: EnergyAccountantManager) -> None:
        self._manager = manager

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._manager.add_residual_listener(self.async_write_ha_state))
        self.async_write_ha_state()

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, "hub")},
            name=NAME,
            manufacturer=NAME,
            model="Hub",
            sw_version=VERSION,
            entry_type=DeviceEntryType.SERVICE,
        )


class ReferencePowerSensor(EnergyAccountantHubEntity):
    """Whole-house reference power selected in settings."""

    _attr_translation_key = "reference_power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 2

    def __init__(self, manager: EnergyAccountantManager) -> None:
        super().__init__(manager)
        self._attr_unique_id = f"{DOMAIN}_reference_power"

    @property
    def available(self) -> bool:
        return self._manager.residual_state().reference_available

    @property
    def native_value(self) -> float | None:
        return self._manager.residual_state().reference_power_w

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        status = self._manager.reference_status()
        return {
            "reference_power_entity": status["power_entity"],
            "reason": status["power_reason"],
        }


class ModeledPowerSensor(EnergyAccountantHubEntity):
    """Sum of currently available modeled load power."""

    _attr_translation_key = "modeled_power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 2

    def __init__(self, manager: EnergyAccountantManager) -> None:
        super().__init__(manager)
        self._attr_unique_id = f"{DOMAIN}_modeled_power"

    @property
    def available(self) -> bool:
        return True

    @property
    def native_value(self) -> float | None:
        return self._manager.residual_state().modeled_power_w

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        residual = self._manager.residual_state()
        return {
            "complete": residual.complete,
            "missing_profiles": list(residual.missing_profiles),
        }


class ResidualPowerSensor(EnergyAccountantHubEntity):
    """Live reference power minus available modeled loads."""

    _attr_translation_key = "residual_power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 2

    def __init__(self, manager: EnergyAccountantManager) -> None:
        super().__init__(manager)
        self._attr_unique_id = f"{DOMAIN}_residual_power"

    @property
    def available(self) -> bool:
        residual = self._manager.residual_state()
        return residual.configured and residual.reference_available

    @property
    def native_value(self) -> float | None:
        return self._manager.residual_state().residual_power_w

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        residual = self._manager.residual_state()
        return {
            "status": residual.status,
            "complete": residual.complete,
            "reference_entity": self._manager.settings.get("reference_power_entity"),
            "modeled_power_w": residual.modeled_power_w,
            "missing_profiles": list(residual.missing_profiles),
        }


class ResidualStatusSensor(EnergyAccountantHubEntity):
    """Whether the live residual covers every enabled load."""

    _attr_translation_key = "residual_status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["not_configured", "complete", "incomplete", "reference_unavailable"]

    def __init__(self, manager: EnergyAccountantManager) -> None:
        super().__init__(manager)
        self._attr_unique_id = f"{DOMAIN}_residual_status"

    @property
    def available(self) -> bool:
        return True

    @property
    def native_value(self) -> str:
        return self._manager.residual_state().status

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        residual = self._manager.residual_state()
        return {
            "complete": residual.complete,
            "missing_profiles": list(residual.missing_profiles),
        }


class EnergyAccountantSensorPlatform:
    """Creates, updates and removes profile entities as profiles change."""

    def __init__(
        self,
        hass: HomeAssistant,
        manager: EnergyAccountantManager,
        async_add_entities: AddEntitiesCallback,
    ) -> None:
        self._hass = hass
        self._manager = manager
        self._async_add_entities = async_add_entities
        self._entities: dict[str, dict[str, SensorEntity]] = {}
        self._lock = asyncio.Lock()
        self._unsub_global: Callable[[], None] | None = None

    async def async_start(self) -> None:
        self._unsub_global = self._manager.add_global_listener(self._on_global_event)
        self._async_add_entities(
            [
                ReferencePowerSensor(self._manager),
                ModeledPowerSensor(self._manager),
                ResidualPowerSensor(self._manager),
                ResidualStatusSensor(self._manager),
            ]
        )
        for profile_id in self._manager.profile_ids:
            await self._sync_profile(profile_id)

    @callback
    def _on_global_event(self, kind: str, profile_id: str) -> None:
        self._hass.async_create_task(self._async_handle_event(kind, profile_id))

    async def _async_handle_event(self, kind: str, profile_id: str) -> None:
        async with self._lock:
            if kind == "removed":
                await self._remove_profile_entities(profile_id)
            else:
                await self._sync_profile(profile_id)

    def _desired_specs(self, profile_id: str) -> dict[str, tuple[str, Any]]:
        specs: dict[str, tuple[str, Any]] = {}
        profile = self._manager.get_profile(profile_id)
        if profile is None:
            return specs
        ownership = profile_ownership(profile)
        if ownership.get("power") == "owned":
            specs["power"] = ("power", None)
        if ownership.get("energy") == "owned":
            specs["energy"] = ("energy", None)
        config = profile.get("config") or {}
        if profile.get("type") == PROFILE_TYPE_EXTERNAL_ENERGY:
            return specs
        axis_id = config.get("breakdown_axis_id")
        if not axis_id:
            return specs
        axis = None
        for candidate in config.get("axes") or []:
            if candidate.get("id") == axis_id:
                axis = candidate
                break
        if axis is None:
            return specs
        specs[f"breakdown:{axis_id}:__unattributed__"] = ("breakdown", (axis_id, None))
        for level in axis.get("levels") or []:
            specs[f"breakdown:{axis_id}:{level}"] = ("breakdown", (axis_id, str(level)))
        return specs

    def _create_entity(self, profile_id: str, spec: tuple[str, Any]) -> SensorEntity:
        kind, detail = spec
        if kind == "power":
            return PowerSensor(self._manager, profile_id)
        if kind == "energy":
            return EnergySensor(self._manager, profile_id)
        axis_id, level = detail
        return BreakdownEnergySensor(self._manager, profile_id, axis_id, level)

    async def _sync_profile(self, profile_id: str) -> None:
        if self._manager.get_profile(profile_id) is None:
            await self._remove_profile_entities(profile_id)
            return
        desired = self._desired_specs(profile_id)
        existing = self._entities.get(profile_id, {})
        for key in list(existing):
            if key not in desired:
                entity = existing.pop(key)
                await self._remove_entity(entity)
        added: list[SensorEntity] = []
        for key, spec in desired.items():
            if key not in existing:
                entity = self._create_entity(profile_id, spec)
                existing[key] = entity
                added.append(entity)
        self._entities[profile_id] = existing
        if added:
            self._async_add_entities(added)
        self._update_device(profile_id)

    async def _remove_entity(self, entity: SensorEntity) -> None:
        """Remove one entity from Home Assistant and from the entity registry."""
        entity_id = entity.entity_id
        await entity.async_remove(force_remove=True)
        if not entity_id:
            return
        registry = er.async_get(self._hass)
        if registry.async_get(entity_id) is not None:
            registry.async_remove(entity_id)

    async def _remove_profile_entities(self, profile_id: str) -> None:
        existing = self._entities.pop(profile_id, {})
        for entity in existing.values():
            await self._remove_entity(entity)
        registry = dr.async_get(self._hass)
        device = registry.async_get_device(identifiers={(DOMAIN, profile_id)})
        if device is not None:
            registry.async_remove_device(device.id)

    def _update_device(self, profile_id: str) -> None:
        profile = self._manager.get_profile(profile_id)
        if profile is None:
            return
        registry = dr.async_get(self._hass)
        device = registry.async_get_device(identifiers={(DOMAIN, profile_id)})
        if device is None:
            return
        registry.async_update_device(device.id, name=profile.get("name"))


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    manager: EnergyAccountantManager = hass.data[DOMAIN]["manager"]
    platform = EnergyAccountantSensorPlatform(hass, manager, async_add_entities)
    await platform.async_start()
    hass.data[DOMAIN]["sensor_platform"] = platform
