"""Authenticated websocket API for the EnergyAccountant panel."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from .const import (
    DOMAIN,
    PROFILE_TYPE_ESTIMATOR,
    PROFILE_TYPE_EXTERNAL_ENERGY,
    PROFILE_TYPE_TABLE,
)
from .core.categories import list_category_definitions
from .core.profile import profile_ownership, profile_to_public, revision_config
from .core.rating import compare_power_to_rating
from .core.schema import ProfileConfigError, analyze_typed_config

_LOGGER = logging.getLogger(__name__)


def _get_manager(hass: HomeAssistant) -> Any | None:
    return (hass.data.get(DOMAIN) or {}).get("manager")


def _profile_summary(manager: Any, profile_id: str) -> dict[str, Any] | None:
    profile = manager.get_profile(profile_id)
    if profile is None:
        return None
    accounter = manager.get_accounter(profile_id)
    config = profile.get("config") or {}
    status = manager.get_status(profile_id)
    return {
        "id": profile.get("id"),
        "type": profile.get("type"),
        "ownership": profile_ownership(profile),
        "name": profile.get("name"),
        "enabled": bool(profile.get("enabled", True)),
        "organization": profile.get("organization"),
        "revision": profile.get("revision"),
        "revision_count": len(profile.get("revisions") or []),
        "category": profile_to_public(profile).get("category"),
        "rating": profile_to_public(profile).get("rating"),
        "rating_check": compare_power_to_rating(
            status.power_w if status.available else None,
            profile.get("rating"),
        ),
        "effective_from": profile.get("effective_from"),
        "updated_at": profile.get("updated_at"),
        "created_at": profile.get("created_at"),
        "breakdown_axis_id": config.get("breakdown_axis_id"),
        "status": status.as_dict(),
        "energy_kwh": manager.profile_energy_kwh(profile_id),
        "generation": accounter.generation if accounter is not None else None,
    }


def _profile_payload(manager: Any, profile_id: str) -> dict[str, Any] | None:
    profile = manager.get_profile(profile_id)
    if profile is None:
        return None
    public = profile_to_public(profile)
    accounter = manager.get_accounter(profile_id)
    status = manager.get_status(profile_id)
    public["status"] = status.as_dict()
    public["rating_check"] = compare_power_to_rating(
        status.power_w if status.available else None,
        profile.get("rating"),
    )
    public["energy_kwh"] = manager.profile_energy_kwh(profile_id)
    public["generation"] = accounter.generation if accounter is not None else None
    if accounter is not None:
        public["breakdown_totals_kwh"] = {
            level: round(value / 1000.0, 4) for level, value in accounter.breakdown_totals_wh.items()
        }
        public["breakdown_unattributed_kwh"] = round(accounter.breakdown_unattributed_wh / 1000.0, 4)
    return public


def _issues_json(issues: Any) -> list[dict[str, Any]]:
    return [issue.as_dict() if hasattr(issue, "as_dict") else dict(issue) for issue in issues]


def async_register_commands(hass: HomeAssistant) -> None:
    data = hass.data.setdefault(DOMAIN, {})
    if data.get("websocket_registered"):
        return
    commands = [
        websocket_list_profiles,
        websocket_get_profile,
        websocket_get_revision,
        websocket_save_profile,
        websocket_delete_profile,
        websocket_validate_profile,
        websocket_preview_profile,
        websocket_set_breakdown,
        websocket_reset_energy,
        websocket_list_generations,
        websocket_list_providers,
        websocket_list_categories,
        websocket_get_settings,
        websocket_save_settings,
        websocket_config_sync_get,
        websocket_config_sync_set,
        websocket_config_sync_resolve,
        websocket_get_overview,
        websocket_list_automations,
        websocket_scan_automations,
        websocket_approve_automation,
        websocket_confirm_automation,
        websocket_cancel_automation_add,
        websocket_dismiss_automation,
        websocket_set_automation_enabled,
        websocket_delete_automation,
        websocket_reconcile_period,
        websocket_train_profile,
        websocket_list_proposals,
        websocket_get_proposal,
        websocket_approve_proposal,
        websocket_reject_proposal,
        websocket_propose_calibration,
        websocket_list_calibration_proposals,
        websocket_get_calibration_proposal,
        websocket_approve_calibration_proposal,
        websocket_reject_calibration_proposal,
        websocket_start_evaluation,
        websocket_stop_evaluation,
        websocket_get_evaluation,
        websocket_confirm_evaluation,
        websocket_apply_evaluation,
        websocket_list_learning,
        websocket_apply_learning,
        websocket_get_detected_activity,
    ]
    for command in commands:
        websocket_api.async_register_command(hass, command)
    data["websocket_registered"] = True


@websocket_api.websocket_command({vol.Required("type"): "energyaccountant/list_profiles"})
@websocket_api.async_response
async def websocket_list_profiles(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    profiles = [
        summary
        for profile_id in manager.profile_ids
        if (summary := _profile_summary(manager, profile_id)) is not None
    ]
    profiles.sort(key=lambda item: str(item.get("name") or "").lower())
    connection.send_result(msg["id"], {"profiles": profiles})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/get_profile",
        vol.Required("profile_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_profile(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    payload = _profile_payload(manager, msg["profile_id"])
    if payload is None:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    connection.send_result(
        msg["id"],
        {
            "profile": payload,
            "generation_history": [
                entry for entry in manager.generation_history if entry.get("profile_id") == msg["profile_id"]
            ][-20:],
            "calibration": manager.calibration_info(msg["profile_id"]),
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/get_revision",
        vol.Required("profile_id"): str,
        vol.Required("revision"): vol.Coerce(int),
    }
)
@websocket_api.async_response
async def websocket_get_revision(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    profile = manager.get_profile(msg["profile_id"])
    if profile is None:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    snapshot = revision_config(profile, msg["revision"])
    if snapshot is None:
        connection.send_error(msg["id"], "not_found", "Saved version not found")
        return
    connection.send_result(msg["id"], {"revision": snapshot})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/save_profile",
        vol.Optional("profile_id"): vol.Any(None, str),
        vol.Optional("name"): str,
        vol.Optional("enabled"): bool,
        vol.Optional("organization"): dict,
        vol.Optional("category"): vol.Any(None, dict),
        vol.Optional("rating"): vol.Any(None, dict),
        vol.Optional("config"): dict,
        vol.Optional("profile_type"): vol.In(
            [PROFILE_TYPE_TABLE, PROFILE_TYPE_EXTERNAL_ENERGY, PROFILE_TYPE_ESTIMATOR]
        ),
    }
)
@websocket_api.async_response
async def websocket_save_profile(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    profile_id = msg.get("profile_id")

    if profile_id:
        existing = manager.get_profile(profile_id)
        if existing is None:
            connection.send_error(msg["id"], "not_found", "Device profile not found")
            return
        profile_type = existing.get("type") or PROFILE_TYPE_TABLE
        if "profile_type" in msg and msg["profile_type"] != profile_type:
            connection.send_error(msg["id"], "invalid_format", "The device profile type cannot be changed")
            return
        issues: list[Any] = []
        normalized = None
        if "config" in msg:
            normalized, issues = analyze_typed_config(msg["config"], profile_type)
            if normalized is None:
                connection.send_result(
                    msg["id"],
                    {"saved": False, "issues": _issues_json(issues), "profile": None},
                )
                return
            old_config = existing.get("config") or {}
            if profile_type == PROFILE_TYPE_ESTIMATOR and (
                old_config.get("provider") != normalized.get("provider")
                or old_config.get("source_id") != normalized.get("source_id")
            ):
                connection.send_result(
                    msg["id"],
                    {
                        "saved": False,
                        "issues": [
                            {
                                "severity": "error",
                                "code": "immutable_source",
                                "message": "The integration and device ID cannot be changed after saving. Create a new device profile for a different device.",
                                "context": {},
                            }
                        ],
                        "profile": None,
                    },
                )
                return
            if profile_type == PROFILE_TYPE_EXTERNAL_ENERGY and old_config.get(
                "accounting_mode"
            ) != normalized.get("accounting_mode"):
                connection.send_result(
                    msg["id"],
                    {
                        "saved": False,
                        "issues": [
                            {
                                "severity": "error",
                                "code": "immutable_accounting_mode",
                                "message": "Where the energy total comes from cannot be changed after saving. Create a new device profile instead.",
                                "context": {},
                            }
                        ],
                        "profile": None,
                    },
                )
                return
        kwargs: dict[str, Any] = {}
        for field in ("name", "enabled", "organization", "category", "rating"):
            if field in msg:
                kwargs[field] = msg[field]
        if "config" in msg:
            kwargs["config"] = normalized
        try:
            updated = await manager.async_update_profile(profile_id, **kwargs)
        except ProfileConfigError as exc:
            connection.send_result(
                msg["id"],
                {"saved": False, "issues": _issues_json(exc.issues), "profile": None},
            )
            return
        except (ValueError, KeyError) as exc:
            connection.send_error(msg["id"], "invalid_format", str(exc))
            return
        connection.send_result(
            msg["id"],
            {
                "saved": True,
                "issues": _issues_json(issues),
                "profile": _profile_payload(manager, updated["id"]),
            },
        )
        return

    if "name" not in msg or "config" not in msg:
        connection.send_error(msg["id"], "invalid_format", "A new device profile needs a name and configuration")
        return
    profile_type = msg.get("profile_type", PROFILE_TYPE_TABLE)
    normalized, issues = analyze_typed_config(msg["config"], profile_type)
    if normalized is None:
        connection.send_result(
            msg["id"],
            {"saved": False, "issues": _issues_json(issues), "profile": None},
        )
        return
    try:
        profile = await manager.async_create_profile(
            name=msg["name"],
            enabled=msg.get("enabled", True),
            organization=msg.get("organization"),
            category=msg.get("category"),
            rating=msg.get("rating"),
            config=normalized,
            profile_type=profile_type,
        )
    except ProfileConfigError as exc:
        connection.send_result(
            msg["id"],
            {"saved": False, "issues": _issues_json(exc.issues), "profile": None},
        )
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(
        msg["id"],
        {
            "saved": True,
            "issues": _issues_json(issues),
            "profile": _profile_payload(manager, profile["id"]),
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/delete_profile",
        vol.Required("profile_id"): str,
    }
)
@websocket_api.async_response
async def websocket_delete_profile(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        await manager.async_delete_profile(msg["profile_id"])
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    connection.send_result(msg["id"], {"deleted": True})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/validate_profile",
        vol.Required("config"): dict,
        vol.Optional("profile_type"): vol.In(
            [PROFILE_TYPE_TABLE, PROFILE_TYPE_EXTERNAL_ENERGY, PROFILE_TYPE_ESTIMATOR]
        ),
    }
)
@websocket_api.async_response
async def websocket_validate_profile(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    profile_type = msg.get("profile_type", PROFILE_TYPE_TABLE)
    connection.send_result(msg["id"], manager.validate_public(msg["config"], profile_type))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/preview_profile",
        vol.Optional("profile_id"): vol.Any(None, str),
        vol.Optional("config"): dict,
        vol.Optional("profile_type"): vol.In(
            [PROFILE_TYPE_TABLE, PROFILE_TYPE_EXTERNAL_ENERGY, PROFILE_TYPE_ESTIMATOR]
        ),
    }
)
@websocket_api.async_response
async def websocket_preview_profile(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    if msg.get("config") is None and not msg.get("profile_id"):
        connection.send_error(msg["id"], "invalid_format", "Provide a configuration or a device profile ID")
        return
    profile_type = msg.get("profile_type", PROFILE_TYPE_TABLE)
    try:
        result = manager.preview_public(
            config=msg.get("config"),
            profile_id=msg.get("profile_id"),
            profile_type=profile_type,
        )
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    except (ValueError, ProfileConfigError) as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/set_breakdown",
        vol.Required("profile_id"): str,
        vol.Required("breakdown_axis_id"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def websocket_set_breakdown(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        await manager.async_set_breakdown(msg["profile_id"], msg["breakdown_axis_id"])
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    except ProfileConfigError as exc:
        connection.send_result(
            msg["id"],
            {"saved": False, "issues": _issues_json(exc.issues), "profile": None},
        )
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(
        msg["id"],
        {"saved": True, "issues": [], "profile": _profile_payload(manager, msg["profile_id"])},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/reset_energy",
        vol.Required("profile_id"): str,
    }
)
@websocket_api.async_response
async def websocket_reset_energy(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        entry = await manager.async_reset_energy(msg["profile_id"])
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "not_owned", str(exc))
        return
    connection.send_result(
        msg["id"],
        {"reset": entry, "profile": _profile_payload(manager, msg["profile_id"])},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/list_generations",
        vol.Optional("profile_id"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def websocket_list_generations(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    profile_id = msg.get("profile_id")
    history = [
        entry
        for entry in manager.generation_history
        if profile_id is None or entry.get("profile_id") == profile_id
    ]
    connection.send_result(msg["id"], {"generations": history[-100:]})


@websocket_api.websocket_command({vol.Required("type"): "energyaccountant/list_providers"})
@websocket_api.async_response
async def websocket_list_providers(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(msg["id"], manager.provider_overview(refresh=True))


@websocket_api.websocket_command({vol.Required("type"): "energyaccountant/list_categories"})
@websocket_api.async_response
async def websocket_list_categories(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(msg["id"], list_category_definitions())


@websocket_api.websocket_command({vol.Required("type"): "energyaccountant/get_settings"})
@websocket_api.async_response
async def websocket_get_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(msg["id"], manager.settings_payload())


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/save_settings",
        vol.Optional("reference_power_entity"): vol.Any(None, str),
        vol.Optional("reference_energy_entity"): vol.Any(None, str),
        vol.Optional("electrical_system"): vol.Any(None, str),
        vol.Optional("custom_voltages"): vol.Any(
            None, [vol.Any(int, float, str)]
        ),
        vol.Optional("tariff_reuse_thermalaccountant"): bool,
        vol.Optional("tariff"): dict,
    }
)
@websocket_api.async_response
async def websocket_save_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    kwargs: dict[str, Any] = {}
    for field in (
        "reference_power_entity",
        "reference_energy_entity",
        "electrical_system",
        "custom_voltages",
        "tariff_reuse_thermalaccountant",
        "tariff",
    ):
        if field in msg:
            kwargs[field] = msg[field]
    try:
        await manager.async_update_settings(**kwargs)
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(msg["id"], manager.settings_payload())


@websocket_api.websocket_command({vol.Required("type"): "energyaccountant/config_sync/get"})
@websocket_api.async_response
async def websocket_config_sync_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(msg["id"], manager._config_sync.snapshot())


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/config_sync/set",
        vol.Required("enabled"): bool,
    }
)
@websocket_api.async_response
async def websocket_config_sync_set(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    result = await manager._config_sync.async_set_enabled(bool(msg["enabled"]))
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/config_sync/resolve",
        vol.Required("block_id"): str,
        vol.Required("value"): vol.Any(dict, None),
    }
)
@websocket_api.async_response
async def websocket_config_sync_resolve(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    sync = manager._config_sync
    try:
        sync.store.resolve(msg["block_id"], msg["value"])
    except ValueError as exc:
        connection.send_error(msg["id"], "no_conflict", str(exc))
        return
    await sync.async_flush()
    if sync.enabled:
        await sync.async_exchange()
        await sync.async_apply_remote_to_settings()
    connection.send_result(msg["id"], sync.snapshot())


@websocket_api.websocket_command({vol.Required("type"): "energyaccountant/get_overview"})
@websocket_api.async_response
async def websocket_get_overview(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(msg["id"], manager.overview_payload())


@websocket_api.websocket_command({vol.Required("type"): "energyaccountant/list_automations"})
@websocket_api.async_response
async def websocket_list_automations(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(msg["id"], manager.list_automations_payload())


@websocket_api.websocket_command({vol.Required("type"): "energyaccountant/scan_automations"})
@websocket_api.async_response
async def websocket_scan_automations(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(msg["id"], manager.scan_automations())


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/approve_automation",
        vol.Required("proposal_id"): str,
        vol.Optional("selections"): dict,
        vol.Optional("options"): dict,
    }
)
@websocket_api.async_response
async def websocket_approve_automation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_approve_automation(
            msg["proposal_id"],
            selections=msg.get("selections"),
            options=msg.get("options"),
        )
    except (KeyError, ValueError) as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/confirm_automation",
        vol.Required("proposal_id"): str,
        vol.Optional("automation_id"): str,
    }
)
@websocket_api.async_response
async def websocket_confirm_automation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_confirm_automation(
            msg["proposal_id"], msg.get("automation_id")
        )
    except (KeyError, ValueError) as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/cancel_automation_add",
        vol.Required("proposal_id"): str,
    }
)
@websocket_api.async_response
async def websocket_cancel_automation_add(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_cancel_automation_add(msg["proposal_id"])
    except KeyError as exc:
        connection.send_error(msg["id"], "not_found", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/dismiss_automation",
        vol.Required("proposal_id"): str,
    }
)
@websocket_api.async_response
async def websocket_dismiss_automation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_dismiss_automation(msg["proposal_id"])
    except KeyError as exc:
        connection.send_error(msg["id"], "not_found", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/set_automation_enabled",
        vol.Required("automation_id"): str,
        vol.Required("enabled"): bool,
    }
)
@websocket_api.async_response
async def websocket_set_automation_enabled(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_set_automation_enabled(
            msg["automation_id"], msg["enabled"]
        )
    except (KeyError, ValueError) as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/delete_automation",
        vol.Required("automation_id"): str,
    }
)
@websocket_api.async_response
async def websocket_delete_automation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_delete_automation(msg["automation_id"])
    except KeyError as exc:
        connection.send_error(msg["id"], "not_found", str(exc))
        return
    connection.send_result(msg["id"], result)


def _parse_iso_datetime(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/reconcile_period",
        vol.Required("start"): str,
        vol.Required("end"): str,
    }
)
@websocket_api.async_response
async def websocket_reconcile_period(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        start = _parse_iso_datetime(msg["start"])
        end = _parse_iso_datetime(msg["end"])
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", f"The date and time is not valid: {exc}")
        return
    if end <= start:
        connection.send_error(msg["id"], "invalid_format", "The end time must be after the start time.")
        return
    if (end - start).total_seconds() > 366 * 86400:
        connection.send_error(msg["id"], "invalid_format", "The period can be at most 366 days long.")
        return
    report = await manager.async_reconcile_period(start, end)
    connection.send_result(msg["id"], report)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/train_profile",
        vol.Required("profile_id"): str,
        vol.Required("start"): str,
        vol.Required("end"): str,
        vol.Optional("window_seconds", default=300.0): vol.All(
            vol.Coerce(float), vol.Range(min=60, max=3600)
        ),
        vol.Optional("baseline_coordinate"): dict,
        vol.Optional("seed", default=0): vol.Coerce(int),
    }
)
@websocket_api.async_response
async def websocket_train_profile(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        start = _parse_iso_datetime(msg["start"])
        end = _parse_iso_datetime(msg["end"])
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", f"The date and time is not valid: {exc}")
        return
    if end <= start:
        connection.send_error(msg["id"], "invalid_format", "The end time must be after the start time.")
        return
    if (end - start).total_seconds() > 90 * 86400:
        connection.send_error(msg["id"], "invalid_format", "History learning can cover at most 90 days.")
        return
    try:
        result = await manager.async_train_profile(
            msg["profile_id"],
            start,
            end,
            window_seconds=float(msg.get("window_seconds", 300.0)),
            baseline_coordinate=msg.get("baseline_coordinate"),
            seed=int(msg.get("seed", 0)),
        )
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/list_proposals",
        vol.Optional("profile_id"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def websocket_list_proposals(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(
        msg["id"], {"proposals": manager.list_proposals(msg.get("profile_id"))}
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/get_proposal",
        vol.Required("proposal_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_proposal(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    proposal = manager.get_proposal(msg["proposal_id"])
    if proposal is None:
        connection.send_error(msg["id"], "not_found", "Suggestion not found")
        return
    connection.send_result(msg["id"], {"proposal": proposal})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/approve_proposal",
        vol.Required("proposal_id"): str,
    }
)
@websocket_api.async_response
async def websocket_approve_proposal(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_approve_proposal(msg["proposal_id"])
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Suggestion not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_state", str(exc))
        return
    connection.send_result(
        msg["id"],
        {
            "proposal": result["proposal"],
            "profile": _profile_payload(manager, result["profile_id"]),
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/reject_proposal",
        vol.Required("proposal_id"): str,
        vol.Optional("note"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def websocket_reject_proposal(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        proposal = await manager.async_reject_proposal(msg["proposal_id"], msg.get("note"))
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Suggestion not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_state", str(exc))
        return
    connection.send_result(msg["id"], {"proposal": proposal})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/propose_calibration",
        vol.Required("profile_id"): str,
    }
)
@websocket_api.async_response
async def websocket_propose_calibration(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_propose_calibration(msg["profile_id"])
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/list_calibration_proposals",
        vol.Optional("profile_id"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def websocket_list_calibration_proposals(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(
        msg["id"],
        {"proposals": manager.list_calibration_proposals(msg.get("profile_id"))},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/get_calibration_proposal",
        vol.Required("proposal_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_calibration_proposal(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    proposal = manager.get_calibration_proposal(msg["proposal_id"])
    if proposal is None:
        connection.send_error(msg["id"], "not_found", "Adjustment suggestion not found")
        return
    connection.send_result(msg["id"], {"proposal": proposal})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/approve_calibration_proposal",
        vol.Required("proposal_id"): str,
    }
)
@websocket_api.async_response
async def websocket_approve_calibration_proposal(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_approve_calibration_proposal(msg["proposal_id"])
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Adjustment suggestion not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_state", str(exc))
        return
    connection.send_result(
        msg["id"],
        {
            "proposal": result["proposal"],
            "profile": _profile_payload(manager, result["profile_id"]),
            "calibration": manager.calibration_info(result["profile_id"]),
            "generation": result["generation"],
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/reject_calibration_proposal",
        vol.Required("proposal_id"): str,
        vol.Optional("note"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def websocket_reject_calibration_proposal(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        proposal = await manager.async_reject_calibration_proposal(
            msg["proposal_id"], msg.get("note")
        )
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Adjustment suggestion not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_state", str(exc))
        return
    connection.send_result(msg["id"], {"proposal": proposal})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/start_evaluation",
        vol.Required("profile_id"): str,
        vol.Optional("plan_id"): vol.Any(None, str),
        vol.Optional("duration_s"): vol.Any(
            None, vol.All(vol.Coerce(float), vol.Range(min=0.1, max=86400))
        ),
    }
)
@websocket_api.async_response
async def websocket_start_evaluation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        session = await manager.async_start_evaluation(
            msg["profile_id"],
            plan_id=msg.get("plan_id"),
            duration_s=msg.get("duration_s"),
        )
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(msg["id"], {"session": session})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/stop_evaluation",
        vol.Required("profile_id"): str,
    }
)
@websocket_api.async_response
async def websocket_stop_evaluation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        result = await manager.async_stop_evaluation(msg["profile_id"])
    except KeyError:
        connection.send_error(msg["id"], "not_found", "No active evaluation for this device")
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/get_evaluation",
        vol.Required("profile_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_evaluation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(msg["id"], manager.get_evaluation(msg["profile_id"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/confirm_evaluation",
        vol.Required("profile_id"): str,
    }
)
@websocket_api.async_response
async def websocket_confirm_evaluation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        session = manager.confirm_evaluation(msg["profile_id"])
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_state", str(exc))
        return
    connection.send_result(msg["id"], {"session": session})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/apply_evaluation",
        vol.Required("profile_id"): str,
        vol.Optional("apply_cells", default=True): bool,
        vol.Optional("apply_rating", default=False): bool,
        vol.Optional("replace_cells", default=False): bool,
    }
)
@websocket_api.async_response
async def websocket_apply_evaluation(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        updated = await manager.async_apply_evaluation(
            msg["profile_id"],
            apply_cells=bool(msg.get("apply_cells", True)),
            apply_rating=bool(msg.get("apply_rating", False)),
            replace_cells=bool(msg.get("replace_cells", False)),
        )
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(
        msg["id"],
        {"profile": _profile_payload(manager, updated["id"])},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/list_learning",
        vol.Optional("profile_id"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def websocket_list_learning(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    snapshot = manager.learning_snapshot()
    profile_id = msg.get("profile_id")
    if profile_id:
        transitions = snapshot.get("transitions", {})
        evaluations = snapshot.get("evaluations", {})
        snapshot = {
            "transitions": {profile_id: transitions.get(profile_id)} if profile_id in transitions else {},
            "evaluations": {profile_id: evaluations.get(profile_id)} if profile_id in evaluations else {},
        }
    connection.send_result(msg["id"], snapshot)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/apply_learning",
        vol.Required("profile_id"): str,
        vol.Optional("state_ids"): vol.Any(None, [str]),
    }
)
@websocket_api.async_response
async def websocket_apply_learning(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    try:
        updated = await manager.async_apply_learning(
            msg["profile_id"], msg.get("state_ids")
        )
    except KeyError:
        connection.send_error(msg["id"], "not_found", "Device profile not found")
        return
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_format", str(exc))
        return
    connection.send_result(
        msg["id"],
        {"profile": _profile_payload(manager, updated["id"])},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "energyaccountant/get_detected_activity",
        vol.Optional("profile_id"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def websocket_get_detected_activity(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _get_manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "EnergyAccountant is not loaded")
        return
    connection.send_result(msg["id"], manager.list_detected_activity(msg.get("profile_id")))
