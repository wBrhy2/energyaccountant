"""AI assistant and MCP tools for EnergyAccountant.

Home Assistant exposes every registered LLM API through the Model Context
Protocol server integration. This module registers one API named
``EnergyAccountant`` with tools that mirror the panel and websocket actions.
The tool names use the ``energyaccountant__`` prefix required by Home
Assistant.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import llm

from .const import (
    DOMAIN,
    PROFILE_TYPE_ESTIMATOR,
    PROFILE_TYPE_EXTERNAL_ENERGY,
    PROFILE_TYPE_TABLE,
)
from .core.automation_catalog import build_automation_config, stable_automation_id
from .core.categories import list_category_definitions
from .core.profile import profile_ownership, profile_to_public
from .core.rating import compare_power_to_rating
from .core.schema import ProfileConfigError, analyze_typed_config

_LOGGER = logging.getLogger(__name__)

ASSISTANT_API_ID = DOMAIN
ASSISTANT_API_NAME = "EnergyAccountant"
PROFILE_TYPES = [PROFILE_TYPE_TABLE, PROFILE_TYPE_EXTERNAL_ENERGY, PROFILE_TYPE_ESTIMATOR]

API_PROMPT = (
    "Use these tools to inspect and manage EnergyAccountant. A device profile is a "
    "measured device, existing sensors, or an integration estimate. In measured device "
    "configuration JSON, the keys axes, levels, and cells mean device inputs, input "
    "values, and measured combinations. The generation field in energy data is the "
    "energy reset count. Only saved readings, real power sensors, integration "
    "estimates, and active switch-off automations add energy. Approval tools change "
    "future settings or saved readings and never rewrite past energy totals. Read a "
    "profile or suggestion before approving or saving it. Automation tools can map "
    "Home Assistant entities to the automation catalog. Use "
    "energyaccountant__get_automation_mapping_guidance before proposing a mapping. "
    "Prefer same-device and same-area candidates, show close alternatives, and treat "
    "lights, computers, media and network clients as inferred presence rather than "
    "direct occupancy."
)


def _manager(hass: HomeAssistant) -> Any:
    manager = (hass.data.get(DOMAIN) or {}).get("manager")
    if manager is None:
        raise HomeAssistantError("EnergyAccountant is not loaded")
    return manager


def _issues_json(issues: Any) -> list[dict[str, Any]]:
    return [issue.as_dict() if hasattr(issue, "as_dict") else dict(issue) for issue in issues]


def _parse_iso_datetime(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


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


def _tool_result(data: dict[str, Any]) -> Any:
    """Return a ToolResult on Home Assistant versions that have it."""
    result_cls = getattr(llm, "ToolResult", None)
    if result_cls is not None:
        try:
            return result_cls(data=data)
        except TypeError:
            return result_cls(content=data)
    return data


def _register_tools(hass: HomeAssistant) -> list[Any]:
    class BaseTool(llm.Tool):
        integration = DOMAIN
        title = ""
        read_only = False
        destructive = False
        idempotent = False

        def __init__(self) -> None:
            annotations_cls = getattr(llm, "ToolAnnotations", None)
            if annotations_cls is not None:
                self.annotations = annotations_cls(
                    read_only=self.read_only,
                    destructive=self.destructive,
                    idempotent=self.idempotent,
                    open_world=False,
                )

        async def async_call(
            self, hass: HomeAssistant, tool_input: Any, llm_context: Any
        ) -> Any:
            raise NotImplementedError

    class GetOverviewTool(BaseTool):
        name = "energyaccountant__get_overview"
        title = "Get EnergyAccountant overview"
        description = (
            "Return current total power, energy, unaccounted power, tariff state, "
            "savings summary, and each device profile with live status."
        )
        parameters = vol.Schema({})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            return _tool_result(_manager(hass).overview_payload())

    class ListProfilesTool(BaseTool):
        name = "energyaccountant__list_profiles"
        title = "List device profiles"
        description = "List every device profile with type, status, saved version, and energy total."
        parameters = vol.Schema({})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            profiles = [
                summary
                for profile_id in manager.profile_ids
                if (summary := _profile_summary(manager, profile_id)) is not None
            ]
            profiles.sort(key=lambda item: str(item.get("name") or "").lower())
            return _tool_result({"profiles": profiles})

    class GetProfileTool(BaseTool):
        name = "energyaccountant__get_profile"
        title = "Get device profile"
        description = (
            "Return one device profile with configuration, live status, energy reset "
            "history, and setting adjustment state."
        )
        parameters = vol.Schema({vol.Required("profile_id"): str})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            profile_id = str(tool_input.tool_args["profile_id"])
            payload = _profile_payload(manager, profile_id)
            if payload is None:
                raise HomeAssistantError("Device profile not found")
            resets = [
                entry
                for entry in manager.generation_history
                if entry.get("profile_id") == profile_id
            ][-20:]
            return _tool_result(
                {
                    "profile": payload,
                    "energy_resets": resets,
                    "setting_adjustment": manager.calibration_info(profile_id),
                }
            )

    class ListDeviceTypesTool(BaseTool):
        name = "energyaccountant__list_device_types"
        title = "List device types"
        description = (
            "List device types with typical power states, surge, cycling behavior, "
            "parameters, entity fields, and evaluation plans."
        )
        parameters = vol.Schema({})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            return _tool_result(list_category_definitions())

    class GetSettingsTool(BaseTool):
        name = "energyaccountant__get_settings"
        title = "Get EnergyAccountant settings"
        description = (
            "Return whole-home meter sensors, electrical supply voltages, tariff "
            "configuration and live tariff state, and configuration sync state."
        )
        parameters = vol.Schema({})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            return _tool_result(_manager(hass).settings_payload())

    class SaveSettingsTool(BaseTool):
        name = "energyaccountant__save_settings"
        title = "Save EnergyAccountant settings"
        description = (
            "Update whole-home meter sensors, electrical system, custom voltages, or "
            "tariff settings. Omitted fields stay unchanged. Conflicting shared tariff "
            "blocks must be resolved first."
        )
        parameters = vol.Schema(
            {
                vol.Optional("reference_power_entity"): vol.Any(None, str),
                vol.Optional("reference_energy_entity"): vol.Any(None, str),
                vol.Optional("electrical_system"): vol.Any(None, str),
                vol.Optional("custom_voltages"): vol.Any(None, [vol.Any(int, float, str)]),
                vol.Optional("tariff_reuse_thermalaccountant"): bool,
                vol.Optional("tariff"): dict,
            }
        )
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            kwargs = {
                key: tool_input.tool_args[key]
                for key in (
                    "reference_power_entity",
                    "reference_energy_entity",
                    "electrical_system",
                    "custom_voltages",
                    "tariff_reuse_thermalaccountant",
                    "tariff",
                )
                if key in tool_input.tool_args
            }
            try:
                await manager.async_update_settings(**kwargs)
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(manager.settings_payload())

    class ValidateProfileTool(BaseTool):
        name = "energyaccountant__validate_profile"
        title = "Validate a device profile configuration"
        description = (
            "Check a device profile configuration before saving. Returns validation "
            "issues, combination count, missing combinations, and still-to-measure list."
        )
        parameters = vol.Schema(
            {
                vol.Required("config"): dict,
                vol.Optional("profile_type", default=PROFILE_TYPE_TABLE): vol.In(PROFILE_TYPES),
            }
        )
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            profile_type = str(tool_input.tool_args.get("profile_type") or PROFILE_TYPE_TABLE)
            return _tool_result(manager.validate_public(tool_input.tool_args["config"], profile_type))

    class PreviewProfileTool(BaseTool):
        name = "energyaccountant__preview_profile"
        title = "Preview current device power"
        description = (
            "Calculate the current power estimate for a saved profile ID or a draft "
            "configuration, with unavailable reason and missing combinations."
        )
        parameters = vol.Schema(
            {
                vol.Optional("profile_id"): vol.Any(None, str),
                vol.Optional("config"): dict,
                vol.Optional("profile_type", default=PROFILE_TYPE_TABLE): vol.In(PROFILE_TYPES),
            }
        )
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            config = tool_input.tool_args.get("config")
            profile_id = tool_input.tool_args.get("profile_id")
            if config is None and not profile_id:
                raise HomeAssistantError("Provide a configuration or a device profile ID")
            profile_type = str(tool_input.tool_args.get("profile_type") or PROFILE_TYPE_TABLE)
            try:
                result = manager.preview_public(
                    config=config,
                    profile_id=profile_id,
                    profile_type=profile_type,
                )
            except KeyError as exc:
                raise HomeAssistantError("Device profile not found") from exc
            except (ValueError, ProfileConfigError) as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(result)

    class SaveProfileTool(BaseTool):
        name = "energyaccountant__save_profile"
        title = "Create or update a device profile"
        description = (
            "Create a new device profile or update a saved one. A new profile needs a "
            "name and config. Updating config saves a new version. Profile type, "
            "integration estimate source, and existing sensor energy mode cannot change "
            "after creation. Invalid configs return issues and are not saved."
        )
        parameters = vol.Schema(
            {
                vol.Optional("profile_id"): vol.Any(None, str),
                vol.Optional("name"): str,
                vol.Optional("enabled"): bool,
                vol.Optional("organization"): dict,
                vol.Optional("category"): vol.Any(None, dict),
                vol.Optional("rating"): vol.Any(None, dict),
                vol.Optional("config"): dict,
                vol.Optional("profile_type"): vol.In(PROFILE_TYPES),
            }
        )

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            args = tool_input.tool_args
            profile_id = args.get("profile_id")
            if profile_id:
                existing = manager.get_profile(str(profile_id))
                if existing is None:
                    raise HomeAssistantError("Device profile not found")
                profile_type = existing.get("type") or PROFILE_TYPE_TABLE
                if "profile_type" in args and args["profile_type"] != profile_type:
                    raise HomeAssistantError("The device profile type cannot be changed")
                issues: list[Any] = []
                normalized: Any = None
                if "config" in args:
                    normalized, issues = analyze_typed_config(args["config"], profile_type)
                    if normalized is None:
                        return _tool_result(
                            {"saved": False, "issues": _issues_json(issues), "profile": None}
                        )
                kwargs: dict[str, Any] = {}
                for field in ("name", "enabled", "organization", "category", "rating"):
                    if field in args:
                        kwargs[field] = args[field]
                if "config" in args:
                    kwargs["config"] = normalized
                try:
                    updated = await manager.async_update_profile(str(profile_id), **kwargs)
                except ProfileConfigError as exc:
                    return _tool_result(
                        {"saved": False, "issues": _issues_json(exc.issues), "profile": None}
                    )
                except (ValueError, KeyError) as exc:
                    raise HomeAssistantError(str(exc)) from exc
                return _tool_result(
                    {
                        "saved": True,
                        "issues": _issues_json(issues),
                        "profile": _profile_payload(manager, updated["id"]),
                    }
                )

            if "name" not in args or "config" not in args:
                raise HomeAssistantError("A new device profile needs a name and configuration")
            profile_type = str(args.get("profile_type") or PROFILE_TYPE_TABLE)
            normalized, issues = analyze_typed_config(args["config"], profile_type)
            if normalized is None:
                return _tool_result(
                    {"saved": False, "issues": _issues_json(issues), "profile": None}
                )
            try:
                profile = await manager.async_create_profile(
                    name=args["name"],
                    enabled=args.get("enabled", True),
                    organization=args.get("organization"),
                    category=args.get("category"),
                    rating=args.get("rating"),
                    config=normalized,
                    profile_type=profile_type,
                )
            except ProfileConfigError as exc:
                return _tool_result(
                    {"saved": False, "issues": _issues_json(exc.issues), "profile": None}
                )
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(
                {
                    "saved": True,
                    "issues": _issues_json(issues),
                    "profile": _profile_payload(manager, profile["id"]),
                }
            )

    class DeleteProfileTool(BaseTool):
        name = "energyaccountant__delete_profile"
        title = "Delete a device profile"
        description = "Delete a device profile, its saved versions, and its energy totals."
        parameters = vol.Schema({vol.Required("profile_id"): str})
        destructive = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                await manager.async_delete_profile(str(tool_input.tool_args["profile_id"]))
            except KeyError as exc:
                raise HomeAssistantError("Device profile not found") from exc
            return _tool_result({"deleted": True})

    class ResetEnergyTool(BaseTool):
        name = "energyaccountant__reset_energy"
        title = "Reset a device energy total"
        description = (
            "Start a new recorded period for one device profile and keep the previous "
            "total in energy reset history."
        )
        parameters = vol.Schema({vol.Required("profile_id"): str})
        destructive = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            profile_id = str(tool_input.tool_args["profile_id"])
            try:
                entry = await manager.async_reset_energy(profile_id)
            except KeyError as exc:
                raise HomeAssistantError("Device profile not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(
                {"energy_reset": entry, "profile": _profile_payload(manager, profile_id)}
            )

    class ListEnergyResetsTool(BaseTool):
        name = "energyaccountant__list_energy_resets"
        title = "List energy resets"
        description = "List recorded energy resets, optionally for one device profile."
        parameters = vol.Schema({vol.Optional("profile_id"): vol.Any(None, str)})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            profile_id = tool_input.tool_args.get("profile_id")
            history = [
                entry
                for entry in manager.generation_history
                if profile_id is None or entry.get("profile_id") == profile_id
            ]
            return _tool_result({"energy_resets": history[-100:]})

    class ReconcilePeriodTool(BaseTool):
        name = "energyaccountant__reconcile_period"
        title = "Compare recorded energy over a period"
        description = (
            "Compare whole-home and device energy statistics between two ISO times, "
            "with coverage, shares, missing hours, and missing sensors."
        )
        parameters = vol.Schema(
            {
                vol.Required("start"): str,
                vol.Required("end"): str,
            }
        )
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                start = _parse_iso_datetime(str(tool_input.tool_args["start"]))
                end = _parse_iso_datetime(str(tool_input.tool_args["end"]))
            except ValueError as exc:
                raise HomeAssistantError(f"The date and time is not valid: {exc}") from exc
            if end <= start:
                raise HomeAssistantError("The end time must be after the start time.")
            if (end - start).total_seconds() > 366 * 86400:
                raise HomeAssistantError("The period can be at most 366 days long.")
            return _tool_result(await manager.async_reconcile_period(start, end))

    class ListAutomationsTool(BaseTool):
        name = "energyaccountant__list_automations"
        title = "List suggested and tracked automations"
        description = (
            "Return suggested automations, tracked automation records with savings "
            "ledgers, and the savings summary."
        )
        parameters = vol.Schema({})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            return _tool_result(_manager(hass).list_automations_payload())

    class ScanAutomationsTool(BaseTool):
        name = "energyaccountant__scan_automations"
        title = "Find automation suggestions"
        description = (
            "Scan measured profiles and the Home Assistant entity inventory for "
            "standby, idle, presence, water heater, dehumidifier, solar, price and "
            "load-shedding automation proposals. Returns updated suggestions with "
            "ranked entity candidates and close alternatives."
        )
        parameters = vol.Schema({})
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            return _tool_result(_manager(hass).scan_automations())

    class ListAutomationCatalogTool(BaseTool):
        name = "energyaccountant__list_automation_catalog"
        title = "List the automation catalog"
        description = (
            "Return every automation kind and path, its roles, option schema, "
            "helpers, savings model and safety constraints."
        )
        parameters = vol.Schema({})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            return _tool_result(_manager(hass).automation_catalog_payload())

    class GetAutomationMappingGuidanceTool(BaseTool):
        name = "energyaccountant__get_automation_mapping_guidance"
        title = "Get entity mapping guidance"
        description = (
            "Return the catalog, the current Home Assistant entity and device "
            "inventory, current proposals, heuristic ranking rules and a prompt for "
            "mapping entities to automation paths. Does not change anything."
        )
        parameters = vol.Schema({})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            return _tool_result(_manager(hass).automation_mapping_guidance())

    class PreviewAutomationConfigTool(BaseTool):
        name = "energyaccountant__preview_automation_config"
        title = "Preview an automation config"
        description = (
            "Build a Home Assistant automation config from a catalog path, explicit "
            "role bindings and option values. Returns a preview only and never adds "
            "or changes an automation."
        )
        parameters = vol.Schema(
            {
                vol.Required("path_id"): str,
                vol.Required("bindings"): dict,
                vol.Optional("options", default={}): dict,
                vol.Optional("name"): vol.Any(None, str),
            }
        )
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            args = tool_input.tool_args
            try:
                target = args["bindings"].get("target")
                targets = target if isinstance(target, list) else ([target] if target else [])
                automation_id = stable_automation_id("preview", str(args["path_id"]), [str(item) for item in targets])
                config = build_automation_config(
                    str(args["path_id"]),
                    automation_id=automation_id,
                    bindings=args["bindings"],
                    options=args.get("options"),
                    name=args.get("name"),
                )
            except (KeyError, ValueError, TypeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result({"path_id": args["path_id"], "automation_id": automation_id, "config": config})

    class DismissAutomationTool(BaseTool):
        name = "energyaccountant__dismiss_automation"
        title = "Dismiss an automation suggestion"
        description = "Dismiss an automation suggestion and stop suggesting it again."
        parameters = vol.Schema({vol.Required("proposal_id"): str})

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                result = await manager.async_dismiss_automation(str(tool_input.tool_args["proposal_id"]))
            except KeyError as exc:
                raise HomeAssistantError("Automation suggestion not found") from exc
            return _tool_result(result)

    class SetAutomationEnabledTool(BaseTool):
        name = "energyaccountant__set_automation_enabled"
        title = "Pause or resume automation savings tracking"
        description = "Pause or resume savings tracking for an added automation."
        parameters = vol.Schema(
            {
                vol.Required("automation_id"): str,
                vol.Required("enabled"): bool,
            }
        )
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                result = await manager.async_set_automation_enabled(
                    str(tool_input.tool_args["automation_id"]),
                    bool(tool_input.tool_args["enabled"]),
                )
            except (KeyError, ValueError) as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(result)

    class DeleteAutomationTool(BaseTool):
        name = "energyaccountant__delete_automation"
        title = "Stop tracking an automation"
        description = (
            "Stop tracking an automation and its savings ledger. The Home Assistant "
            "automation itself stays."
        )
        parameters = vol.Schema({vol.Required("automation_id"): str})
        destructive = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                result = await manager.async_delete_automation(
                    str(tool_input.tool_args["automation_id"])
                )
            except KeyError as exc:
                raise HomeAssistantError("Automation not found") from exc
            return _tool_result(result)

    class ListHistorySuggestionsTool(BaseTool):
        name = "energyaccountant__list_history_suggestions"
        title = "List suggestions from history"
        description = "List saved power-value suggestions learned from recorded history."
        parameters = vol.Schema({vol.Optional("profile_id"): vol.Any(None, str)})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            return _tool_result(
                {"suggestions": manager.list_proposals(tool_input.tool_args.get("profile_id"))}
            )

    class GetHistorySuggestionTool(BaseTool):
        name = "energyaccountant__get_history_suggestion"
        title = "Get a suggestion from history"
        description = "Return one learned power-value suggestion with diagnostics and issues."
        parameters = vol.Schema({vol.Required("proposal_id"): str})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            suggestion = _manager(hass).get_proposal(str(tool_input.tool_args["proposal_id"]))
            if suggestion is None:
                raise HomeAssistantError("Suggestion not found")
            return _tool_result({"suggestion": suggestion})

    class TrainProfileTool(BaseTool):
        name = "energyaccountant__train_profile"
        title = "Learn power values from history"
        description = (
            "Analyze recorded history for a measured device profile and create a "
            "reviewable suggestion. Covers at most 90 days. Nothing is applied until "
            "the suggestion is approved."
        )
        parameters = vol.Schema(
            {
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

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            args = tool_input.tool_args
            try:
                start = _parse_iso_datetime(str(args["start"]))
                end = _parse_iso_datetime(str(args["end"]))
            except ValueError as exc:
                raise HomeAssistantError(f"The date and time is not valid: {exc}") from exc
            if end <= start:
                raise HomeAssistantError("The end time must be after the start time.")
            if (end - start).total_seconds() > 90 * 86400:
                raise HomeAssistantError("History learning can cover at most 90 days.")
            try:
                result = await manager.async_train_profile(
                    str(args["profile_id"]),
                    start,
                    end,
                    window_seconds=float(args.get("window_seconds", 300.0)),
                    baseline_coordinate=args.get("baseline_coordinate"),
                    seed=int(args.get("seed", 0)),
                )
            except KeyError as exc:
                raise HomeAssistantError("Device profile not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(result)

    class ApproveHistorySuggestionTool(BaseTool):
        name = "energyaccountant__approve_history_suggestion"
        title = "Approve a suggestion from history"
        description = (
            "Approve a learned power-value suggestion and save it as a new profile "
            "version. Past energy totals stay unchanged."
        )
        parameters = vol.Schema({vol.Required("proposal_id"): str})

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                result = await manager.async_approve_proposal(
                    str(tool_input.tool_args["proposal_id"])
                )
            except KeyError as exc:
                raise HomeAssistantError("Suggestion not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(
                {
                    "suggestion": result["proposal"],
                    "profile": _profile_payload(manager, result["profile_id"]),
                }
            )

    class RejectHistorySuggestionTool(BaseTool):
        name = "energyaccountant__reject_history_suggestion"
        title = "Reject a suggestion from history"
        description = "Reject a learned power-value suggestion and record a note."
        parameters = vol.Schema(
            {
                vol.Required("proposal_id"): str,
                vol.Optional("note"): vol.Any(None, str),
            }
        )

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                suggestion = await manager.async_reject_proposal(
                    str(tool_input.tool_args["proposal_id"]),
                    tool_input.tool_args.get("note"),
                )
            except KeyError as exc:
                raise HomeAssistantError("Suggestion not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result({"suggestion": suggestion})

    class ListSettingSuggestionsTool(BaseTool):
        name = "energyaccountant__list_setting_suggestions"
        title = "List setting adjustment suggestions"
        description = "List suggested changes to an integration estimate's settings."
        parameters = vol.Schema({vol.Optional("profile_id"): vol.Any(None, str)})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            return _tool_result(
                {
                    "suggestions": manager.list_calibration_proposals(
                        tool_input.tool_args.get("profile_id")
                    )
                }
            )

    class GetSettingSuggestionTool(BaseTool):
        name = "energyaccountant__get_setting_suggestion"
        title = "Get a setting adjustment suggestion"
        description = "Return one setting adjustment suggestion with evidence diagnostics."
        parameters = vol.Schema({vol.Required("proposal_id"): str})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            suggestion = _manager(hass).get_calibration_proposal(
                str(tool_input.tool_args["proposal_id"])
            )
            if suggestion is None:
                raise HomeAssistantError("Setting adjustment suggestion not found")
            return _tool_result({"suggestion": suggestion})

    class ProposeSettingChangesTool(BaseTool):
        name = "energyaccountant__propose_setting_changes"
        title = "Suggest setting changes from history"
        description = (
            "Use recorded whole-home evidence to suggest bounded changes to an "
            "integration estimate's adjustable settings. Nothing is applied until "
            "the suggestion is approved."
        )
        parameters = vol.Schema({vol.Required("profile_id"): str})

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                result = await manager.async_propose_calibration(
                    str(tool_input.tool_args["profile_id"])
                )
            except KeyError as exc:
                raise HomeAssistantError("Device profile not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(result)

    class ApproveSettingSuggestionTool(BaseTool):
        name = "energyaccountant__approve_setting_suggestion"
        title = "Approve a setting adjustment"
        description = (
            "Apply an approved setting adjustment to the estimate integration. "
            "Future estimates change; past energy totals stay the same."
        )
        parameters = vol.Schema({vol.Required("proposal_id"): str})

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                result = await manager.async_approve_calibration_proposal(
                    str(tool_input.tool_args["proposal_id"])
                )
            except KeyError as exc:
                raise HomeAssistantError("Setting adjustment suggestion not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result(
                {
                    "suggestion": result["proposal"],
                    "profile": _profile_payload(manager, result["profile_id"]),
                    "setting_adjustment": manager.calibration_info(result["profile_id"]),
                    "reset_count": result["generation"],
                }
            )

    class RejectSettingSuggestionTool(BaseTool):
        name = "energyaccountant__reject_setting_suggestion"
        title = "Reject a setting adjustment"
        description = "Reject a setting adjustment suggestion and record a note."
        parameters = vol.Schema(
            {
                vol.Required("proposal_id"): str,
                vol.Optional("note"): vol.Any(None, str),
            }
        )

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                suggestion = await manager.async_reject_calibration_proposal(
                    str(tool_input.tool_args["proposal_id"]),
                    tool_input.tool_args.get("note"),
                )
            except KeyError as exc:
                raise HomeAssistantError("Setting adjustment suggestion not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result({"suggestion": suggestion})

    class StartEvaluationTool(BaseTool):
        name = "energyaccountant__start_evaluation"
        title = "Start evaluating a device"
        description = (
            "Start a measurement session for one device profile. The device type "
            "chooses a safe plan. Automatic plans may switch the device briefly and "
            "restore its starting state."
        )
        parameters = vol.Schema(
            {
                vol.Required("profile_id"): str,
                vol.Optional("plan_id"): vol.Any(None, str),
                vol.Optional("duration_s"): vol.Any(
                    None, vol.All(vol.Coerce(float), vol.Range(min=0.1, max=86400))
                ),
            }
        )
        destructive = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            args = tool_input.tool_args
            try:
                session = await manager.async_start_evaluation(
                    str(args["profile_id"]),
                    plan_id=args.get("plan_id"),
                    duration_s=args.get("duration_s"),
                )
            except KeyError as exc:
                raise HomeAssistantError("Device profile not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result({"session": session})

    class StopEvaluationTool(BaseTool):
        name = "energyaccountant__stop_evaluation"
        title = "Stop evaluating a device"
        description = "Stop the active evaluation session for one device profile."
        parameters = vol.Schema({vol.Required("profile_id"): str})

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                result = await manager.async_stop_evaluation(str(tool_input.tool_args["profile_id"]))
            except KeyError as exc:
                raise HomeAssistantError("No active evaluation for this device") from exc
            return _tool_result(result)

    class GetEvaluationTool(BaseTool):
        name = "energyaccountant__get_evaluation"
        title = "Get an evaluation session or report"
        description = "Return the current evaluation session and latest report for a device."
        parameters = vol.Schema({vol.Required("profile_id"): str})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            return _tool_result(
                _manager(hass).get_evaluation(str(tool_input.tool_args["profile_id"]))
            )

    class ConfirmEvaluationTool(BaseTool):
        name = "energyaccountant__confirm_evaluation"
        title = "Confirm a guided evaluation step"
        description = "Confirm the current guided evaluation step after doing it by hand."
        parameters = vol.Schema({vol.Required("profile_id"): str})

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            try:
                session = manager.confirm_evaluation(str(tool_input.tool_args["profile_id"]))
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result({"session": session})

    class ApplyEvaluationTool(BaseTool):
        name = "energyaccountant__apply_evaluation"
        title = "Apply evaluation results"
        description = (
            "Save measured readings and optionally observed rating limits from an "
            "evaluation report to the device profile."
        )
        parameters = vol.Schema(
            {
                vol.Required("profile_id"): str,
                vol.Optional("apply_cells", default=True): bool,
                vol.Optional("apply_rating", default=False): bool,
                vol.Optional("replace_cells", default=False): bool,
            }
        )

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            args = tool_input.tool_args
            try:
                updated = await manager.async_apply_evaluation(
                    str(args["profile_id"]),
                    apply_cells=bool(args.get("apply_cells", True)),
                    apply_rating=bool(args.get("apply_rating", False)),
                    replace_cells=bool(args.get("replace_cells", False)),
                )
            except KeyError as exc:
                raise HomeAssistantError("Device profile not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result({"profile": _profile_payload(manager, updated["id"])})

    class ListLearningTool(BaseTool):
        name = "energyaccountant__list_learning"
        title = "List learned readings"
        description = (
            "Return learned readings from state changes and latest evaluation reports, "
            "optionally for one device profile."
        )
        parameters = vol.Schema({vol.Optional("profile_id"): vol.Any(None, str)})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            snapshot = _manager(hass).learning_snapshot()
            profile_id = tool_input.tool_args.get("profile_id")
            if profile_id:
                transitions = snapshot.get("transitions", {})
                evaluations = snapshot.get("evaluations", {})
                snapshot = {
                    "transitions": {profile_id: transitions.get(profile_id)}
                    if profile_id in transitions
                    else {},
                    "evaluations": {profile_id: evaluations.get(profile_id)}
                    if profile_id in evaluations
                    else {},
                }
            return _tool_result(snapshot)

    class ApplyLearningTool(BaseTool):
        name = "energyaccountant__apply_learning"
        title = "Save learned readings"
        description = (
            "Save learned readings from state changes to a measured device profile. "
            "Optionally choose which state IDs to apply."
        )
        parameters = vol.Schema(
            {
                vol.Required("profile_id"): str,
                vol.Optional("state_ids"): vol.Any(None, [str]),
            }
        )

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            args = tool_input.tool_args
            try:
                updated = await manager.async_apply_learning(
                    str(args["profile_id"]), args.get("state_ids")
                )
            except KeyError as exc:
                raise HomeAssistantError("Device profile not found") from exc
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return _tool_result({"profile": _profile_payload(manager, updated["id"])})

    class GetDetectedActivityTool(BaseTool):
        name = "energyaccountant__get_detected_activity"
        title = "Get detected activity"
        description = (
            "Match recent whole-home power steps and cycles to device behavior. "
            "Detected activity is display only and never adds energy."
        )
        parameters = vol.Schema({vol.Optional("profile_id"): vol.Any(None, str)})
        read_only = True
        idempotent = True

        async def async_call(self, hass: HomeAssistant, tool_input: Any, llm_context: Any) -> Any:
            manager = _manager(hass)
            return _tool_result(
                manager.list_detected_activity(tool_input.tool_args.get("profile_id"))
            )

    return [
        GetOverviewTool(),
        ListProfilesTool(),
        GetProfileTool(),
        ListDeviceTypesTool(),
        GetSettingsTool(),
        SaveSettingsTool(),
        ValidateProfileTool(),
        PreviewProfileTool(),
        SaveProfileTool(),
        DeleteProfileTool(),
        ResetEnergyTool(),
        ListEnergyResetsTool(),
        ReconcilePeriodTool(),
        ListAutomationsTool(),
        ListAutomationCatalogTool(),
        GetAutomationMappingGuidanceTool(),
        PreviewAutomationConfigTool(),
        ScanAutomationsTool(),
        DismissAutomationTool(),
        SetAutomationEnabledTool(),
        DeleteAutomationTool(),
        ListHistorySuggestionsTool(),
        GetHistorySuggestionTool(),
        TrainProfileTool(),
        ApproveHistorySuggestionTool(),
        RejectHistorySuggestionTool(),
        ListSettingSuggestionsTool(),
        GetSettingSuggestionTool(),
        ProposeSettingChangesTool(),
        ApproveSettingSuggestionTool(),
        RejectSettingSuggestionTool(),
        StopEvaluationTool(),
        GetEvaluationTool(),
        ConfirmEvaluationTool(),
        ApplyEvaluationTool(),
        ListLearningTool(),
        ApplyLearningTool(),
        GetDetectedActivityTool(),
        StartEvaluationTool(),
    ]


@callback
def async_register_assistant(hass: HomeAssistant) -> Any:
    """Register the EnergyAccountant LLM API used by the MCP server."""
    if any(api.id == ASSISTANT_API_ID for api in llm.async_get_apis(hass)):
        return None

    class EnergyAccountantAPI(llm.API):
        async def async_get_api_instance(self, llm_context: Any) -> Any:
            return llm.APIInstance(
                api=self,
                api_prompt=API_PROMPT,
                llm_context=llm_context,
                tools=_register_tools(hass),
            )

    api = EnergyAccountantAPI(
        hass=hass,
        id=ASSISTANT_API_ID,
        name=ASSISTANT_API_NAME,
    )
    unsub = llm.async_register_api(hass, api)
    _LOGGER.debug("Registered EnergyAccountant LLM API for MCP access")
    return unsub
