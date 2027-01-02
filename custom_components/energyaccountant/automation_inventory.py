"""Build the pure automation inventory snapshot from Home Assistant registries."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er


def _floor_registry(hass: HomeAssistant) -> Any:
    try:
        from homeassistant.helpers import floor_registry as fr

        return fr.async_get(hass)
    except Exception:
        return None


def _entry_value(entry: Any, *names: str) -> Any:
    for name in names:
        value = getattr(entry, name, None)
        if value is not None:
            return value
    return None


def async_build_inventory(hass: HomeAssistant) -> dict[str, Any]:
    """Return normalized entities, devices, areas and floors for discovery."""
    entity_registry = er.async_get(hass)
    device_registry = dr.async_get(hass)
    area_registry = ar.async_get(hass)
    floor_registry = _floor_registry(hass)

    areas: dict[str, dict[str, Any]] = {}
    for area in area_registry.async_list_areas():
        floor_id = str(_entry_value(area, "floor_id") or "")
        floor_name = ""
        if floor_id and floor_registry is not None:
            floor = floor_registry.async_get_floor(floor_id)
            floor_name = str(getattr(floor, "name", "") or "")
        areas[area.id] = {
            "area_id": area.id,
            "name": area.name,
            "floor_id": floor_id or None,
            "floor_name": floor_name or None,
        }

    floors: dict[str, dict[str, Any]] = {}
    if floor_registry is not None:
        for floor in floor_registry.async_list_floors():
            floors[floor.floor_id] = {
                "floor_id": floor.floor_id,
                "name": floor.name,
            }

    devices: dict[str, dict[str, Any]] = {}
    for device in device_registry.devices.values():
        area_id = str(getattr(device, "area_id", "") or "")
        area = areas.get(area_id) or {}
        devices[device.id] = {
            "device_id": device.id,
            "name": str(getattr(device, "name_by_user", None) or getattr(device, "name", None) or ""),
            "area_id": area_id or None,
            "floor_id": area.get("floor_id"),
            "manufacturer": getattr(device, "manufacturer", None),
            "model": getattr(device, "model", None),
            "identifiers": [list(item) for item in (getattr(device, "identifiers", None) or [])],
        }

    entities: dict[str, dict[str, Any]] = {}
    for state in hass.states.async_all():
        entry = entity_registry.async_get(state.entity_id)
        attributes = dict(getattr(state, "attributes", {}) or {})
        device_id = str(getattr(entry, "device_id", "") or "") if entry is not None else ""
        device = devices.get(device_id) or {}
        area_id = ""
        if entry is not None:
            area_id = str(getattr(entry, "area_id", "") or "")
        if not area_id:
            area_id = str(device.get("area_id") or "")
        area = areas.get(area_id) or {}
        name = ""
        if entry is not None:
            name = str(getattr(entry, "name", None) or getattr(entry, "original_name", None) or "")
        if not name:
            name = str(getattr(state, "name", None) or state.entity_id)
        disabled = bool(getattr(entry, "disabled_by", None)) if entry is not None else False
        hidden = bool(getattr(entry, "hidden_by", None)) if entry is not None else False
        labels = list(getattr(entry, "labels", None) or []) if entry is not None else []
        platform = str(getattr(entry, "platform", "") or "") if entry is not None else ""
        unit = ""
        if entry is not None:
            unit = str(getattr(entry, "unit_of_measurement", None) or "")
        if not unit:
            unit = str(attributes.get("unit_of_measurement") or "")
        device_class = ""
        if entry is not None:
            device_class = str(getattr(entry, "original_device_class", None) or getattr(entry, "device_class", None) or "")
        if not device_class:
            device_class = str(attributes.get("device_class") or "")
        entities[state.entity_id] = {
            "entity_id": state.entity_id,
            "name": name,
            "domain": state.entity_id.split(".", 1)[0],
            "state": state.state,
            "attributes": attributes,
            "device_id": device_id or None,
            "device_name": device.get("name"),
            "area_id": area_id or None,
            "area_name": area.get("name"),
            "floor_id": area.get("floor_id"),
            "floor_name": area.get("floor_name"),
            "platform": platform,
            "device_class": device_class or None,
            "unit": unit or None,
            "disabled_by": disabled,
            "hidden_by": hidden,
            "labels": labels,
        }

    # Entities in the registry without a current state are still visible to the
    # user as unavailable candidates. Add them so a mapping can explain why.
    for entry in entity_registry.entities.values():
        if entry.entity_id in entities:
            continue
        if entry.disabled_by:
            continue
        device_id = str(getattr(entry, "device_id", "") or "")
        device = devices.get(device_id) or {}
        area_id = str(getattr(entry, "area_id", "") or device.get("area_id") or "")
        area = areas.get(area_id) or {}
        entities[entry.entity_id] = {
            "entity_id": entry.entity_id,
            "name": str(getattr(entry, "name", None) or getattr(entry, "original_name", None) or entry.entity_id),
            "domain": entry.entity_id.split(".", 1)[0],
            "state": "unavailable",
            "attributes": {},
            "device_id": device_id or None,
            "device_name": device.get("name"),
            "area_id": area_id or None,
            "area_name": area.get("name"),
            "floor_id": area.get("floor_id"),
            "floor_name": area.get("floor_name"),
            "platform": str(getattr(entry, "platform", "") or ""),
            "device_class": getattr(entry, "original_device_class", None) or getattr(entry, "device_class", None),
            "unit": getattr(entry, "unit_of_measurement", None),
            "disabled_by": bool(getattr(entry, "disabled_by", None)),
            "hidden_by": bool(getattr(entry, "hidden_by", None)),
            "labels": list(getattr(entry, "labels", None) or []),
        }

    return {
        "entities": entities,
        "devices": devices,
        "areas": areas,
        "floors": floors,
    }
