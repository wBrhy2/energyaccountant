"""Runtime management for EnergyAccountant profiles and accounting."""

from __future__ import annotations

import copy
import logging
import math
import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import partial
from typing import Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.util import dt as dt_util

from . import history_loader, recorder_query
from .automation_inventory import async_build_inventory
from .const import (
    CALIBRATION_EVIDENCE_INTERVAL_SECONDS,
    CALIBRATION_EVIDENCE_MAX_SAMPLES,
    CURRENT_SCHEMA_VERSION,
    PROFILE_TYPE_ESTIMATOR,
    PROFILE_TYPE_EXTERNAL_ENERGY,
    PROFILE_TYPE_TABLE,
    PROVIDER_POLL_INTERVAL_SECONDS,
    SAVE_DELAY_SECONDS,
    TICK_INTERVAL_SECONDS,
)
from .core.accounting import ProfileAccounter
from .core.automation_catalog import catalog_payload
from .core.automation_discovery import (
    apply_proposal_selection,
    detect_catalog_proposals,
    mapping_guidance_payload,
)
from .core.automations import (
    AUTOMATION_ACTIVE,
    AUTOMATION_PAUSED,
    AUTOMATION_PENDING,
    PROPOSAL_APPROVED,
    PROPOSAL_DISMISSED,
    accrue_savings,
    automation_condition_active,
    automation_public,
    detect_suggestions,
    merge_proposals,
    new_automation_record,
    savings_summary,
)
from .core.calibration import (
    EvidenceSample,
    parse_parameters_schema,
    propose_calibration,
    validate_parameters,
)
from .core.categories import category_public
from .core.electrical import available_voltages, electrical_settings_public, normalize_electrical_settings
from .core.evaluator import EvaluationResult, breakdown_level_from_result, evaluate
from .core.history import EnergySample, PowerSample, StateSample, build_training_windows
from .core.profile import (
    new_profile,
    normalize_profile_config,
    now_iso,
    profile_ownership,
    update_profile,
)
from .core.rating import compare_power_to_rating, normalize_rating, rating_public
from .core.reconciliation import SeriesInput, buckets_from_statistics_rows, reconcile_period
from .core.residual import LoadPower, ResidualResult, compute_residual
from .core.schema import (
    ACCOUNTING_MODE_OWN_ENERGY,
    ACCOUNTING_MODE_READ_ONLY,
    SEVERITY_ERROR,
    SEVERITY_WARNING,
    ValidationIssue,
    analyze_typed_config,
    config_to_public,
    grid_size,
    measurement_plan,
    missing_corners,
)
from .core.tariff import (
    TARIFF_FIELDS,
    effective_tariff_settings,
    normalize_tariff_settings,
    resolve_tariff,
)
from .core.trainer import train_table_profile
from .core.units import ENERGY_TO_WH, energy_to_wh, power_to_watts, to_float
from .heat_source_provider import build_heat_source_description
from .learning import LearningManager
from .managers.config_sync import ConfigSyncManager
from .providers import ProviderRegistry, ProviderSnapshot
from .tariff_link import read_tariff_provider, state_getter

_LOGGER = logging.getLogger(__name__)

REASON_DISABLED = "disabled"
REASON_INVALID_CONFIG = "invalid_config"
REASON_NO_POWER_ENTITY = "no_power_entity"
REASON_NO_ENERGY_ENTITY = "no_energy_entity"
REASON_MISSING_INPUT = "missing_input"
REASON_INVALID_INPUT = "invalid_input"
REASON_UNSUPPORTED_UNIT = "unsupported_unit"
REASON_SOURCE_MISSING = "source_missing"
REASON_PROVIDER_UNKNOWN = "provider_unknown"

_UNSET = object()
_MISSING_STATES = ("unknown", "unavailable")


@dataclass
class ProfileStatus:
    """Live evaluation status for one profile."""

    power_w: float | None = None
    available: bool = False
    reason: str | None = None
    unavailable_axes: list[dict[str, Any]] = field(default_factory=list)
    missing_corners: list[dict[str, Any]] = field(default_factory=list)
    resolved: dict[str, Any] = field(default_factory=dict)
    breakdown_level: str | None = None
    last_updated: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "power_w": self.power_w,
            "available": self.available,
            "reason": self.reason,
            "unavailable_axes": list(self.unavailable_axes),
            "missing_corners": list(self.missing_corners),
            "resolved": dict(self.resolved),
            "breakdown_level": self.breakdown_level,
            "last_updated": self.last_updated,
            "details": dict(self.details),
        }


def _breakdown_levels(config: dict[str, Any]) -> list[str]:
    axis_id = config.get("breakdown_axis_id")
    if not axis_id:
        return []
    for axis in config.get("axes") or []:
        if axis.get("id") == axis_id:
            return [str(level) for level in axis.get("levels") or []]
    return []


def _needs_accounter(profile: Mapping[str, Any]) -> bool:
    profile_type = profile.get("type") or PROFILE_TYPE_TABLE
    if profile_type in (PROFILE_TYPE_TABLE, PROFILE_TYPE_ESTIMATOR):
        return True
    if profile_type == PROFILE_TYPE_EXTERNAL_ENERGY:
        config = profile.get("config") or {}
        return config.get("accounting_mode") == ACCOUNTING_MODE_OWN_ENERGY
    return False


class EnergyAccountantManager:
    """Owns profiles, accounters, provider snapshots and persistence."""

    def __init__(
        self,
        hass: HomeAssistant,
        store: Any,
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.hass = hass
        self._store = store
        self.clock: Callable[[], float] = clock or time.monotonic
        self._profiles: dict[str, dict[str, Any]] = {}
        self._accounters: dict[str, ProfileAccounter] = {}
        self._status: dict[str, ProfileStatus] = {}
        self._subscriptions: dict[str, Callable[[], None]] = {}
        self._reference_unsubs: list[Callable[[], None]] = []
        self._global_listeners: set[Callable[[str, str], None]] = set()
        self._profile_listeners: dict[str, set[Callable[[], None]]] = {}
        self._residual_listeners: set[Callable[[], None]] = set()
        self._settings: dict[str, Any] = {}
        self._calibration: dict[str, Any] = {}
        self._generation_history: list[dict[str, Any]] = []
        self._proposals: list[dict[str, Any]] = []
        self._calibration_proposals: list[dict[str, Any]] = []
        self._calibration_evidence: dict[str, dict[str, list[dict[str, Any]]]] = {}
        self._calibration_evidence_last_ts: dict[tuple[str, str], float] = {}
        self._calibration_applied_reload: dict[str, int] = {}
        self._last_estimator_powers: dict[tuple[str, str], float | None] = {}
        self._automation_proposals: list[dict[str, Any]] = []
        self._automations: dict[str, dict[str, Any]] = {}
        self._tariff_sync: dict[str, Any] = {}
        self._savings_last_mono: dict[str, float] = {}
        self._automation_running_cache: dict[str, bool] = {}
        self._providers = ProviderRegistry(hass)
        self._provider_snapshots: dict[str, ProviderSnapshot] = {}
        self._config_sync = ConfigSyncManager(self)
        self._config_sync_dirty = False
        self._learning_data: dict[str, Any] = {"evaluations": {}, "transitions": {}}
        self._learning = LearningManager(self)
        self._tick_unsub: Callable[[], None] | None = None
        self._provider_tick_unsub: Callable[[], None] | None = None
        self._shutting_down = False

    # ------------------------------------------------------------------
    # Loading and shutdown
    # ------------------------------------------------------------------

    async def async_load(self) -> None:
        document = await self._store.async_load()
        self._settings = copy.deepcopy(document.get("settings") or {})
        self._calibration = copy.deepcopy(document.get("calibration") or {})
        self._generation_history = copy.deepcopy(document.get("generation_history") or [])
        self._proposals = copy.deepcopy(document.get("proposals") or [])
        self._calibration_proposals = copy.deepcopy(document.get("calibration_proposals") or [])
        self._automation_proposals = copy.deepcopy(document.get("automation_proposals") or [])
        self._automations = copy.deepcopy(document.get("automations") or {})
        self._tariff_sync = copy.deepcopy(document.get("tariff_sync") or {})
        stored_learning = document.get("learning") or {}
        self._learning_data = copy.deepcopy(stored_learning) if isinstance(stored_learning, dict) else {}
        self._learning_data.setdefault("evaluations", {})
        self._learning_data.setdefault("transitions", {})
        self._savings_last_mono = {}
        self._automation_running_cache = {}
        stored_evidence = document.get("calibration_evidence") or {}
        self._calibration_evidence = copy.deepcopy(stored_evidence) if isinstance(stored_evidence, dict) else {}
        stored_profiles = document.get("profiles") or {}
        stored_accounting = document.get("accounting") or {}
        self._profiles = copy.deepcopy(stored_profiles)
        for profile_id, profile in self._profiles.items():
            config = profile.get("config") or {}
            if _needs_accounter(profile):
                accounter = ProfileAccounter.from_accounting(config, stored_accounting.get(profile_id))
                if accounter.generation_started_at is None:
                    accounter.generation_started_at = profile.get("created_at") or now_iso()
                self._accounters[profile_id] = accounter
            self._status[profile_id] = ProfileStatus()
        self._refresh_heat_source_devices(persist=False)
        self._config_sync.load(self._settings)
        self._refresh_and_reapply()
        self._subscribe_reference()
        for profile_id in list(self._profiles):
            self._start_profile(profile_id)
        self._learning.start()
        self._tick_unsub = async_track_time_interval(
            self.hass,
            self._async_tick,
            timedelta(seconds=TICK_INTERVAL_SECONDS),
        )
        self._provider_tick_unsub = async_track_time_interval(
            self.hass,
            self._async_provider_tick,
            timedelta(seconds=PROVIDER_POLL_INTERVAL_SECONDS),
        )

    async def async_shutdown(self) -> None:
        """Accrue to the current instant, unsubscribe and persist."""
        if self._shutting_down:
            return
        self._shutting_down = True
        if self._tick_unsub is not None:
            self._tick_unsub()
            self._tick_unsub = None
        if self._provider_tick_unsub is not None:
            self._provider_tick_unsub()
            self._provider_tick_unsub = None
        await self._learning.async_stop()
        now = self.clock()
        for profile_id, accounter in self._accounters.items():
            profile = self._profiles.get(profile_id)
            if profile is None or not profile.get("enabled", True):
                continue
            accounter.mark_unavailable(now)
        for profile_id in list(self._subscriptions):
            self._unsubscribe_profile(profile_id)
        self._unsubscribe_reference()
        await self._config_sync.async_flush()
        await self._store.async_save(self.export_document())
        self._global_listeners.clear()
        self._profile_listeners.clear()
        self._residual_listeners.clear()

    def export_document(self) -> dict[str, Any]:
        return {
            "schema_version": CURRENT_SCHEMA_VERSION,
            "profiles": copy.deepcopy(self._profiles),
            "settings": copy.deepcopy(self._settings),
            "accounting": {
                profile_id: accounter.to_accounting_dict()
                for profile_id, accounter in self._accounters.items()
                if profile_id in self._profiles
            },
            "calibration": copy.deepcopy(self._calibration),
            "generation_history": copy.deepcopy(self._generation_history),
            "proposals": copy.deepcopy(self._proposals),
            "calibration_proposals": copy.deepcopy(self._calibration_proposals),
            "calibration_evidence": copy.deepcopy(self._calibration_evidence),
            "automation_proposals": copy.deepcopy(self._automation_proposals),
            "automations": copy.deepcopy(self._automations),
            "tariff_sync": copy.deepcopy(self._tariff_sync),
            "learning": copy.deepcopy(self._learning_data),
        }

    def _schedule_save(self) -> None:
        if self._shutting_down:
            return
        # Snapshot in the event loop; Store may call the data function from a worker.
        document = self.export_document()
        self._store.async_delay_save(lambda: document, SAVE_DELAY_SECONDS)

    # ------------------------------------------------------------------
    # Listeners
    # ------------------------------------------------------------------

    def add_global_listener(self, callback_fn: Callable[[str, str], None]) -> Callable[[], None]:
        self._global_listeners.add(callback_fn)

        def _remove() -> None:
            self._global_listeners.discard(callback_fn)

        return _remove

    def add_profile_listener(self, profile_id: str, callback_fn: Callable[[], None]) -> Callable[[], None]:
        listeners = self._profile_listeners.setdefault(profile_id, set())
        listeners.add(callback_fn)

        def _remove() -> None:
            current = self._profile_listeners.get(profile_id)
            if current is not None:
                current.discard(callback_fn)

        return _remove

    def add_residual_listener(self, callback_fn: Callable[[], None]) -> Callable[[], None]:
        self._residual_listeners.add(callback_fn)

        def _remove() -> None:
            self._residual_listeners.discard(callback_fn)

        return _remove

    def _emit_global(self, kind: str, profile_id: str) -> None:
        for callback_fn in list(self._global_listeners):
            try:
                callback_fn(kind, profile_id)
            except Exception:  # pragma: no cover - defensive listener isolation
                _LOGGER.exception("EnergyAccountant global listener failed")
        self._notify_residual()

    def _notify_profile(self, profile_id: str) -> None:
        for callback_fn in list(self._profile_listeners.get(profile_id, set())):
            try:
                callback_fn()
            except Exception:  # pragma: no cover - defensive listener isolation
                _LOGGER.exception("EnergyAccountant profile listener failed")
        self._notify_residual()

    def _notify_residual(self) -> None:
        for callback_fn in list(self._residual_listeners):
            try:
                callback_fn()
            except Exception:  # pragma: no cover - defensive listener isolation
                _LOGGER.exception("EnergyAccountant residual listener failed")

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------

    @property
    def profile_ids(self) -> list[str]:
        return list(self._profiles)

    def get_profile(self, profile_id: str) -> dict[str, Any] | None:
        return self._profiles.get(profile_id)

    def get_accounter(self, profile_id: str) -> ProfileAccounter | None:
        return self._accounters.get(profile_id)

    def get_status(self, profile_id: str) -> ProfileStatus:
        return self._status.get(profile_id) or ProfileStatus(reason=REASON_DISABLED)

    @property
    def generation_history(self) -> list[dict[str, Any]]:
        return self._generation_history

    @property
    def settings(self) -> dict[str, Any]:
        return self._settings

    def get_settings(self) -> dict[str, Any]:
        """Return a deep copy of global settings for the sync accessor."""
        return copy.deepcopy(self._settings)

    async def async_save_settings(self, changes: Mapping[str, Any]) -> dict[str, Any]:
        """Merge setting changes and persist. Used by config sync and internal tools."""
        changed = False
        tariff_changed = False
        for key, value in changes.items():
            if key in TARIFF_FIELDS:
                normalized = normalize_tariff_settings({key: value}, include_reuse=False)
                new_value: Any = normalized.get(key)
                tariff_changed = True
            elif key in ("gas_sources", "heat_source_devices"):
                new_value = (
                    [copy.deepcopy(item) for item in value if isinstance(item, Mapping)]
                    if isinstance(value, (list, tuple))
                    else []
                )
            elif key in ("electrical_system", "custom_voltages"):
                continue
            else:
                new_value = copy.deepcopy(value)
            if self._settings.get(key) != new_value:
                self._settings[key] = new_value
                changed = True
        if "electrical_system" in changes or "custom_voltages" in changes:
            system, custom = normalize_electrical_settings(
                changes.get("electrical_system", self._settings.get("electrical_system")),
                changes.get("custom_voltages", self._settings.get("custom_voltages")),
            )
            if self._settings.get("electrical_system") != system:
                self._settings["electrical_system"] = system
                changed = True
            if self._settings.get("custom_voltages") != custom:
                self._settings["custom_voltages"] = custom
                changed = True
        if changed:
            if tariff_changed and self._settings.get("tariff_reuse_thermalaccountant"):
                self._refresh_tariff_sync()
            self._learning.refresh()
            self._schedule_save()
        return copy.deepcopy(self._settings)

    def _refresh_heat_source_devices(self, *, persist: bool = True) -> bool:
        """Keep the shared heat_source_devices list aligned with EA profiles."""
        owned: dict[str, dict[str, Any]] = {}
        for profile_id, profile in self._profiles.items():
            if not isinstance(profile, Mapping):
                continue
            description = build_heat_source_description(profile)
            if description is None:
                continue
            description["source_id"] = str(profile_id)
            owned[str(profile_id)] = description
        existing_raw = self._settings.get("heat_source_devices")
        existing = existing_raw if isinstance(existing_raw, list) else []
        peer_entries = [
            copy.deepcopy(item)
            for item in existing
            if isinstance(item, Mapping)
            and str(item.get("source_id") or item.get("id") or "") not in self._profiles
        ]
        merged = [owned[key] for key in sorted(owned)] + peer_entries
        if self._settings.get("heat_source_devices") == merged:
            return False
        self._settings["heat_source_devices"] = merged
        if persist:
            self._schedule_save()
        return True

    async def _async_config_sync_cycle(self) -> None:
        if not self._config_sync.enabled:
            return
        settings = self.get_settings()
        self._config_sync.sync_local_changes(settings)
        await self._config_sync.async_exchange()
        await self._config_sync.async_apply_remote_to_settings()
        await self._config_sync.async_flush()

    @property
    def calibration(self) -> dict[str, Any]:
        return self._calibration

    @property
    def calibration_evidence(self) -> dict[str, dict[str, list[dict[str, Any]]]]:
        return self._calibration_evidence

    def profile_energy_kwh(self, profile_id: str) -> float | None:
        accounter = self._accounters.get(profile_id)
        if accounter is not None:
            return round(accounter.kwh, 4)
        profile = self._profiles.get(profile_id)
        if profile is None or profile.get("type") != PROFILE_TYPE_EXTERNAL_ENERGY:
            return None
        energy_wh, _reason, _details = self._external_energy_reading(profile.get("config") or {})
        if energy_wh is None:
            return None
        return round(energy_wh / 1000.0, 4)

    # ------------------------------------------------------------------
    # Subscriptions and evaluation
    # ------------------------------------------------------------------

    def _unsubscribe_profile(self, profile_id: str) -> None:
        unsub = self._subscriptions.pop(profile_id, None)
        if unsub is not None:
            unsub()

    def _profile_entities(self, profile: Mapping[str, Any]) -> list[str]:
        profile_type = profile.get("type") or PROFILE_TYPE_TABLE
        config = profile.get("config") or {}
        if profile_type == PROFILE_TYPE_TABLE:
            return sorted(
                {axis["source_entity"] for axis in config.get("axes") or [] if axis.get("source_entity")}
            )
        if profile_type == PROFILE_TYPE_EXTERNAL_ENERGY:
            entities = []
            for key in ("power_entity", "energy_entity"):
                value = config.get(key)
                if isinstance(value, str) and value:
                    entities.append(value)
            return sorted(set(entities))
        return []

    def _subscribe_profile(self, profile_id: str) -> None:
        self._unsubscribe_profile(profile_id)
        profile = self._profiles.get(profile_id)
        if profile is None or not profile.get("enabled", True):
            return
        entity_ids = self._profile_entities(profile)
        if not entity_ids:
            return

        @callback
        def _on_state_change(event: Event) -> None:
            self._evaluate_profile(profile_id)

        self._subscriptions[profile_id] = async_track_state_change_event(
            self.hass, entity_ids, _on_state_change
        )

    def _unsubscribe_reference(self) -> None:
        for unsub in self._reference_unsubs:
            unsub()
        self._reference_unsubs = []

    def _subscribe_reference(self) -> None:
        self._unsubscribe_reference()
        entity_ids = sorted(
            {
                str(self._settings.get(key))
                for key in ("reference_power_entity", "reference_energy_entity")
                if isinstance(self._settings.get(key), str) and self._settings.get(key)
            }
        )
        if not entity_ids:
            return

        @callback
        def _on_reference_change(event: Event) -> None:
            self._notify_residual()

        self._reference_unsubs.append(
            async_track_state_change_event(self.hass, entity_ids, _on_reference_change)
        )

    def _read_axis_value(self, axis: dict[str, Any]) -> Any:
        state = self.hass.states.get(axis["source_entity"])
        if state is None:
            return None
        attribute = axis.get("attribute")
        if attribute:
            return state.attributes.get(attribute)
        return state.state

    def _values_for_config(self, config: dict[str, Any]) -> dict[str, Any]:
        return {axis["id"]: self._read_axis_value(axis) for axis in config.get("axes") or []}

    def _log_transition(self, profile_id: str, old: ProfileStatus | None, new: ProfileStatus) -> None:
        profile = self._profiles.get(profile_id) or {}
        name = profile.get("name") or profile_id
        if new.reason is not None and (old is None or old.reason != new.reason):
            _LOGGER.debug(
                "EnergyAccountant profile %s (%s) power unavailable: %s (axes=%s, missing corners=%s)",
                name,
                profile_id,
                new.reason,
                [item.get("axis_id") for item in new.unavailable_axes],
                len(new.missing_corners),
            )
        elif new.available and old is not None and old.reason is not None:
            _LOGGER.debug("EnergyAccountant profile %s (%s) power available again", name, profile_id)

    def _start_profile(self, profile_id: str) -> None:
        profile = self._profiles[profile_id]
        if not profile.get("enabled", True):
            self._unsubscribe_profile(profile_id)
            self._status[profile_id] = ProfileStatus(reason=REASON_DISABLED, last_updated=now_iso())
            self._notify_profile(profile_id)
            return
        self._subscribe_profile(profile_id)
        self._evaluate_profile(profile_id)

    def _evaluate_profile(self, profile_id: str) -> float:
        profile = self._profiles.get(profile_id)
        if profile is None or not profile.get("enabled", True):
            return 0.0
        profile_type = profile.get("type") or PROFILE_TYPE_TABLE
        if profile_type == PROFILE_TYPE_TABLE:
            return self._evaluate_table_profile(profile_id, profile)
        if profile_type == PROFILE_TYPE_EXTERNAL_ENERGY:
            return self._evaluate_external_profile(profile_id, profile)
        if profile_type == PROFILE_TYPE_ESTIMATOR:
            return self._evaluate_estimator_profile(profile_id, profile)
        return 0.0

    def _automation_entity_status(self, automation_id: str) -> dict[str, Any]:
        """Find the Home Assistant automation entity for an EA-owned config id."""
        states = getattr(self.hass, "states", None)
        if states is None:
            return {"found": False, "entity_id": None, "state": None}
        for state in states.async_all("automation"):
            attributes = getattr(state, "attributes", {}) or {}
            if str(attributes.get("id") or "") == str(automation_id):
                return {
                    "found": True,
                    "entity_id": state.entity_id,
                    "state": state.state,
                }
        return {"found": False, "entity_id": None, "state": None}

    def _automation_running(self, record: Mapping[str, Any]) -> bool:
        status = self._automation_entity_status(str(record.get("automation_id") or record.get("id") or ""))
        return bool(status["found"] and status["state"] == "on")

    def _automation_cutting_profile(self, profile_id: str) -> dict[str, Any] | None:
        """Return an active switch-off automation overriding this profile, if any."""
        getter = state_getter(self.hass)
        for record in self._automations.values():
            if not isinstance(record, Mapping):
                continue
            if record.get("status") != AUTOMATION_ACTIVE:
                continue
            if str(record.get("profile_id")) != str(profile_id):
                continue
            if not self._automation_running(record):
                continue
            if automation_condition_active(record, self._profiles, getter):
                return dict(record)
        return None

    def _evaluate_table_profile(self, profile_id: str, profile: dict[str, Any]) -> float:
        accounter = self._accounters.get(profile_id)
        if accounter is None:
            return 0.0
        config = profile["config"]
        now = self.clock()
        values = self._values_for_config(config)
        result = evaluate(
            config["axes"],
            config["cells"],
            config.get("breakdown_axis_id"),
            values,
        )
        level = breakdown_level_from_result(result, config.get("breakdown_axis_id"))
        power_w = result.power_w
        details: dict[str, Any] = {}
        cut = self._automation_cutting_profile(profile_id)
        if cut is not None and result.available and result.power_w is not None:
            power_w = 0.0
            details = {
                "automation_id": cut.get("id"),
                "automation_baseline_w": result.power_w,
            }
        delta_wh = accounter.feed(power_w, now, level)
        new_status = ProfileStatus(
            power_w=power_w,
            available=result.available,
            reason=result.reason,
            unavailable_axes=list(result.unavailable_axes),
            missing_corners=list(result.missing_corners),
            resolved=dict(result.resolved),
            breakdown_level=level,
            last_updated=now_iso(),
            details=details,
        )
        self._log_transition(profile_id, self._status.get(profile_id), new_status)
        self._status[profile_id] = new_status
        if delta_wh > 0:
            self._schedule_save()
        self._notify_profile(profile_id)
        return delta_wh

    def _external_power_reading(self, config: Mapping[str, Any]) -> tuple[float | None, str | None, dict[str, Any]]:
        entity_id = config.get("power_entity")
        if not entity_id:
            return None, REASON_NO_POWER_ENTITY, {}
        details: dict[str, Any] = {"entity_id": entity_id}
        state = self.hass.states.get(str(entity_id))
        if state is None or state.state.strip().lower() in _MISSING_STATES:
            return None, REASON_MISSING_INPUT, details
        number = to_float(state.state)
        if number is None:
            details["raw"] = state.state
            return None, REASON_INVALID_INPUT, details
        unit = config.get("power_unit") or state.attributes.get("unit_of_measurement")
        if not isinstance(unit, str):
            unit = None
        details["unit"] = unit
        try:
            watts = power_to_watts(number, unit)
        except ValueError:
            return None, REASON_UNSUPPORTED_UNIT, details
        if watts < 0:
            return None, REASON_INVALID_INPUT, details
        return watts, None, details

    def _external_energy_reading(self, config: Mapping[str, Any]) -> tuple[float | None, str | None, dict[str, Any]]:
        entity_id = config.get("energy_entity")
        if not entity_id:
            return None, REASON_NO_ENERGY_ENTITY, {}
        details: dict[str, Any] = {"entity_id": entity_id}
        state = self.hass.states.get(str(entity_id))
        if state is None or state.state.strip().lower() in _MISSING_STATES:
            return None, REASON_MISSING_INPUT, details
        number = to_float(state.state)
        if number is None:
            details["raw"] = state.state
            return None, REASON_INVALID_INPUT, details
        unit = config.get("energy_unit") or state.attributes.get("unit_of_measurement")
        if not isinstance(unit, str):
            unit = None
        details["unit"] = unit
        try:
            energy_wh = energy_to_wh(number, unit)
        except ValueError:
            return None, REASON_UNSUPPORTED_UNIT, details
        if energy_wh < 0:
            return None, REASON_INVALID_INPUT, details
        return energy_wh, None, details

    def _evaluate_external_profile(self, profile_id: str, profile: dict[str, Any]) -> float:
        config = profile["config"]
        mode = config.get("accounting_mode")
        now = self.clock()
        power_w, reason, power_details = self._external_power_reading(config)
        energy_wh, energy_reason, energy_details = self._external_energy_reading(config)
        delta_wh = 0.0
        if mode == ACCOUNTING_MODE_OWN_ENERGY:
            accounter = self._accounters.get(profile_id)
            if accounter is not None:
                delta_wh = accounter.feed(power_w, now)
            details = {
                "accounting_mode": mode,
                "ownership": profile_ownership(profile),
                "power": power_details,
            }
        else:
            details = {
                "accounting_mode": mode,
                "ownership": profile_ownership(profile),
                "power": power_details,
                "energy": energy_details,
                "energy_wh": energy_wh,
                "energy_reason": energy_reason,
            }
        new_status = ProfileStatus(
            power_w=power_w,
            available=power_w is not None and reason is None,
            reason=reason,
            last_updated=now_iso(),
            details=details,
        )
        self._log_transition(profile_id, self._status.get(profile_id), new_status)
        self._status[profile_id] = new_status
        if delta_wh > 0:
            self._schedule_save()
        self._notify_profile(profile_id)
        return delta_wh

    def _calibration_generation(self, provider: str, source_id: str) -> int:
        provider_calibration = self._calibration.get(provider)
        if not isinstance(provider_calibration, Mapping):
            return 1
        sources = provider_calibration.get("sources")
        if not isinstance(sources, Mapping):
            return 1
        entry = sources.get(source_id)
        if isinstance(entry, Mapping):
            generation = entry.get("generation")
            if isinstance(generation, int) and not isinstance(generation, bool) and generation >= 1:
                return generation
        return 1

    def _refresh_provider_snapshots(self) -> dict[str, ProviderSnapshot]:
        snapshots = self._providers.refresh_all()
        self._provider_snapshots = snapshots
        # A new provider object means the old estimate stopped being valid at
        # an unknown instant. Close affected intervals without accruing them.
        reloaded_domains = {domain for domain, snapshot in snapshots.items() if snapshot.reloaded}
        if reloaded_domains:
            for profile_id, profile in list(self._profiles.items()):
                if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_ESTIMATOR:
                    continue
                if not profile.get("enabled", True):
                    continue
                if (profile.get("config") or {}).get("provider") not in reloaded_domains:
                    continue
                accounter = self._accounters.get(profile_id)
                if accounter is not None:
                    accounter.abandon_interval()
        return self._provider_snapshots

    def _reapply_calibration(self, domain: str) -> bool:
        """Resend persisted accepted calibration after provider load or reload."""
        snapshot = self._provider_snapshots.get(domain)
        adapter = self._providers.get(domain)
        if snapshot is None or not snapshot.available or adapter is None:
            return False
        provider_calibration = self._calibration.get(domain)
        if not isinstance(provider_calibration, Mapping):
            return False
        sources = provider_calibration.get("sources")
        if not isinstance(sources, Mapping):
            return False
        applied = False
        for source_id, entry in sources.items():
            if not isinstance(entry, Mapping):
                continue
            parameters = entry.get("parameters")
            if not isinstance(parameters, Mapping):
                continue
            if (
                entry.get("model_version") != snapshot.model_version
                or entry.get("contract_version") != snapshot.contract_version
            ):
                _LOGGER.debug(
                    "Skipping stored calibration for %s/%s: model or contract version changed",
                    domain,
                    source_id,
                )
                continue
            try:
                adapter.apply_calibration(str(source_id), parameters)
            except Exception:
                _LOGGER.debug(
                    "Could not resend calibration for %s/%s", domain, source_id, exc_info=True
                )
                continue
            applied = True
        return applied

    def _refresh_and_reapply(self) -> dict[str, ProviderSnapshot]:
        snapshots = self._refresh_provider_snapshots()
        reapplied = False
        for domain, snapshot in snapshots.items():
            if not snapshot.available:
                continue
            if self._calibration_applied_reload.get(domain) == snapshot.reload_count:
                continue
            if self._reapply_calibration(domain):
                reapplied = True
            self._calibration_applied_reload[domain] = snapshot.reload_count
        if reapplied:
            snapshots = self._refresh_provider_snapshots()
        return snapshots

    def _evaluate_estimator_profile(
        self,
        profile_id: str,
        profile: dict[str, Any],
        now: float | None = None,
    ) -> float:
        accounter = self._accounters.get(profile_id)
        if accounter is None or not profile.get("enabled", True):
            return 0.0
        config = profile["config"]
        domain = config.get("provider")
        source_id = config.get("source_id")
        moment = self.clock() if now is None else now
        snapshot = self._provider_snapshots.get(str(domain))
        base_details: dict[str, Any] = {
            "provider": domain,
            "source_id": source_id,
            "ownership": profile_ownership(profile),
        }
        if snapshot is None:
            accounter.abandon_interval()
            new_status = ProfileStatus(
                available=False,
                reason=REASON_PROVIDER_UNKNOWN,
                last_updated=now_iso(),
                details=base_details,
            )
            self._log_transition(profile_id, self._status.get(profile_id), new_status)
            self._status[profile_id] = new_status
            self._notify_profile(profile_id)
            return 0.0
        base_details.update(
            {
                "contract_version": snapshot.contract_version,
                "model_version": snapshot.model_version,
            }
        )
        if not snapshot.available:
            accounter.abandon_interval()
            new_status = ProfileStatus(
                available=False,
                reason=snapshot.reason or "provider_unavailable",
                last_updated=now_iso(),
                details={**base_details, "error": snapshot.error},
            )
            self._log_transition(profile_id, self._status.get(profile_id), new_status)
            self._status[profile_id] = new_status
            self._notify_profile(profile_id)
            return 0.0
        source = snapshot.source_map().get(str(source_id))
        if source is None:
            accounter.abandon_interval()
            new_status = ProfileStatus(
                available=False,
                reason=REASON_SOURCE_MISSING,
                last_updated=now_iso(),
                details=base_details,
            )
            self._log_transition(profile_id, self._status.get(profile_id), new_status)
            self._status[profile_id] = new_status
            self._notify_profile(profile_id)
            return 0.0
        details = {
            **base_details,
            "model_version": source.model_version or snapshot.model_version,
            "contract_version": source.contract_version or snapshot.contract_version,
            "mode": source.mode,
            "confidence": source.confidence,
            "missing_inputs": list(source.missing_inputs),
            "delivered_w": source.delivered_w,
            "context": dict(source.context),
        }
        if not source.available or source.power_w is None:
            accounter.abandon_interval()
            new_status = ProfileStatus(
                available=False,
                reason=source.reason or REASON_MISSING_INPUT,
                last_updated=now_iso(),
                details=details,
            )
            self._log_transition(profile_id, self._status.get(profile_id), new_status)
            self._status[profile_id] = new_status
            self._notify_profile(profile_id)
            return 0.0

        calibration_generation = self._calibration_generation(str(domain), source.source_id)
        accounter.set_provider_meta(
            provider=str(domain),
            source_id=source.source_id,
            model_version=source.model_version or snapshot.model_version,
            contract_version=source.contract_version or snapshot.contract_version,
            calibration_generation=calibration_generation,
        )
        delta_wh = accounter.feed(
            source.power_w,
            moment,
            None,
            meta={"started_at": now_iso()},
        )
        details["calibration_generation"] = calibration_generation
        new_status = ProfileStatus(
            power_w=source.power_w,
            available=True,
            reason=None,
            last_updated=now_iso(),
            details=details,
        )
        self._log_transition(profile_id, self._status.get(profile_id), new_status)
        self._status[profile_id] = new_status
        if delta_wh > 0:
            self._schedule_save()
        self._notify_profile(profile_id)
        return delta_wh

    def _poll_providers(self) -> float:
        self._refresh_and_reapply()
        now = self.clock()
        total_delta = 0.0
        for profile_id, profile in list(self._profiles.items()):
            if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_ESTIMATOR:
                continue
            if not profile.get("enabled", True):
                continue
            total_delta += self._evaluate_estimator_profile(profile_id, profile, now)
        self._record_calibration_observations(now)
        return total_delta

    async def _async_provider_tick(self, now: Any) -> None:
        self._poll_providers()

    async def _async_tick(self, now: Any) -> None:
        self._tick_all()
        await self._async_config_sync_cycle()

    def _tick_all(self) -> float:
        now = self.clock()
        changed = False
        total_delta = 0.0
        if self._settings.get("tariff_reuse_thermalaccountant"):
            self._refresh_tariff_sync()
        for key, record in list(self._automations.items()):
            if not isinstance(record, Mapping) or record.get("status") != AUTOMATION_ACTIVE:
                continue
            running = self._automation_running(record)
            if self._automation_running_cache.get(key) != running:
                self._automation_running_cache[key] = running
                self._re_evaluate_profile_for_automation(record)
        for profile_id, accounter in list(self._accounters.items()):
            profile = self._profiles.get(profile_id)
            if profile is None or not profile.get("enabled", True):
                continue
            # Polled estimator profiles accrue on valid provider polls only.
            if (profile.get("type") or PROFILE_TYPE_TABLE) == PROFILE_TYPE_ESTIMATOR:
                continue
            delta = accounter.tick(now)
            if delta > 0:
                total_delta += delta
                changed = True
                self._notify_profile(profile_id)
        if self._accrue_automation_savings(now):
            changed = True
        if changed:
            self._schedule_save()
        return total_delta

    def _close_interval(self, profile_id: str) -> float:
        accounter = self._accounters.get(profile_id)
        if accounter is None:
            return 0.0
        delta = accounter.mark_unavailable(self.clock())
        if delta > 0:
            self._schedule_save()
        return delta

    # ------------------------------------------------------------------
    # Profile lifecycle
    # ------------------------------------------------------------------

    async def async_create_profile(
        self,
        *,
        name: Any,
        enabled: Any = True,
        organization: Any = None,
        category: Any = None,
        rating: Any = None,
        config: Any,
        profile_type: str = PROFILE_TYPE_TABLE,
    ) -> dict[str, Any]:
        checked_rating = None
        if rating is not None:
            checked_rating = normalize_rating(
                rating,
                available_voltages=available_voltages(self._settings),
            )
        profile = new_profile(
            name=name,
            enabled=enabled,
            organization=organization,
            category=category,
            rating=checked_rating,
            config=config,
            profile_type=profile_type,
        )
        profile_id = profile["id"]
        if _needs_accounter(profile):
            accounter = ProfileAccounter.from_accounting(profile["config"], None)
            accounter.generation_started_at = profile["created_at"]
            self._accounters[profile_id] = accounter
        self._profiles[profile_id] = profile
        self._status[profile_id] = ProfileStatus(reason=REASON_DISABLED, last_updated=now_iso())
        if profile_type == PROFILE_TYPE_ESTIMATOR:
            self._refresh_and_reapply()
        self._start_profile(profile_id)
        self._refresh_heat_source_devices()
        self._learning.refresh()
        self._emit_global("added", profile_id)
        self._schedule_save()
        return profile

    async def async_update_profile(
        self,
        profile_id: str,
        *,
        name: Any = _UNSET,
        enabled: Any = _UNSET,
        organization: Any = _UNSET,
        category: Any = _UNSET,
        rating: Any = _UNSET,
        config: Any = _UNSET,
    ) -> dict[str, Any]:
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise KeyError(profile_id)
        profile_type = profile.get("type") or PROFILE_TYPE_TABLE

        normalized_config: Any = _UNSET
        config_changed = False
        if config is not _UNSET:
            normalized_config = normalize_profile_config(config, profile_type)
            config_changed = normalized_config != profile.get("config")
        enabled_changed = enabled is not _UNSET and bool(enabled) != bool(profile.get("enabled", True))

        if config_changed and profile_type == PROFILE_TYPE_ESTIMATOR:
            old_config = profile.get("config") or {}
            new_config = normalized_config or {}
            if (
                old_config.get("provider") != new_config.get("provider")
                or old_config.get("source_id") != new_config.get("source_id")
            ):
                raise ValueError("The integration and device ID cannot be changed after saving. Create a new device profile instead.")
        if config_changed and profile_type == PROFILE_TYPE_EXTERNAL_ENERGY:
            old_config = profile.get("config") or {}
            new_config = normalized_config or {}
            if old_config.get("accounting_mode") != new_config.get("accounting_mode"):
                raise ValueError("Where the energy total comes from cannot be changed after saving. Create a new device profile instead.")

        if config_changed or enabled_changed:
            self._close_interval(profile_id)
            self._unsubscribe_profile(profile_id)

        kwargs: dict[str, Any] = {}
        if name is not _UNSET:
            kwargs["name"] = name
        if enabled is not _UNSET:
            kwargs["enabled"] = enabled
        if organization is not _UNSET:
            kwargs["organization"] = organization
        if category is not _UNSET:
            kwargs["category"] = category
        if rating is not _UNSET:
            kwargs["rating"] = normalize_rating(
                rating,
                available_voltages=available_voltages(self._settings),
            )
        if normalized_config is not _UNSET:
            kwargs["config"] = normalized_config

        updated, config_changed, metadata_changed = update_profile(profile, **kwargs)
        if not config_changed and not metadata_changed and not enabled_changed:
            return updated

        self._profiles[profile_id] = updated

        if config_changed and profile_type == PROFILE_TYPE_TABLE:
            accounter = self._accounters.get(profile_id)
            if accounter is not None:
                accounter.configure_breakdown(
                    updated["config"].get("breakdown_axis_id"),
                    _breakdown_levels(updated["config"]),
                )

        if config_changed or enabled_changed:
            if updated.get("enabled", True):
                self._start_profile(profile_id)
            else:
                self._status[profile_id] = ProfileStatus(reason=REASON_DISABLED, last_updated=now_iso())
                self._notify_profile(profile_id)
        else:
            self._notify_profile(profile_id)

        self._refresh_heat_source_devices()
        self._learning.refresh()
        self._emit_global("updated", profile_id)
        self._schedule_save()
        return updated

    async def async_set_breakdown(self, profile_id: str, axis_id: str | None) -> dict[str, Any]:
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise KeyError(profile_id)
        if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_TABLE:
            raise ValueError("Splitting energy by state is only available for measured devices.")
        config = copy.deepcopy(profile["config"])
        config["breakdown_axis_id"] = axis_id
        return await self.async_update_profile(profile_id, config=config)

    async def async_delete_profile(self, profile_id: str) -> None:
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise KeyError(profile_id)
        if profile.get("enabled", True):
            self._close_interval(profile_id)
        self._unsubscribe_profile(profile_id)
        await self._learning.async_forget_profile(profile_id)
        self._profiles.pop(profile_id, None)
        self._accounters.pop(profile_id, None)
        self._status.pop(profile_id, None)
        self._profile_listeners.pop(profile_id, None)
        self._refresh_heat_source_devices()
        self._learning.refresh()
        self._emit_global("removed", profile_id)
        self._schedule_save()

    async def async_reset_energy(self, profile_id: str) -> dict[str, Any]:
        profile = self._profiles.get(profile_id)
        accounter = self._accounters.get(profile_id)
        if profile is None:
            raise KeyError(profile_id)
        if accounter is None:
            raise ValueError("This device profile does not have an EnergyAccountant energy sensor to reset.")
        if accounter.interval_open:
            accounter.tick(self.clock())
        old_generation = accounter.generation
        timestamp = now_iso()
        old_total = accounter.reset_generation(timestamp)
        entry = {
            "profile_id": profile_id,
            "generation": old_generation,
            "total_wh": old_total,
            "reset_at": timestamp,
            "new_generation": accounter.generation,
        }
        self._generation_history.append(entry)
        if profile.get("enabled", True):
            self._evaluate_profile(profile_id)
        else:
            self._notify_profile(profile_id)
        self._emit_global("updated", profile_id)
        self._schedule_save()
        return entry

    # ------------------------------------------------------------------
    # Provider overview
    # ------------------------------------------------------------------

    def provider_overview(self, *, refresh: bool = True) -> dict[str, Any]:
        if refresh or not self._provider_snapshots:
            self._poll_providers()
        configured: dict[tuple[str, str], str] = {}
        for profile_id, profile in self._profiles.items():
            if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_ESTIMATOR:
                continue
            config = profile.get("config") or {}
            configured[(str(config.get("provider")), str(config.get("source_id")))] = profile_id
        providers: list[dict[str, Any]] = []
        for domain, snapshot in self._provider_snapshots.items():
            payload = snapshot.as_dict()
            for source in payload.get("sources", []):
                source["configured_profile_id"] = configured.get((domain, source["source_id"]))
            providers.append(payload)
        return {"providers": providers}

    # ------------------------------------------------------------------
    # Settings, reference and live residual
    # ------------------------------------------------------------------

    async def async_update_settings(
        self,
        *,
        reference_power_entity: Any = _UNSET,
        reference_energy_entity: Any = _UNSET,
        electrical_system: Any = _UNSET,
        custom_voltages: Any = _UNSET,
        tariff_reuse_thermalaccountant: Any = _UNSET,
        tariff: Any = _UNSET,
    ) -> dict[str, Any]:
        changed = False
        for key, value in (
            ("reference_power_entity", reference_power_entity),
            ("reference_energy_entity", reference_energy_entity),
        ):
            if value is _UNSET:
                continue
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{key} must be text or empty")
            normalized = value.strip() if isinstance(value, str) else None
            if not normalized:
                normalized = None
            if self._settings.get(key) != normalized:
                self._settings[key] = normalized
                changed = True
        if electrical_system is not _UNSET or custom_voltages is not _UNSET:
            current_system = (
                self._settings.get("electrical_system")
                if electrical_system is _UNSET
                else electrical_system
            )
            current_custom = (
                self._settings.get("custom_voltages")
                if custom_voltages is _UNSET
                else custom_voltages
            )
            system, custom = normalize_electrical_settings(current_system, current_custom)
            if self._settings.get("electrical_system") != system:
                self._settings["electrical_system"] = system
                changed = True
            if self._settings.get("custom_voltages") != custom:
                self._settings["custom_voltages"] = custom
                changed = True
        tariff_changed = False
        if tariff_reuse_thermalaccountant is not _UNSET:
            reuse = bool(tariff_reuse_thermalaccountant)
            if bool(self._settings.get("tariff_reuse_thermalaccountant")) != reuse:
                self._settings["tariff_reuse_thermalaccountant"] = reuse
                changed = True
                tariff_changed = True
        normalized_tariff: dict[str, Any] = {}
        if tariff is not _UNSET and tariff is not None:
            if not isinstance(tariff, Mapping):
                raise ValueError("Tariff settings must be an object")
            normalized_tariff = normalize_tariff_settings(tariff, include_reuse=False)
            touched = self._config_sync.conflicts_touching(normalized_tariff)
            if touched:
                raise ValueError(
                    "Configuration sync conflict for " + ", ".join(sorted(touched)) + "; resolve it first"
                )
            for key, value in normalized_tariff.items():
                if self._settings.get(key) != value:
                    self._settings[key] = value
                    changed = True
                    tariff_changed = True
        if changed:
            self._settings.setdefault("reference_power_entity", None)
            self._settings.setdefault("reference_energy_entity", None)
            self._subscribe_reference()
            self._learning.refresh()
            self._notify_residual()
            if tariff_changed:
                self._refresh_tariff_sync()
            self._schedule_save()
            await self._async_config_sync_cycle()
        return copy.deepcopy(self._settings)

    # ------------------------------------------------------------------
    # Tariff resolution and ThermalAccountant link
    # ------------------------------------------------------------------

    def _refresh_tariff_sync(self) -> None:
        """Refresh the cached ThermalAccountant tariff config and snapshot."""
        provider = read_tariff_provider(self.hass)
        previous = self._tariff_sync
        if provider.get("available"):
            snapshot = copy.deepcopy(provider.get("snapshot") or {})
            config = copy.deepcopy(provider.get("config") or {})
            changed = (
                not previous.get("available")
                or previous.get("config") != config
                or previous.get("snapshot") != snapshot
            )
            self._tariff_sync = {
                "available": True,
                "reason": None,
                "contract_version": provider.get("contract_version"),
                "currency": provider.get("currency"),
                "config": config,
                "snapshot": snapshot,
                "synced_at": dt_util.now().isoformat(),
            }
            if changed:
                self._schedule_save()
        else:
            if previous.get("available") or previous.get("reason") != provider.get("reason"):
                self._tariff_sync["available"] = False
                self._tariff_sync["reason"] = provider.get("reason")
                self._schedule_save()

    def _currency(self) -> str | None:
        if self._settings.get("tariff_reuse_thermalaccountant"):
            cached = self._tariff_sync.get("currency")
            if isinstance(cached, str) and cached:
                return cached
        currency = getattr(getattr(self.hass, "config", None), "currency", None)
        return str(currency) if currency else None

    def _effective_tariff_config(self) -> tuple[dict[str, Any], bool]:
        """Return the active tariff config and whether it comes from TA."""
        reuse = bool(self._settings.get("tariff_reuse_thermalaccountant"))
        if reuse:
            cached = self._tariff_sync.get("config")
            if isinstance(cached, Mapping):
                config = {key: cached.get(key) for key in TARIFF_FIELDS}
                return config, True
            return {key: None for key in TARIFF_FIELDS}, True
        return effective_tariff_settings(self._settings), False

    def _resolve_tariff_now(self) -> dict[str, Any]:
        config, reused = self._effective_tariff_config()
        now_local = dt_util.now()
        live_snapshot: Mapping[str, Any] | None = None
        stale = False
        if reused:
            synced = self._tariff_sync
            if synced.get("available") and isinstance(synced.get("snapshot"), Mapping):
                live_snapshot = synced.get("snapshot")
            else:
                # Stale cached values stay visible in Settings but are not used
                # for new cost accrual while the provider is away.
                return {
                    "enabled": True,
                    "available": False,
                    "source": "thermalaccountant",
                    "stale": True,
                    "tier": "unknown",
                    "rate": None,
                    "rate_unit": "",
                    "next_change": None,
                    "next_tier": None,
                    "segments": [],
                    "reason": "thermalaccountant_unavailable",
                }
        return resolve_tariff(
            config,
            state_getter(self.hass),
            now_local=now_local,
            source="thermalaccountant" if reused else "local",
            stale=stale,
            live_snapshot=live_snapshot,
        )

    def _settings_response(self) -> dict[str, Any]:
        """Full settings payload including effective tariff and live state."""
        if self._settings.get("tariff_reuse_thermalaccountant"):
            self._refresh_tariff_sync()
        config, reused = self._effective_tariff_config()
        tariff_live = self._resolve_tariff_now()
        synced = self._tariff_sync
        available = bool(synced.get("available")) if reused else True
        tariff_view: dict[str, Any] = {
            "reuse": reused,
            "source": "thermalaccountant" if reused else "local",
            "read_only": reused,
            "available": available,
            "reason": synced.get("reason") if reused and not available else None,
            "stale": reused and not available,
            "synced_at": synced.get("synced_at") if reused else None,
            "contract_version": synced.get("contract_version") if reused else None,
            "currency": self._currency(),
            "config": config,
            "live": tariff_live,
        }
        if reused and isinstance(synced.get("snapshot"), Mapping):
            tariff_view["cached_live"] = copy.deepcopy(synced.get("snapshot"))
        return {
            "settings": copy.deepcopy(self._settings),
            "reference": self.reference_status(),
            "residual": self.residual_state().as_dict(),
            "tariff": tariff_view,
            "config_sync": self._config_sync.snapshot(),
            "electrical": electrical_settings_public(self._settings),
        }

    def _reference_power_reading(self) -> tuple[float | None, bool, str | None]:
        entity_id = self._settings.get("reference_power_entity")
        if not entity_id:
            return None, False, "not_configured"
        state = self.hass.states.get(str(entity_id))
        if state is None or state.state.strip().lower() in _MISSING_STATES:
            return None, False, "reference_missing"
        number = to_float(state.state)
        if number is None:
            return None, False, "reference_invalid"
        unit = state.attributes.get("unit_of_measurement")
        if not isinstance(unit, str):
            unit = "W"
        try:
            watts = power_to_watts(number, unit)
        except ValueError:
            return None, False, REASON_UNSUPPORTED_UNIT
        if watts < 0:
            return None, False, "reference_invalid"
        return watts, True, None

    def reference_status(self) -> dict[str, Any]:
        power_entity = self._settings.get("reference_power_entity")
        energy_entity = self._settings.get("reference_energy_entity")
        power_w, power_available, power_reason = self._reference_power_reading()
        energy_state = self.hass.states.get(str(energy_entity)) if energy_entity else None
        energy_available = bool(
            energy_state is not None and energy_state.state.strip().lower() not in _MISSING_STATES
        )
        return {
            "power_entity": power_entity,
            "power_available": power_available,
            "power_w": power_w,
            "power_reason": power_reason,
            "energy_entity": energy_entity,
            "energy_available": energy_available,
        }

    def residual_state(self) -> ResidualResult:
        reference_power_w, reference_available, reference_reason = self._reference_power_reading()
        reference_configured = bool(self._settings.get("reference_power_entity"))
        loads: list[LoadPower] = []
        for profile_id, profile in self._profiles.items():
            if not profile.get("enabled", True):
                continue
            status = self.get_status(profile_id)
            loads.append(
                LoadPower(
                    profile_id=profile_id,
                    name=str(profile.get("name") or profile_id),
                    power_w=status.power_w if status.available else None,
                    available=status.available,
                    reason=status.reason,
                )
            )
        return compute_residual(
            reference_configured=reference_configured,
            reference_power_w=reference_power_w,
            reference_available=reference_available,
            reference_reason=reference_reason,
            loads=loads,
        )

    def settings_payload(self) -> dict[str, Any]:
        return self._settings_response()

    # ------------------------------------------------------------------
    # Evaluation sessions and automatic learning
    # ------------------------------------------------------------------

    async def async_start_evaluation(
        self,
        profile_id: str,
        *,
        plan_id: str | None = None,
        duration_s: float | None = None,
    ) -> dict[str, Any]:
        return await self._learning.async_start_evaluation(
            profile_id,
            plan_id=plan_id,
            duration_s=duration_s,
        )

    async def async_stop_evaluation(self, profile_id: str) -> dict[str, Any]:
        return await self._learning.async_stop_evaluation(profile_id)

    def get_evaluation(self, profile_id: str) -> dict[str, Any]:
        return self._learning.get_evaluation(profile_id)

    def confirm_evaluation(self, profile_id: str) -> dict[str, Any]:
        return self._learning.confirm_evaluation(profile_id)

    async def async_apply_evaluation(
        self,
        profile_id: str,
        *,
        apply_cells: bool = True,
        apply_rating: bool = False,
        replace_cells: bool = False,
    ) -> dict[str, Any]:
        return await self._learning.async_apply_evaluation(
            profile_id,
            apply_cells=apply_cells,
            apply_rating=apply_rating,
            replace_cells=replace_cells,
        )

    def learning_snapshot(self) -> dict[str, Any]:
        return self._learning.learning_snapshot()

    async def async_apply_learning(
        self,
        profile_id: str,
        state_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        return await self._learning.async_apply_learning(profile_id, state_ids)

    def list_detected_activity(self, profile_id: str | None = None) -> dict[str, Any]:
        return self._learning.list_detected_activity(profile_id)

    # ------------------------------------------------------------------
    # Suggested automations and savings ledgers
    # ------------------------------------------------------------------

    def list_automations_payload(self) -> dict[str, Any]:
        """Return proposals, accepted automations and the savings summary."""
        now_local = dt_util.now()
        proposals = []
        for proposal in self._automation_proposals:
            if not isinstance(proposal, Mapping):
                continue
            item = copy.deepcopy(dict(proposal))
            item["automation"] = self._automations.get(str(proposal.get("automation_id")))
            if item.get("automation") is not None:
                item["automation"] = automation_public(item["automation"], now_local)
            proposals.append(item)
        automations = []
        for record in self._automations.values():
            if not isinstance(record, Mapping):
                continue
            public = automation_public(record, now_local)
            public["ha_automation"] = self._automation_entity_status(
                str(record.get("automation_id") or record.get("id") or "")
            )
            automations.append(public)
        automations.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
        return {
            "proposals": proposals,
            "automations": automations,
            "savings": savings_summary(self._automations, now_local),
        }

    def automation_catalog_payload(self) -> dict[str, Any]:
        """Return the declared automation catalog."""
        return catalog_payload()

    def automation_inventory_snapshot(self) -> dict[str, Any]:
        """Build a fresh inventory snapshot from Home Assistant registries."""
        return async_build_inventory(self.hass)

    def automation_mapping_guidance(self) -> dict[str, Any]:
        """Return catalog, entity map and ranking guidance for an LLM."""
        inventory = self.automation_inventory_snapshot()
        return mapping_guidance_payload(
            inventory,
            proposals=self._automation_proposals,
            catalog=catalog_payload(),
        )

    def scan_automations(self) -> dict[str, Any]:
        """Run detectors and merge new proposals into the stored list."""
        now = dt_util.now()
        detected = detect_suggestions(
            self._profiles,
            existing_proposals=self._automation_proposals,
            existing_automations=self._automations,
            now=now,
        )
        inventory = self.automation_inventory_snapshot()
        detected.extend(
            detect_catalog_proposals(
                inventory,
                profiles=self._profiles,
                existing_proposals=self._automation_proposals + detected,
                existing_automations=self._automations,
                now=now,
            )
        )
        merged, new_items = merge_proposals(self._automation_proposals, detected)
        if new_items:
            self._automation_proposals = merged
            self._schedule_save()
        return self.list_automations_payload()

    def _find_automation_proposal(self, proposal_id: str) -> dict[str, Any]:
        for proposal in self._automation_proposals:
            if str(proposal.get("id")) == str(proposal_id):
                return proposal
        raise KeyError(proposal_id)

    async def async_approve_automation(
        self,
        proposal_id: str,
        *,
        selections: Mapping[str, Any] | None = None,
        options: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Approve a proposal and prepare its HA automation for direct creation."""
        proposal = self._find_automation_proposal(proposal_id)
        if proposal.get("status") == PROPOSAL_DISMISSED:
            raise ValueError("This suggestion was dismissed")
        selected_proposal = proposal
        if proposal.get("path_id") and (selections or options):
            selected_proposal = apply_proposal_selection(
                proposal,
                selections=selections,
                options=options,
            )
            # Preserve the stable suggestion ID while the generated automation
            # ID follows the user's selected targets.
            proposal["selected_bindings"] = copy.deepcopy(selected_proposal.get("selected_bindings"))
            proposal["options"] = copy.deepcopy(selected_proposal.get("options"))
            proposal["config"] = copy.deepcopy(selected_proposal.get("config"))
            proposal["automation_id"] = selected_proposal.get("automation_id")
            proposal["roles"] = copy.deepcopy(selected_proposal.get("roles"))
        automation_id = str(selected_proposal.get("automation_id") or selected_proposal.get("id"))
        existing = self._automations.get(automation_id)
        if existing is not None and existing.get("status") != AUTOMATION_PENDING:
            raise ValueError("This automation was already added")
        record = new_automation_record(
            selected_proposal,
            now=dt_util.now(),
            currency=self._currency(),
        )
        self._automations[automation_id] = record
        proposal["status"] = PROPOSAL_APPROVED
        self._schedule_save()
        return {
            "record": automation_public(record, dt_util.now()),
            "automation_id": automation_id,
            "config": copy.deepcopy(record.get("automation_config")),
        }

    async def async_confirm_automation(self, proposal_id: str, automation_id: str | None = None) -> dict[str, Any]:
        """Mark a pending automation active after Home Assistant created it."""
        proposal = self._find_automation_proposal(proposal_id)
        key = str(automation_id or proposal.get("automation_id") or proposal.get("id"))
        record = self._automations.get(key)
        if record is None:
            raise ValueError("Approve the suggestion first")
        if record.get("status") == AUTOMATION_ACTIVE:
            return automation_public(record, dt_util.now())
        if record.get("status") != AUTOMATION_PENDING:
            raise ValueError("This automation is not waiting to be added")
        now = dt_util.now()
        record["status"] = AUTOMATION_ACTIVE
        record["accepted_at"] = now.isoformat()
        record["ledger"]["started_at"] = now.isoformat()
        self._savings_last_mono[key] = self.clock()
        self._automation_running_cache[key] = self._automation_running(record)
        self._schedule_save()
        self._re_evaluate_profile_for_automation(record)
        return automation_public(record, now)

    async def async_cancel_automation_add(self, proposal_id: str) -> dict[str, Any]:
        """Revert a pending add after the Home Assistant config API refused it."""
        proposal = self._find_automation_proposal(proposal_id)
        key = str(proposal.get("automation_id") or proposal.get("id"))
        record = self._automations.get(key)
        if record is not None and record.get("status") == AUTOMATION_PENDING:
            self._automations.pop(key, None)
            proposal["status"] = "proposed"
            self._schedule_save()
            self._re_evaluate_profile_for_automation(record)
        return self.list_automations_payload()

    async def async_dismiss_automation(self, proposal_id: str) -> dict[str, Any]:
        proposal = self._find_automation_proposal(proposal_id)
        if proposal.get("status") != PROPOSAL_APPROVED:
            proposal["status"] = PROPOSAL_DISMISSED
            self._schedule_save()
        return self.list_automations_payload()

    async def async_set_automation_enabled(self, automation_id: str, enabled: bool) -> dict[str, Any]:
        record = self._automations.get(str(automation_id))
        if record is None:
            raise KeyError(automation_id)
        status = record.get("status")
        if status not in (AUTOMATION_ACTIVE, AUTOMATION_PAUSED):
            raise ValueError("This automation is not active")
        record["status"] = AUTOMATION_ACTIVE if bool(enabled) else AUTOMATION_PAUSED
        if record["status"] == AUTOMATION_ACTIVE:
            self._savings_last_mono[str(automation_id)] = self.clock()
        self._schedule_save()
        self._re_evaluate_profile_for_automation(record)
        return automation_public(record, dt_util.now())

    async def async_delete_automation(self, automation_id: str) -> dict[str, Any]:
        record = self._automations.pop(str(automation_id), None)
        if record is not None:
            proposal_id = str(record.get("proposal_id"))
            for proposal in self._automation_proposals:
                if str(proposal.get("id")) == proposal_id:
                    proposal["status"] = "proposed"
                    break
            self._schedule_save()
            self._re_evaluate_profile_for_automation(record)
        return self.list_automations_payload()

    def _re_evaluate_profile_for_automation(self, record: Mapping[str, Any]) -> None:
        profile_id = str(record.get("profile_id") or "")
        if profile_id in self._profiles:
            self._evaluate_profile(profile_id)

    def _accrue_automation_savings(self, now_mono: float) -> bool:
        """Accrue active automations' ledgers since their last observation."""
        if not self._automations:
            return False
        now_local = dt_util.now()
        getter = state_getter(self.hass)
        tariff = None
        changed = False
        for key, record in self._automations.items():
            if not isinstance(record, dict):
                continue
            last = self._savings_last_mono.get(key)
            self._savings_last_mono[key] = now_mono
            if record.get("status") != AUTOMATION_ACTIVE or last is None:
                continue
            dt_seconds = now_mono - last
            if dt_seconds <= 0:
                continue
            # Guard against a long pause or clock jump in one step.
            dt_seconds = min(dt_seconds, 600.0)
            if not self._automation_running(record):
                continue
            if not automation_condition_active(record, self._profiles, getter):
                continue
            raw_baseline = record.get("baseline")
            baseline = raw_baseline if isinstance(raw_baseline, Mapping) else {}
            try:
                baseline_w = float(baseline.get("power_w") or 0.0)
            except (TypeError, ValueError):
                baseline_w = 0.0
            if baseline_w <= 0:
                continue
            if tariff is None:
                tariff = self._resolve_tariff_now()
            rate = tariff.get("rate") if tariff.get("available") else None
            accrue_savings(
                record,
                now_local=now_local,
                dt_seconds=dt_seconds,
                baseline_w=baseline_w,
                actual_w=0.0,
                rate=float(rate) if isinstance(rate, (int, float)) else None,
            )
            changed = True
        return changed

    def overview_payload(self) -> dict[str, Any]:
        """Aggregate live state for the Overview tab."""
        if self._settings.get("tariff_reuse_thermalaccountant"):
            self._refresh_tariff_sync()
        profiles: list[dict[str, Any]] = []
        total_power = 0.0
        total_energy = 0.0
        available_count = 0
        enabled_count = 0
        for profile_id, profile in self._profiles.items():
            if not isinstance(profile, Mapping):
                continue
            enabled = bool(profile.get("enabled", True))
            if enabled:
                enabled_count += 1
            status = self.get_status(profile_id)
            energy_kwh = self.profile_energy_kwh(profile_id)
            if enabled and status.available and status.power_w is not None:
                total_power += float(status.power_w)
                available_count += 1
            if enabled and energy_kwh is not None:
                total_energy += float(energy_kwh)
            profiles.append(
                {
                    "id": profile_id,
                    "name": profile.get("name"),
                    "enabled": enabled,
                    "type": profile.get("type") or PROFILE_TYPE_TABLE,
                    "power_w": status.power_w if status.available else None,
                    "energy_kwh": energy_kwh,
                    "available": status.available,
                    "reason": status.reason,
                    "automation_id": (status.details or {}).get("automation_id"),
                    "category": category_public(profile.get("category")),
                    "rating": rating_public(profile.get("rating")),
                    "rating_check": compare_power_to_rating(
                        status.power_w if status.available else None,
                        profile.get("rating"),
                    ),
                }
            )
        profiles.sort(key=lambda item: -float(item.get("power_w") or 0.0))
        now_local = dt_util.now()
        return {
            "power_w": total_power,
            "energy_kwh": total_energy,
            "enabled_profiles": enabled_count,
            "available_profiles": available_count,
            "profiles": profiles,
            "residual": self.residual_state().as_dict(),
            "tariff": self._resolve_tariff_now(),
            "savings": savings_summary(self._automations, now_local),
            "currency": self._currency(),
        }

    # ------------------------------------------------------------------
    # Period reconciliation
    # ------------------------------------------------------------------

    def _owned_energy_entity_id(self, profile_id: str) -> str | None:
        registry = er.async_get(self.hass)
        entity_id = registry.async_get_entity_id("sensor", "energyaccountant", f"{profile_id}_energy")
        return str(entity_id) if isinstance(entity_id, str) else None

    def _profile_energy_entity(self, profile_id: str, profile: Mapping[str, Any]) -> tuple[str | None, bool]:
        profile_type = profile.get("type") or PROFILE_TYPE_TABLE
        if profile_type == PROFILE_TYPE_EXTERNAL_ENERGY:
            config = profile.get("config") or {}
            if config.get("accounting_mode") == ACCOUNTING_MODE_READ_ONLY:
                entity = config.get("energy_entity")
                return (str(entity) if entity else None), False
        return self._owned_energy_entity_id(profile_id), True

    def _energy_unit_factor(self, entity_id: str | None, owned: bool) -> float:
        unit: Any = None
        if entity_id:
            state = self.hass.states.get(entity_id)
            if state is not None:
                unit = state.attributes.get("unit_of_measurement")
        if isinstance(unit, str) and unit in ENERGY_TO_WH:
            return ENERGY_TO_WH[unit]
        if owned:
            return 1000.0
        return 1000.0

    async def async_reconcile_period(self, start: datetime, end: datetime) -> dict[str, Any]:
        reference_entity = self._settings.get("reference_energy_entity")
        reference_entity = str(reference_entity) if reference_entity else None
        profile_series: list[tuple[SeriesInput, str | None, bool]] = []
        entity_ids: list[str] = []
        if reference_entity:
            entity_ids.append(reference_entity)
        for profile_id, profile in self._profiles.items():
            if not profile.get("enabled", True):
                continue
            entity_id, owned = self._profile_energy_entity(profile_id, profile)
            profile_series.append(
                (
                    SeriesInput(
                        profile_id=profile_id,
                        name=str(profile.get("name") or profile_id),
                        entity_id=entity_id,
                    ),
                    entity_id,
                    owned,
                )
            )
            if entity_id and entity_id not in entity_ids:
                entity_ids.append(entity_id)

        rows_by_entity = await recorder_query.async_fetch_statistics(self.hass, start, end, entity_ids)
        reference_rows = rows_by_entity.get(reference_entity, []) if reference_entity else []
        reference_factor = self._energy_unit_factor(reference_entity, False)
        reference = SeriesInput(
            profile_id=None,
            name="Whole-home meter",
            entity_id=reference_entity,
            buckets=tuple(buckets_from_statistics_rows(reference_rows, reference_factor)),
        )
        profiles: list[SeriesInput] = []
        for series, entity_id, owned in profile_series:
            rows = rows_by_entity.get(entity_id, []) if entity_id else []
            factor = self._energy_unit_factor(entity_id, owned)
            profiles.append(
                SeriesInput(
                    profile_id=series.profile_id,
                    name=series.name,
                    entity_id=series.entity_id,
                    buckets=tuple(buckets_from_statistics_rows(rows, factor)),
                )
            )
        return reconcile_period(
            period_start=start.timestamp(),
            period_end=end.timestamp(),
            reference=reference,
            profiles=profiles,
        )

    # ------------------------------------------------------------------
    # Calibration evidence and bounded calibration proposals
    # ------------------------------------------------------------------

    def _current_source_power_map(self) -> dict[tuple[str, str], float | None]:
        mapping: dict[tuple[str, str], float | None] = {}
        for domain, snapshot in self._provider_snapshots.items():
            if not snapshot.available:
                continue
            for source in snapshot.sources:
                mapping[(domain, source.source_id)] = (
                    source.power_w if source.available else None
                )
        return mapping

    def _record_calibration_observations(self, now: float) -> None:
        """Record periodic reference evidence for estimator sources."""
        current_powers = self._current_source_power_map()
        previous_powers = self._last_estimator_powers
        if not self._settings.get("reference_power_entity"):
            self._last_estimator_powers = current_powers
            return
        reference_w, reference_available, _reason = self._reference_power_reading()
        for profile_id, profile in list(self._profiles.items()):
            if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_ESTIMATOR:
                continue
            if not profile.get("enabled", True):
                continue
            config = profile["config"]
            domain = str(config.get("provider"))
            source_id = str(config.get("source_id"))
            snapshot = self._provider_snapshots.get(domain)
            if snapshot is None or not snapshot.available:
                continue
            source = snapshot.source_map().get(source_id)
            status = self.get_status(profile_id)
            if (
                source is None
                or not source.available
                or source.power_w is None
                or not status.available
                or status.power_w is None
            ):
                continue
            key = (domain, source_id)
            last_recorded = self._calibration_evidence_last_ts.get(key)
            if last_recorded is not None and now - last_recorded < CALIBRATION_EVIDENCE_INTERVAL_SECONDS:
                continue
            usable = True
            excluded_reason: str | None = None
            observed_power: float | None = None
            other_power = 0.0
            if not reference_available or reference_w is None:
                usable = False
                excluded_reason = "reference_unavailable"
            else:
                other_statuses = [
                    (other_id, self.get_status(other_id))
                    for other_id, other in self._profiles.items()
                    if other_id != profile_id and other.get("enabled", True)
                ]
                if any(not item.available or item.power_w is None for _, item in other_statuses):
                    usable = False
                    excluded_reason = "incomplete_coverage"
                else:
                    other_power = sum(float(item.power_w or 0.0) for _, item in other_statuses)
                    observed_power = reference_w - other_power
                    if observed_power < 0:
                        usable = False
                        excluded_reason = "negative_residual"
                    else:
                        for other_id, other_profile in self._profiles.items():
                            if other_id == profile_id or not other_profile.get("enabled", True):
                                continue
                            if (other_profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_ESTIMATOR:
                                continue
                            other_config = other_profile["config"]
                            other_key = (
                                str(other_config.get("provider")),
                                str(other_config.get("source_id")),
                            )
                            previous = previous_powers.get(other_key)
                            current = current_powers.get(other_key)
                            if previous is None or current is None:
                                continue
                            change = abs(current - previous)
                            scale = max(abs(previous), abs(current), 1.0)
                            if change > max(25.0, 0.1 * scale):
                                usable = False
                                excluded_reason = "concurrent_source_change"
                                break
            sample = {
                "timestamp": now,
                "predicted_power_w": float(source.power_w),
                "observed_power_w": observed_power,
                "usable": usable,
                "excluded_reason": excluded_reason,
                "mode": source.mode,
                "confidence": source.confidence,
                "model_version": source.model_version or snapshot.model_version,
                "contract_version": source.contract_version or snapshot.contract_version,
                "calibration_generation": self._calibration_generation(domain, source_id),
                "conditions": {
                    "delivered_w": source.delivered_w,
                    **(dict(source.context) if source.context else {}),
                },
                "reference_power_w": reference_w if reference_available else None,
                "other_power_w": other_power,
            }
            evidence_list = (
                self._calibration_evidence.setdefault(domain, {}).setdefault(source_id, [])
            )
            evidence_list.append(sample)
            if len(evidence_list) > CALIBRATION_EVIDENCE_MAX_SAMPLES:
                del evidence_list[: len(evidence_list) - CALIBRATION_EVIDENCE_MAX_SAMPLES]
            self._calibration_evidence_last_ts[key] = now
            self._schedule_save()
        self._last_estimator_powers = current_powers

    def _calibration_entry(self, provider: str, source_id: str) -> dict[str, Any] | None:
        provider_calibration = self._calibration.get(provider)
        if not isinstance(provider_calibration, Mapping):
            return None
        sources = provider_calibration.get("sources")
        if not isinstance(sources, Mapping):
            return None
        entry = sources.get(source_id)
        return dict(entry) if isinstance(entry, Mapping) else None

    def calibration_info(self, profile_id: str) -> dict[str, Any] | None:
        profile = self._profiles.get(profile_id)
        if profile is None or (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_ESTIMATOR:
            return None
        config = profile["config"]
        domain = str(config.get("provider"))
        source_id = str(config.get("source_id"))
        snapshot = self._provider_snapshots.get(domain)
        schema_parameters = None
        model_version = None
        contract_version = None
        if snapshot is not None:
            model_version = snapshot.model_version
            contract_version = snapshot.contract_version
            if snapshot.available and isinstance(snapshot.calibration_schema, Mapping):
                parameters = snapshot.calibration_schema.get("parameters")
                if isinstance(parameters, Mapping) and parameters:
                    schema_parameters = copy.deepcopy(dict(parameters))
        entry = self._calibration_entry(domain, source_id)
        generation = 1
        accepted = None
        applied_at = None
        if entry is not None:
            raw_generation = entry.get("generation")
            if (
                isinstance(raw_generation, int)
                and not isinstance(raw_generation, bool)
                and raw_generation >= 1
            ):
                generation = raw_generation
            parameters = entry.get("parameters")
            if isinstance(parameters, Mapping):
                accepted = copy.deepcopy(dict(parameters))
            applied_at = entry.get("applied_at")
        evidence = self._calibration_evidence.get(domain, {}).get(source_id, [])
        usable_count = sum(
            1
            for sample in evidence
            if isinstance(sample, Mapping) and sample.get("usable", True)
        )
        pending = sum(
            1
            for proposal in self._calibration_proposals
            if proposal.get("profile_id") == profile_id and proposal.get("status") == "proposed"
        )
        return {
            "provider": domain,
            "source_id": source_id,
            "generation": generation,
            "accepted_parameters": accepted,
            "applied_at": applied_at,
            "model_version": model_version,
            "contract_version": contract_version,
            "schema_parameters": schema_parameters,
            "evidence_count": len(evidence),
            "evidence_usable_count": usable_count,
            "pending_proposals": pending,
            "provider_available": bool(snapshot and snapshot.available),
            "provider_reason": snapshot.reason if snapshot else "provider_unknown",
        }

    def _calibration_proposal_public(self, proposal: Mapping[str, Any]) -> dict[str, Any]:
        payload = copy.deepcopy(dict(proposal))
        profile = self._profiles.get(str(payload.get("profile_id"))) or {}
        payload["profile_name"] = profile.get("name")
        return payload

    def _find_calibration_proposal(self, proposal_id: str) -> dict[str, Any]:
        for proposal in self._calibration_proposals:
            if proposal.get("id") == proposal_id:
                return proposal
        raise KeyError(proposal_id)

    def list_calibration_proposals(self, profile_id: str | None = None) -> list[dict[str, Any]]:
        items = [
            proposal
            for proposal in self._calibration_proposals
            if profile_id is None or proposal.get("profile_id") == profile_id
        ]
        items.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
        return [self._calibration_proposal_public(proposal) for proposal in items]

    def get_calibration_proposal(self, proposal_id: str) -> dict[str, Any] | None:
        for proposal in self._calibration_proposals:
            if proposal.get("id") == proposal_id:
                return self._calibration_proposal_public(proposal)
        return None

    def calibration_proposal_counts(self) -> dict[str, int]:
        counts = {
            "proposed": 0,
            "approved": 0,
            "rejected": 0,
            "total": len(self._calibration_proposals),
        }
        for proposal in self._calibration_proposals:
            status = str(proposal.get("status"))
            if status in counts:
                counts[status] += 1
        return counts

    def _calibration_rejection(
        self,
        issues: list[ValidationIssue],
        diagnostics: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "status": "rejected",
            "issues": [issue.as_dict() for issue in issues],
            "diagnostics": copy.deepcopy(dict(diagnostics or {})),
            "proposal": None,
            "proposed_parameters": None,
        }

    async def async_propose_calibration(self, profile_id: str) -> dict[str, Any]:
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise KeyError(profile_id)
        if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_ESTIMATOR:
            raise ValueError("Tuning is only available for integration estimates.")
        self._poll_providers()
        config = profile["config"]
        domain = str(config.get("provider"))
        source_id = str(config.get("source_id"))
        snapshot = self._provider_snapshots.get(domain)
        if snapshot is None or not snapshot.available:
            reason = snapshot.reason if snapshot else "provider_unknown"
            return self._calibration_rejection(
                [
                    ValidationIssue(
                        SEVERITY_ERROR,
                        reason or "provider_unavailable",
                        "The estimate integration is unavailable, so tuning cannot run.",
                        {},
                    )
                ]
            )
        schema = snapshot.calibration_schema
        parameters_schema = schema.get("parameters") if isinstance(schema, Mapping) else None
        if not isinstance(parameters_schema, Mapping) or not parameters_schema:
            return self._calibration_rejection(
                [
                    ValidationIssue(
                        SEVERITY_ERROR,
                        "no_calibration_schema",
                        "The estimate integration does not provide adjustable settings.",
                        {},
                    )
                ]
            )
        specs, schema_issues = parse_parameters_schema(parameters_schema)
        if specs is None:
            return self._calibration_rejection(schema_issues)
        source = snapshot.source_map().get(source_id)
        if source is None:
            return self._calibration_rejection(
                [
                    ValidationIssue(
                        SEVERITY_ERROR,
                        "provider_source_missing",
                        "The integration is not reporting this device, so settings cannot be suggested.",
                        {"source_id": source_id},
                    )
                ]
            )
        if not source.available or source.power_w is None:
            return self._calibration_rejection(
                [
                    ValidationIssue(
                        SEVERITY_ERROR,
                        "source_unavailable",
                        "The integration has no estimate for this device right now, so the suggestion cannot be checked.",
                        {"source_id": source_id},
                    )
                ]
            )
        entry = self._calibration_entry(domain, source_id)
        current_generation = 1
        stored_parameters: Mapping[str, Any] | None = None
        if entry is not None:
            raw_generation = entry.get("generation")
            if (
                isinstance(raw_generation, int)
                and not isinstance(raw_generation, bool)
                and raw_generation >= 1
            ):
                current_generation = raw_generation
            if isinstance(entry.get("parameters"), Mapping):
                stored_parameters = entry["parameters"]
        current, current_issues = validate_parameters(
            parameters_schema,
            stored_parameters or {},
            require_all=False,
        )
        if current is None:
            return self._calibration_rejection(current_issues)
        adapter = self._providers.get(domain)
        if adapter is None:
            return self._calibration_rejection(
                [
                    ValidationIssue(
                        SEVERITY_ERROR,
                        "provider_unknown",
                        "No integration adapter is registered for this estimate.",
                        {"provider": domain},
                    )
                ]
            )
        baseline_power_w = float(source.power_w)

        def response_ratio(parameters: Mapping[str, float]) -> float | None:
            if all(abs(float(parameters.get(name, 0.0)) - current[name]) < 1e-12 for name in current):
                return 1.0
            try:
                preview = adapter.preview_calibration(
                    source_id,
                    dict(parameters),
                    current,
                    baseline_power_w=baseline_power_w,
                )
            except Exception:
                _LOGGER.debug("Provider calibration preview failed", exc_info=True)
                return None
            ratio = preview.get("ratio")
            if (
                isinstance(ratio, bool)
                or not isinstance(ratio, (int, float))
                or not math.isfinite(float(ratio))
            ):
                return None
            return float(ratio)

        evidence_raw = self._calibration_evidence.get(domain, {}).get(source_id, [])
        evidence = [
            EvidenceSample.from_dict(sample)
            for sample in evidence_raw
            if isinstance(sample, Mapping)
        ]
        result = propose_calibration(
            parameters_schema,
            current_parameters=current,
            current_generation=current_generation,
            evidence=evidence,
            model_version=snapshot.model_version,
            contract_version=snapshot.contract_version,
            response_ratio=response_ratio,
        )
        issues_payload = [issue.as_dict() for issue in result.issues]
        response: dict[str, Any] = {
            "status": result.status,
            "issues": issues_payload,
            "diagnostics": result.diagnostics,
            "proposal": None,
            "proposed_parameters": result.proposed_parameters,
        }
        if not result.proposed:
            return response
        timestamp = now_iso()
        proposal = {
            "id": str(uuid.uuid4()),
            "profile_id": profile_id,
            "provider": domain,
            "source_id": source_id,
            "created_at": timestamp,
            "status": "proposed",
            "base_generation": current_generation,
            "schema_model_version": snapshot.model_version,
            "schema_contract_version": snapshot.contract_version,
            "current_parameters": copy.deepcopy(current),
            "proposed_parameters": copy.deepcopy(result.proposed_parameters),
            "diagnostics": copy.deepcopy(result.diagnostics),
            "issues": copy.deepcopy(issues_payload),
            "approved_generation": None,
            "approved_at": None,
            "rejected_at": None,
            "note": None,
        }
        self._calibration_proposals.append(proposal)
        self._schedule_save()
        response["proposal"] = self._calibration_proposal_public(proposal)
        return response

    async def async_approve_calibration_proposal(self, proposal_id: str) -> dict[str, Any]:
        proposal = self._find_calibration_proposal(proposal_id)
        if proposal.get("status") != "proposed":
            raise ValueError("This suggestion has already been decided.")
        profile_id = str(proposal.get("profile_id"))
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise ValueError("Device profile not found")
        if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_ESTIMATOR:
            raise ValueError("Tuning is only available for integration estimates.")
        config = profile["config"]
        domain = str(proposal.get("provider"))
        source_id = str(proposal.get("source_id"))
        if str(config.get("provider")) != domain or str(config.get("source_id")) != source_id:
            raise ValueError("The estimate source changed, so this suggestion is out of date.")
        self._refresh_and_reapply()
        snapshot = self._provider_snapshots.get(domain)
        if snapshot is None or not snapshot.available:
            reason = snapshot.reason if snapshot else "provider_unknown"
            raise ValueError(f"The estimate integration is unavailable, so this suggestion cannot be approved: {reason}")
        if (
            snapshot.model_version != proposal.get("schema_model_version")
            or snapshot.contract_version != proposal.get("schema_contract_version")
        ):
            raise ValueError("The integration version changed, so this suggestion is out of date.")
        schema = snapshot.calibration_schema
        parameters_schema = schema.get("parameters") if isinstance(schema, Mapping) else None
        validated, issues = validate_parameters(
            parameters_schema,
            proposal.get("proposed_parameters"),
            require_all=True,
        )
        if validated is None:
            raise ValueError("Invalid adjustment settings: " + "; ".join(issue.message for issue in issues))
        adapter = self._providers.get(domain)
        if adapter is None:
            raise ValueError("No estimate source is registered for this integration.")
        adapter.apply_calibration(source_id, validated)
        timestamp = now_iso()
        provider_calibration = self._calibration.get(domain)
        if not isinstance(provider_calibration, dict):
            provider_calibration = {"sources": {}}
            self._calibration[domain] = provider_calibration
        sources = provider_calibration.get("sources")
        if not isinstance(sources, dict):
            sources = {}
            provider_calibration["sources"] = sources
        entry = sources.get(source_id)
        entry = dict(entry) if isinstance(entry, Mapping) else {}
        raw_generation = entry.get("generation")
        old_generation = (
            raw_generation
            if isinstance(raw_generation, int)
            and not isinstance(raw_generation, bool)
            and raw_generation >= 1
            else 1
        )
        new_generation = old_generation + 1
        history = list(entry.get("history") or [])
        history.append(
            {
                "generation": old_generation,
                "parameters": copy.deepcopy(entry.get("parameters")),
                "replaced_at": timestamp,
            }
        )
        entry.update(
            {
                "generation": new_generation,
                "parameters": validated,
                "applied_at": timestamp,
                "model_version": snapshot.model_version,
                "contract_version": snapshot.contract_version,
                "history": history[-20:],
            }
        )
        sources[source_id] = entry
        proposal["status"] = "approved"
        proposal["approved_at"] = timestamp
        proposal["approved_generation"] = new_generation
        self._schedule_save()
        # Provider estimates under the new calibration apply prospectively.
        self._poll_providers()
        return {
            "proposal": self._calibration_proposal_public(proposal),
            "profile_id": profile_id,
            "generation": new_generation,
        }

    async def async_reject_calibration_proposal(
        self, proposal_id: str, note: str | None = None
    ) -> dict[str, Any]:
        proposal = self._find_calibration_proposal(proposal_id)
        if proposal.get("status") != "proposed":
            raise ValueError("This suggestion has already been decided.")
        proposal["status"] = "rejected"
        proposal["rejected_at"] = now_iso()
        proposal["note"] = note
        self._schedule_save()
        return self._calibration_proposal_public(proposal)

    # ------------------------------------------------------------------
    # Trainer and proposals
    # ------------------------------------------------------------------

    @property
    def proposals(self) -> list[dict[str, Any]]:
        return self._proposals

    def proposal_counts(self) -> dict[str, int]:
        counts = {"proposed": 0, "approved": 0, "rejected": 0, "total": len(self._proposals)}
        for proposal in self._proposals:
            status = str(proposal.get("status"))
            if status in counts:
                counts[status] += 1
        return counts

    def _proposal_public(self, proposal: Mapping[str, Any]) -> dict[str, Any]:
        payload = copy.deepcopy(dict(proposal))
        config = payload.get("config") or {}
        payload["config"] = config_to_public(
            config.get("axes") or [],
            config.get("cells") or {},
            config.get("breakdown_axis_id"),
        )
        profile = self._profiles.get(str(payload.get("profile_id"))) or {}
        payload["profile_name"] = profile.get("name")
        payload["proposed_cell_count"] = len(config.get("cells") or {})
        return payload

    def list_proposals(self, profile_id: str | None = None) -> list[dict[str, Any]]:
        items = [
            proposal
            for proposal in self._proposals
            if profile_id is None or proposal.get("profile_id") == profile_id
        ]
        items.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
        return [self._proposal_public(proposal) for proposal in items]

    def get_proposal(self, proposal_id: str) -> dict[str, Any] | None:
        for proposal in self._proposals:
            if proposal.get("id") == proposal_id:
                return self._proposal_public(proposal)
        return None

    def _find_proposal(self, proposal_id: str) -> dict[str, Any]:
        for proposal in self._proposals:
            if proposal.get("id") == proposal_id:
                return proposal
        raise KeyError(proposal_id)

    def _axis_history_samples(
        self,
        axis: Mapping[str, Any],
        raw_states: list[dict[str, Any]],
    ) -> list[StateSample]:
        samples: list[StateSample] = []
        attribute = axis.get("attribute")
        for raw in raw_states:
            raw_state = raw.get("state")
            if isinstance(raw_state, str) and raw_state.strip().lower() in _MISSING_STATES:
                value: Any = None
            elif attribute:
                value = (raw.get("attributes") or {}).get(attribute)
            else:
                value = raw_state
            samples.append(StateSample(float(raw.get("timestamp", 0.0)), value))
        return samples

    def _raw_energy_samples(
        self,
        entity_id: str,
        raw_states: list[dict[str, Any]],
        override_unit: str | None,
    ) -> list[EnergySample]:
        fallback_unit = override_unit
        if not fallback_unit:
            state = self.hass.states.get(entity_id)
            if state is not None:
                unit = state.attributes.get("unit_of_measurement")
                if isinstance(unit, str):
                    fallback_unit = unit
        samples: list[EnergySample] = []
        for raw in raw_states:
            raw_state = raw.get("state")
            value: float | None = None
            if not (
                isinstance(raw_state, str) and raw_state.strip().lower() in _MISSING_STATES
            ):
                number = to_float(raw_state)
                unit = (
                    override_unit
                    or (raw.get("attributes") or {}).get("unit_of_measurement")
                    or fallback_unit
                )
                if number is not None and isinstance(unit, str):
                    try:
                        value = energy_to_wh(number, unit)
                    except ValueError:
                        value = None
            samples.append(EnergySample(float(raw.get("timestamp", 0.0)), value))
        return samples

    def _raw_power_samples(
        self,
        entity_id: str,
        raw_states: list[dict[str, Any]],
        override_unit: str | None,
    ) -> list[PowerSample]:
        fallback_unit = override_unit
        if not fallback_unit:
            state = self.hass.states.get(entity_id)
            if state is not None:
                unit = state.attributes.get("unit_of_measurement")
                if isinstance(unit, str):
                    fallback_unit = unit
        samples: list[PowerSample] = []
        for raw in raw_states:
            raw_state = raw.get("state")
            value: float | None = None
            if not (
                isinstance(raw_state, str) and raw_state.strip().lower() in _MISSING_STATES
            ):
                number = to_float(raw_state)
                unit = (
                    override_unit
                    or (raw.get("attributes") or {}).get("unit_of_measurement")
                    or fallback_unit
                )
                if number is not None and isinstance(unit, str):
                    try:
                        value = power_to_watts(number, unit)
                    except ValueError:
                        value = None
            samples.append(PowerSample(float(raw.get("timestamp", 0.0)), value))
        return samples

    def _training_rejection(
        self,
        issues: list[ValidationIssue],
        diagnostics: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "status": "rejected",
            "issues": [issue.as_dict() for issue in issues],
            "diagnostics": copy.deepcopy(dict(diagnostics or {"history": {}})),
            "proposal": None,
            "background_w": None,
        }

    async def async_train_profile(
        self,
        profile_id: str,
        start: datetime,
        end: datetime,
        *,
        window_seconds: float = 300.0,
        baseline_coordinate: Mapping[str, Any] | None = None,
        seed: int = 0,
    ) -> dict[str, Any]:
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise KeyError(profile_id)
        if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_TABLE:
            raise ValueError("Only measured devices can learn from history.")
        if end <= start:
            raise ValueError("The end time must be after the start time.")

        reference_energy_entity = self._settings.get("reference_energy_entity")
        reference_power_entity = self._settings.get("reference_power_entity")
        if not reference_energy_entity and not reference_power_entity:
            return self._training_rejection(
                [
                    ValidationIssue(
                        SEVERITY_ERROR,
                        "reference_not_configured",
                        "Choose a whole-home power or energy sensor before learning from history.",
                        {},
                    )
                ]
            )

        config = profile["config"]
        axes = config.get("axes") or []
        other_profiles: list[tuple[str, dict[str, Any], str, bool]] = []
        for other_id, other in self._profiles.items():
            if other_id == profile_id or not other.get("enabled", True):
                continue
            entity_id, owned = self._profile_energy_entity(other_id, other)
            if not entity_id:
                return self._training_rejection(
                    [
                        ValidationIssue(
                            SEVERITY_ERROR,
                            "other_profile_missing_energy",
                            "Another enabled device profile has no energy sensor for subtracting its energy.",
                            {"profile_id": other_id, "name": other.get("name")},
                        )
                    ]
                )
            other_profiles.append((other_id, other, entity_id, owned))

        entity_ids: list[str] = [str(axis["source_entity"]) for axis in axes]
        reference_entity = str(reference_energy_entity or reference_power_entity)
        entity_ids.append(reference_entity)
        entity_ids.extend(entity_id for _, _, entity_id, _ in other_profiles)

        raw_histories = await history_loader.async_fetch_entity_states(
            self.hass, start, end, entity_ids
        )
        axis_histories = {
            axis["id"]: self._axis_history_samples(axis, raw_histories.get(axis["source_entity"], []))
            for axis in axes
        }
        reference_energy: list[EnergySample] | None = None
        reference_power: list[PowerSample] | None = None
        if reference_energy_entity:
            reference_energy = self._raw_energy_samples(
                str(reference_energy_entity),
                raw_histories.get(str(reference_energy_entity), []),
                None,
            )
        else:
            reference_power = self._raw_power_samples(
                str(reference_power_entity),
                raw_histories.get(str(reference_power_entity), []),
                None,
            )
        other_energy: dict[str, list[EnergySample]] = {}
        for other_id, other, entity_id, _owned in other_profiles:
            other_config = other.get("config") or {}
            override = (
                other_config.get("energy_unit")
                if other.get("type") == PROFILE_TYPE_EXTERNAL_ENERGY
                else None
            )
            other_energy[other_id] = self._raw_energy_samples(
                entity_id,
                raw_histories.get(entity_id, []),
                override,
            )

        dataset = build_training_windows(
            axes,
            axis_histories=axis_histories,
            start=start.timestamp(),
            end=end.timestamp(),
            window_seconds=window_seconds,
            reference_energy=reference_energy,
            reference_power=reference_power,
            other_energy=other_energy,
        )
        result = await self.hass.async_add_executor_job(
            partial(
                train_table_profile,
                config,
                dataset.windows,
                dataset_diagnostics=dataset.diagnostics,
                baseline_coordinate=baseline_coordinate,
                seed=seed,
            )
        )
        issues_payload = [issue.as_dict() for issue in result.issues]
        response: dict[str, Any] = {
            "status": result.status,
            "issues": issues_payload,
            "diagnostics": result.diagnostics,
            "proposal": None,
            "background_w": result.background_w,
        }
        if not result.proposed:
            return response

        timestamp = now_iso()
        proposal = {
            "id": str(uuid.uuid4()),
            "profile_id": profile_id,
            "created_at": timestamp,
            "status": "proposed",
            "base_revision": profile.get("revision"),
            "config": copy.deepcopy(result.proposed_config),
            "diagnostics": copy.deepcopy(result.diagnostics),
            "issues": copy.deepcopy(issues_payload),
            "background_w": result.background_w,
            "period_start": start.isoformat(),
            "period_end": end.isoformat(),
            "window_seconds": window_seconds,
            "seed": seed,
            "approved_revision": None,
            "approved_at": None,
            "rejected_at": None,
            "note": None,
        }
        self._proposals.append(proposal)
        self._schedule_save()
        response["proposal"] = self._proposal_public(proposal)
        return response

    async def async_approve_proposal(self, proposal_id: str) -> dict[str, Any]:
        proposal = self._find_proposal(proposal_id)
        if proposal.get("status") != "proposed":
            raise ValueError("This suggestion has already been decided.")
        profile_id = str(proposal.get("profile_id"))
        updated = await self.async_update_profile(profile_id, config=proposal.get("config"))
        timestamp = now_iso()
        proposal["status"] = "approved"
        proposal["approved_at"] = timestamp
        proposal["approved_revision"] = updated.get("revision")
        self._schedule_save()
        return {"proposal": self._proposal_public(proposal), "profile_id": profile_id}

    async def async_reject_proposal(self, proposal_id: str, note: str | None = None) -> dict[str, Any]:
        proposal = self._find_proposal(proposal_id)
        if proposal.get("status") != "proposed":
            raise ValueError("This suggestion has already been decided.")
        proposal["status"] = "rejected"
        proposal["rejected_at"] = now_iso()
        proposal["note"] = note
        self._schedule_save()
        return self._proposal_public(proposal)

    # ------------------------------------------------------------------
    # Validation and preview for drafts
    # ------------------------------------------------------------------

    def validate_public(self, config: Any, profile_type: str = PROFILE_TYPE_TABLE) -> dict[str, Any]:
        normalized, issues = analyze_typed_config(config, profile_type)
        result: dict[str, Any] = {
            "valid": normalized is not None,
            "issues": [issue.as_dict() for issue in issues],
        }
        if normalized is not None and profile_type == PROFILE_TYPE_TABLE:
            result["grid_size"] = grid_size(normalized["axes"])
            result["missing_corners"] = missing_corners(normalized["axes"], normalized["cells"])
            result["measurement_plan"] = measurement_plan(normalized["axes"], normalized["cells"])
        return result

    def preview_public(
        self,
        *,
        config: Any = None,
        profile_id: str | None = None,
        profile_type: str = PROFILE_TYPE_TABLE,
    ) -> dict[str, Any]:
        issues: list[Any] = []
        if profile_type != PROFILE_TYPE_TABLE and profile_id is None:
            normalized, issues = analyze_typed_config(config, profile_type)
            return {
                "power_w": None,
                "available": False,
                "reason": "not_applicable",
                "unavailable_axes": [],
                "missing_corners": [],
                "resolved": {},
                "issues": [issue.as_dict() for issue in issues if issue.severity == SEVERITY_WARNING],
            }
        if config is not None:
            normalized, issues = analyze_typed_config(config, profile_type)
            if normalized is None:
                return {
                    "power_w": None,
                    "available": False,
                    "reason": REASON_INVALID_CONFIG,
                    "unavailable_axes": [],
                    "missing_corners": [],
                    "resolved": {},
                    "issues": [issue.as_dict() for issue in issues],
                }
        elif profile_id is not None:
            profile = self._profiles.get(profile_id)
            if profile is None:
                raise KeyError(profile_id)
            if (profile.get("type") or PROFILE_TYPE_TABLE) != PROFILE_TYPE_TABLE:
                return {
                    "power_w": None,
                    "available": False,
                    "reason": "not_applicable",
                    "unavailable_axes": [],
                    "missing_corners": [],
                    "resolved": {},
                    "issues": [],
                }
            normalized = profile["config"]
        else:
            raise ValueError("Either a configuration or a device profile ID is required")

        values = self._values_for_config(normalized)
        result: EvaluationResult = evaluate(
            normalized["axes"],
            normalized["cells"],
            normalized.get("breakdown_axis_id"),
            values,
        )
        output = result.as_dict()
        output["issues"] = [issue.as_dict() for issue in issues if issue.severity == SEVERITY_WARNING]
        return output
