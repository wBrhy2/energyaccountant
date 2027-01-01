"""Automatic evaluation sessions and state-change learning.

Runtime layer. Core analysis lives in ``core/signal_analysis.py``,
``core/evaluation.py`` and ``core/activity.py``.
"""

from __future__ import annotations

import asyncio
import copy
import logging
import math
import time as time_module
from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval

from .core.activity import build_signature, detect_activity, measured_state_power
from .core.categories import category_public
from .core.electrical import available_voltages
from .core.evaluation import (
    PLAN_KIND_GUIDED,
    PLAN_KIND_OBSERVE,
    PLAN_KIND_STEP,
    config_with_cell_suggestions,
    default_power_definition,
    fallback_guided_plan,
    rating_with_suggestions,
    select_plan,
    state_metadata,
    suggest_cells,
    summarize_recording,
)
from .core.profile import now_iso
from .core.rating import rating_public
from .core.signal_analysis import PowerPoint, measure_transition
from .core.units import to_float

_LOGGER = logging.getLogger(__name__)

LEARNING_TICK_SECONDS = 10
BUFFER_SECONDS = 3600
RECENT_CHANGE_SECONDS = 300
PRE_WINDOW_S = 30.0
POST_WINDOW_S = 30.0
SETTLE_S = 3.0
SAMPLE_POLL_S = 1.0
OBSERVE_POLL_S = 2.0
MAX_STATE_READINGS = 20
SESSION_DURATION_DEFAULT_S = 3600.0

_CONTROL_ENTITY_KEYS = (
    "control_entity",
    "compressor_entity",
    "cycle_state_entity",
    "heating_entity",
    "burner_entity",
    "settings_entity",
)
_MISSING_STATES = ("unknown", "unavailable", "")
_OFFISH = ("off", "standby", "idle", "sleep", "power_off", "standby_mode")
_ONISH = ("on", "running", "heating", "charging", "high", "true")
_AUTOMATIC_DOMAINS = ("switch", "input_boolean", "light", "fan", "water_heater", "climate")


class SessionAbort(Exception):
    """Internal signal to stop a session with a reason."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass
class PendingTransition:
    profile_id: str
    event_time: float
    old_value: str
    new_value: str


@dataclass
class EvaluationSession:
    profile_id: str
    plan: dict[str, Any]
    mode: str
    power_source_kind: str
    power_entity: str
    control_entity: str | None
    control_domain: str | None
    started_at: float
    started_at_iso: str
    duration_s: float | None = None
    status: str = "starting"
    samples: list[PowerPoint] = field(default_factory=list)
    phases: list[dict[str, Any]] = field(default_factory=list)
    transitions: list[dict[str, Any]] = field(default_factory=list)
    other_events: list[float] = field(default_factory=list)
    anchor_w: float | None = None
    baseline_total_w: float | None = None
    prompt: dict[str, Any] | None = None
    step_index: int = 0
    confirm_seq: int = 0
    consumed_confirm_seq: int = 0
    stop_requested: bool = False
    abort_reason: str | None = None
    pending_transition_ts: float | None = None
    expecting_change_until: float = 0.0
    initial_state: str | None = None
    initial_attributes: dict[str, Any] = field(default_factory=dict)
    task: asyncio.Task[Any] | None = None
    report: dict[str, Any] | None = None
    error: str | None = None
    restore_error: str | None = None
    missing_power_count: int = 0


def read_power_w(hass: HomeAssistant, entity_id: str | None) -> float | None:
    """Read a power sensor and convert W, kW or MW to watts."""
    if not isinstance(entity_id, str) or not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None:
        return None
    if str(state.state).strip().lower() in _MISSING_STATES:
        return None
    number = to_float(state.state)
    if number is None:
        return None
    unit = str((state.attributes or {}).get("unit_of_measurement") or "W").strip().upper()
    if unit == "W":
        return number
    if unit == "KW":
        return number * 1000.0
    if unit == "MW":
        return number * 1_000_000.0
    return None


def _power_definition(profile: Mapping[str, Any]) -> dict[str, Any]:
    category = category_public(profile.get("category"))
    if category is not None and isinstance(category.get("power"), Mapping):
        return dict(category["power"])
    return default_power_definition()


def _category_entities(profile: Mapping[str, Any]) -> dict[str, Any]:
    category = category_public(profile.get("category"))
    if category is None:
        return {}
    entities = category.get("entities")
    return dict(entities) if isinstance(entities, Mapping) else {}


def _device_power_entity(profile: Mapping[str, Any]) -> str | None:
    entities = _category_entities(profile)
    power = entities.get("power_entity")
    if isinstance(power, str) and power.strip():
        return power.strip()
    profile_type = profile.get("type") or "table"
    config = profile.get("config") or {}
    if profile_type == "external_energy":
        value = config.get("power_entity")
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _axis_entities(profile: Mapping[str, Any]) -> list[str]:
    config = profile.get("config") or {}
    axes = config.get("axes")
    if not isinstance(axes, list):
        return []
    categorical: list[str] = []
    other: list[str] = []
    for axis in axes:
        if not isinstance(axis, Mapping):
            continue
        source = axis.get("source_entity")
        if not isinstance(source, str) or not source.strip():
            continue
        if axis.get("kind") == "categorical":
            categorical.append(source.strip())
        else:
            other.append(source.strip())
    return list(dict.fromkeys(categorical + other))


def _profile_control_entities(profile: Mapping[str, Any]) -> list[str]:
    entities = _category_entities(profile)
    ordered: list[str] = []
    for key in _CONTROL_ENTITY_KEYS:
        value = entities.get(key)
        if isinstance(value, str) and value.strip():
            ordered.append(value.strip())
    ordered.extend(_axis_entities(profile))
    organization = profile.get("organization") or {}
    target = organization.get("target_entity")
    if isinstance(target, str) and target.strip():
        ordered.append(target.strip())
    return list(dict.fromkeys(ordered))


def _is_off_value(value: str | None) -> bool:
    if value is None:
        return True
    text = value.strip().lower()
    return text in _OFFISH or text in ("0", "false")


def _is_on_value(value: str | None) -> bool:
    if value is None:
        return False
    text = value.strip().lower()
    return text in _ONISH or text == "1"


def _state_is_on(value: Any, power_definition: Mapping[str, Any]) -> bool:
    if value is None:
        return False
    meta = state_metadata(power_definition, str(value))
    roles = [str(role).lower() for role in meta.get("roles") or []]
    if "on" in roles:
        return True
    if any(role in ("off", "standby") for role in roles):
        return False
    return _is_on_value(str(value))


def _state_is_off(value: Any, power_definition: Mapping[str, Any]) -> bool:
    if value is None:
        return False
    meta = state_metadata(power_definition, str(value))
    roles = [str(role).lower() for role in meta.get("roles") or []]
    if any(role in ("off", "standby") for role in roles):
        return True
    if "on" in roles:
        return False
    return _is_off_value(str(value))


def _state_matches_prompt(value: str | None, expected: str | None, power_definition: Mapping[str, Any]) -> bool:
    if value is None:
        return False
    if not expected or expected not in ("off", "on"):
        return True
    if expected == "on":
        return _state_is_on(value, power_definition)
    return _state_is_off(value, power_definition)


class LearningManager:
    """Owns power buffers, passive transition learning and evaluation sessions."""

    def __init__(self, manager: Any) -> None:
        self.manager = manager
        self.hass: HomeAssistant = manager.hass
        self.clock: Callable[[], float] = manager.clock
        self._started = False
        self._subscriptions: list[Callable[[], None]] = []
        self._power_unsubs: list[Callable[[], None]] = []
        self._tick_unsub: Callable[[], None] | None = None
        self._buffers: dict[str, deque[PowerPoint]] = {}
        self._recent_changes: deque[tuple[float, str, str | None, str | None, set[str]]] = deque()
        self._pending: list[PendingTransition] = []
        self._sessions: dict[str, EvaluationSession] = {}
        self._last_session_state: dict[str, dict[str, Any]] = {}
        self._primary_controls: dict[str, str | None] = {}
        self._sleep: Callable[[float], Any] = asyncio.sleep

    @property
    def data(self) -> dict[str, Any]:
        learning = getattr(self.manager, "_learning_data", None)
        if not isinstance(learning, dict):
            learning = {}
            self.manager._learning_data = learning
        if not isinstance(learning.get("evaluations"), dict):
            learning["evaluations"] = {}
        if not isinstance(learning.get("transitions"), dict):
            learning["transitions"] = {}
        return learning

    # ------------------------------------------------------------------
    # Lifecycle and subscriptions
    # ------------------------------------------------------------------

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        self._refresh_subscriptions()
        self._sample_power_entities()
        self._tick_unsub = async_track_time_interval(
            self.hass,
            self._async_tick,
            timedelta(seconds=LEARNING_TICK_SECONDS),
        )

    async def async_stop(self) -> None:
        if not self._started:
            return
        self._started = False
        if self._tick_unsub is not None:
            self._tick_unsub()
            self._tick_unsub = None
        for session in list(self._sessions.values()):
            session.stop_requested = True
        tasks = [session.task for session in self._sessions.values() if session.task is not None]
        for task in tasks:
            try:
                await task
            except Exception:  # pragma: no cover - defensive shutdown isolation
                _LOGGER.debug("EnergyAccountant evaluation task ended during shutdown", exc_info=True)
        self._unsubscribe_all()

    def refresh(self) -> None:
        if not self._started:
            return
        self._refresh_subscriptions()
        self._sample_power_entities()

    async def async_forget_profile(self, profile_id: str) -> None:
        session = self._sessions.get(profile_id)
        if session is not None:
            session.stop_requested = True
            if session.task is not None:
                try:
                    await session.task
                except Exception:  # pragma: no cover
                    pass
        self.data["evaluations"].pop(profile_id, None)
        self.data["transitions"].pop(profile_id, None)
        self._last_session_state.pop(profile_id, None)
        self.manager._schedule_save()

    def _unsubscribe_all(self) -> None:
        for unsub in self._subscriptions:
            unsub()
        self._subscriptions = []
        for unsub in self._power_unsubs:
            unsub()
        self._power_unsubs = []

    def _power_entities(self) -> list[str]:
        entities: set[str] = set()
        reference = self.manager._settings.get("reference_power_entity")
        if isinstance(reference, str) and reference:
            entities.add(reference)
        for profile in self.manager._profiles.values():
            if not isinstance(profile, Mapping) or not profile.get("enabled", True):
                continue
            entity = _device_power_entity(profile)
            if entity:
                entities.add(entity)
        return sorted(entities)

    def _refresh_subscriptions(self) -> None:
        self._unsubscribe_all()
        self._primary_controls = {}
        state_entity_profiles: dict[str, set[str]] = {}
        for profile_id, profile in self.manager._profiles.items():
            if not isinstance(profile, Mapping) or not profile.get("enabled", True):
                continue
            entities = _profile_control_entities(profile)
            self._primary_controls[profile_id] = entities[0] if entities else None
            for entity in entities:
                state_entity_profiles.setdefault(entity, set()).add(profile_id)

        power_entities = self._power_entities()
        if power_entities:

            @callback
            def _on_power_change(event: Event) -> None:
                entity_id = event.data.get("entity_id")
                if not isinstance(entity_id, str):
                    return
                watts = read_power_w(self.hass, entity_id)
                self._append_power_sample(entity_id, self.clock(), watts)

            self._power_unsubs.append(
                async_track_state_change_event(self.hass, power_entities, _on_power_change)
            )

        if state_entity_profiles:

            @callback
            def _on_state_change(event: Event) -> None:
                entity_id = event.data.get("entity_id")
                if not isinstance(entity_id, str):
                    return
                self._record_state_change(
                    entity_id,
                    event.data.get("old_state"),
                    event.data.get("new_state"),
                    state_entity_profiles.get(entity_id, set()),
                )

            self._subscriptions.append(
                async_track_state_change_event(
                    self.hass,
                    sorted(state_entity_profiles),
                    _on_state_change,
                )
            )

    # ------------------------------------------------------------------
    # Power buffers and periodic learning
    # ------------------------------------------------------------------

    def _append_power_sample(self, entity_id: str, timestamp: float, watts: float | None) -> None:
        buffer = self._buffers.setdefault(entity_id, deque())
        if buffer and abs(buffer[-1].timestamp - timestamp) < 1e-9:
            buffer[-1] = PowerPoint(timestamp, watts)
        else:
            buffer.append(PowerPoint(timestamp, watts))
        cutoff = timestamp - BUFFER_SECONDS
        while buffer and buffer[0].timestamp < cutoff:
            buffer.popleft()

    def _sample_power_entities(self) -> None:
        now = self.clock()
        for entity_id in self._power_entities():
            self._append_power_sample(entity_id, now, read_power_w(self.hass, entity_id))

    async def _async_tick(self, _now: Any = None) -> None:
        self._sample_power_entities()
        self._process_pending_transitions()
        cutoff = self.clock() - RECENT_CHANGE_SECONDS
        while self._recent_changes and self._recent_changes[0][0] < cutoff:
            self._recent_changes.popleft()

    def _resolve_power_source(self, profile: Mapping[str, Any]) -> tuple[str | None, str | None]:
        device = _device_power_entity(profile)
        if device:
            return "device_power", device
        reference = self.manager._settings.get("reference_power_entity")
        if isinstance(reference, str) and reference:
            return "whole_home", reference
        return None, None

    def _anchor_off_w(self, profile: Mapping[str, Any], power_definition: Mapping[str, Any]) -> float | None:
        value = measured_state_power(profile, power_definition, role="off")
        if value is None:
            value = measured_state_power(profile, power_definition, role="standby")
        return value

    # ------------------------------------------------------------------
    # State changes and passive learning
    # ------------------------------------------------------------------

    def _control_value(self, profile: Mapping[str, Any], state: State | None) -> str | None:
        if state is None:
            return None
        raw: Any = state.state
        primary = self._primary_controls.get(str(profile.get("id")))
        config = profile.get("config") or {}
        for axis in config.get("axes") or []:
            if not isinstance(axis, Mapping):
                continue
            if axis.get("source_entity") == primary and axis.get("attribute"):
                attributes = state.attributes or {}
                raw = attributes.get(str(axis.get("attribute")))
                break
        if raw is None:
            return None
        text = str(raw).strip()
        if text.lower() in _MISSING_STATES:
            return None
        return text

    def _record_state_change(
        self,
        entity_id: str,
        old_state: State | None,
        new_state: State | None,
        profile_ids: set[str],
    ) -> None:
        now = self.clock()
        old_text = None if old_state is None else str(old_state.state)
        new_text = None if new_state is None else str(new_state.state)
        self._recent_changes.append((now, entity_id, old_text, new_text, set(profile_ids)))

        active_sessions = list(self._sessions.values())
        for session in active_sessions:
            profile = self.manager._profiles.get(session.profile_id) or {}
            if session.profile_id not in profile_ids:
                if session.power_source_kind == "whole_home":
                    session.other_events.append(now)
                continue
            if entity_id != session.control_entity:
                continue
            if session.mode == "guided":
                session.pending_transition_ts = now
                if session.prompt is not None:
                    value = self._control_value(profile, new_state)
                    expected = session.prompt.get("state")
                    session.prompt["state_detected"] = _state_matches_prompt(
                        value,
                        expected,
                        _power_definition(profile),
                    )
                    session.prompt["detected_state"] = value
                continue
            if session.mode == "automatic":
                if now <= session.expecting_change_until:
                    continue
                session.abort_reason = "manual_change"
                continue

        for profile_id in profile_ids:
            if any(session.profile_id == profile_id for session in active_sessions):
                continue
            profile = self.manager._profiles.get(profile_id)
            if not isinstance(profile, Mapping) or not profile.get("enabled", True):
                continue
            if self._primary_controls.get(profile_id) != entity_id:
                continue
            old_value = self._control_value(profile, old_state)
            new_value = self._control_value(profile, new_state)
            if old_value is None or new_value is None or old_value == new_value:
                continue
            self._pending.append(
                PendingTransition(
                    profile_id=profile_id,
                    event_time=now,
                    old_value=old_value,
                    new_value=new_value,
                )
            )

    def _process_pending_transitions(self) -> None:
        if not self._pending:
            return
        now = self.clock()
        remaining: list[PendingTransition] = []
        changed = False
        for item in self._pending:
            if now < item.event_time + SETTLE_S + POST_WINDOW_S:
                if now - item.event_time <= 600.0:
                    remaining.append(item)
                continue
            if self._measure_pending(item):
                changed = True
        self._pending = remaining
        if changed:
            self.manager._schedule_save()

    def _measure_pending(self, item: PendingTransition) -> bool:
        profile = self.manager._profiles.get(item.profile_id)
        if not isinstance(profile, Mapping) or not profile.get("enabled", True):
            return False
        kind, power_entity = self._resolve_power_source(profile)
        if kind is None or power_entity is None:
            return False
        buffer = self._buffers.get(power_entity)
        if not buffer:
            return False
        start = item.event_time - PRE_WINDOW_S
        end = item.event_time + SETTLE_S + POST_WINDOW_S
        other_events = [
            timestamp
            for timestamp, _entity, _old, _new, pids in self._recent_changes
            if start <= timestamp <= end
            and any(pid != item.profile_id for pid in pids)
            and abs(timestamp - item.event_time) > 1.0
        ]
        measurement = measure_transition(
            list(buffer),
            item.event_time,
            pre_window_s=PRE_WINDOW_S,
            post_window_s=POST_WINDOW_S,
            settle_s=SETTLE_S,
            concurrent_events=other_events,
        )
        if not measurement.usable or measurement.delta_w is None:
            return False
        power_definition = _power_definition(profile)
        old_meta = state_metadata(power_definition, item.old_value)
        new_meta = state_metadata(power_definition, item.new_value)
        if kind == "device_power":
            if measurement.pre_w is not None:
                self._add_transition_reading(profile, old_meta, measurement.pre_w, kind, False)
            if measurement.post_w is not None:
                self._add_transition_reading(profile, new_meta, measurement.post_w, kind, False)
            return True

        old_roles = [str(role).lower() for role in old_meta.get("roles") or []]
        new_roles = [str(role).lower() for role in new_meta.get("roles") or []]
        old_off = any(role in ("off", "standby") for role in old_roles)
        new_off = any(role in ("off", "standby") for role in new_roles)
        old_on = "on" in old_roles
        new_on = "on" in new_roles
        measured_off = self._anchor_off_w(profile, power_definition)
        assumed = measured_off is None
        if measured_off is None:
            off_state = state_metadata(power_definition, "off")
            typical = None
            state_lookup = {str(state.get("id")): state for state in power_definition.get("states") or []}
            matched = state_lookup.get(str(off_state.get("id")))
            if matched is not None:
                typical = matched.get("typical_w")
            measured_off = float(typical) if isinstance(typical, (int, float)) else 0.0
        anchor = float(measured_off)
        delta = measurement.delta_w
        if new_on and old_off:
            if delta <= 5.0:
                return False
            self._add_transition_reading(profile, new_meta, anchor + delta, kind, assumed)
            self._add_transition_reading(profile, old_meta, anchor, kind, assumed)
            return True
        if new_off and old_on:
            if delta >= -5.0:
                return False
            self._add_transition_reading(profile, old_meta, anchor - delta, kind, assumed)
            self._add_transition_reading(profile, new_meta, anchor, kind, assumed)
            return True
        return False

    def _add_transition_reading(
        self,
        profile: Mapping[str, Any],
        meta: Mapping[str, Any],
        watts: float,
        source: str,
        assumed_off_baseline: bool,
    ) -> None:
        profile_id = profile.get("id")
        if not isinstance(profile_id, str) or not profile_id:
            return
        if not math.isfinite(watts) or watts < 0:
            return
        transitions = self.data["transitions"]
        record = transitions.setdefault(profile_id, {"states": {}, "updated_at": now_iso()})
        states = record.setdefault("states", {})
        state_id = str(meta.get("id") or "unknown")
        entry = states.setdefault(
            state_id,
            {
                "id": state_id,
                "label": meta.get("label") or state_id,
                "roles": list(meta.get("roles") or []),
                "axis_levels": list(meta.get("levels") or []),
                "readings": [],
            },
        )
        entry["label"] = meta.get("label") or entry.get("label") or state_id
        entry["roles"] = list(meta.get("roles") or entry.get("roles") or [])
        entry["axis_levels"] = list(meta.get("levels") or entry.get("axis_levels") or [])
        readings = list(entry.get("readings") or [])
        readings.append(round(float(watts), 3))
        entry["readings"] = readings[-MAX_STATE_READINGS:]
        values = sorted(float(value) for value in entry["readings"])
        median = values[len(values) // 2] if len(values) % 2 else (values[len(values) // 2 - 1] + values[len(values) // 2]) / 2.0
        entry["watts"] = round(median, 3)
        entry["samples"] = len(entry["readings"])
        spread = values[-1] - values[0]
        if entry["samples"] >= 3 and spread <= max(5.0, median * 0.15):
            confidence = "high"
        elif entry["samples"] >= 2 and spread <= max(10.0, median * 0.3):
            confidence = "medium"
        else:
            confidence = "low"
        entry["confidence"] = confidence
        entry["source"] = source
        entry["whole_home"] = source == "whole_home"
        entry["assumed_off_baseline"] = bool(assumed_off_baseline)
        entry["updated_at"] = now_iso()
        record["updated_at"] = now_iso()

    # ------------------------------------------------------------------
    # Evaluation sessions
    # ------------------------------------------------------------------

    def _build_plan_and_mode(
        self,
        profile: Mapping[str, Any],
        plan_id: str | None,
        power_definition: Mapping[str, Any],
    ) -> tuple[dict[str, Any], str, str | None]:
        requested = select_plan(power_definition, plan_id)
        control_entity = self._primary_controls.get(str(profile.get("id")))
        domain = control_entity.split(".", 1)[0] if isinstance(control_entity, str) and "." in control_entity else None
        kind = str(requested.get("kind") or PLAN_KIND_OBSERVE)
        if kind == PLAN_KIND_OBSERVE:
            return requested, "observe", control_entity
        if kind == PLAN_KIND_GUIDED:
            return requested, "guided", control_entity
        if kind == PLAN_KIND_STEP:
            automated = bool(requested.get("automated")) and control_entity is not None and domain in _AUTOMATIC_DOMAINS
            if requested.get("levels") is not None:
                level_domain = requested.get("level_domain")
                if level_domain == "light":
                    automated = automated and domain == "light"
                elif level_domain == "fan":
                    automated = automated and domain == "fan"
                else:
                    automated = automated and domain in ("light", "fan")
                if domain == "switch" or domain == "input_boolean":
                    levels = requested.get("levels") or []
                    automated = automated or (levels == [0, 100])
            if automated:
                return requested, "automatic", control_entity
            fallback = fallback_guided_plan(power_definition, requested)
            fallback["fallback_from"] = requested.get("id")
            return fallback, "guided", control_entity
        return fallback_guided_plan(power_definition, requested), "guided", control_entity

    async def async_start_evaluation(
        self,
        profile_id: str,
        *,
        plan_id: str | None = None,
        duration_s: float | None = None,
    ) -> dict[str, Any]:
        profile = self.manager._profiles.get(profile_id)
        if not isinstance(profile, Mapping):
            raise KeyError(profile_id)
        if not profile.get("enabled", True):
            raise ValueError("Enable this device before evaluating it.")
        existing = self._sessions.get(profile_id)
        if existing is not None:
            raise ValueError("An evaluation is already running for this device.")
        power_definition = _power_definition(profile)
        plan, mode, control_entity = self._build_plan_and_mode(profile, plan_id, power_definition)
        power_kind, power_entity = self._resolve_power_source(profile)
        if power_kind is None or power_entity is None:
            raise ValueError("Set a device power sensor or a whole-home power sensor before evaluating.")
        if read_power_w(self.hass, power_entity) is None:
            raise ValueError("The selected power sensor is unavailable.")
        domain = control_entity.split(".", 1)[0] if isinstance(control_entity, str) and "." in control_entity else None
        initial_state = None
        initial_attributes: dict[str, Any] = {}
        if control_entity and mode == "automatic":
            state_obj = self.hass.states.get(control_entity)
            if state_obj is None:
                raise ValueError("The device control entity is unavailable.")
            initial_state = str(state_obj.state)
            initial_attributes = dict(state_obj.attributes or {})
        anchor_w = self._anchor_off_w(profile, power_definition) if power_kind == "whole_home" else None
        session = EvaluationSession(
            profile_id=profile_id,
            plan=plan,
            mode=mode,
            power_source_kind=power_kind,
            power_entity=power_entity,
            control_entity=control_entity,
            control_domain=domain,
            started_at=self.clock(),
            started_at_iso=now_iso(),
            duration_s=duration_s,
            initial_state=initial_state,
            initial_attributes=initial_attributes,
            anchor_w=anchor_w,
        )
        self._sessions[profile_id] = session
        session.task = asyncio.create_task(self._run_session(session))
        return self._session_public(session)

    def _session_public(self, session: EvaluationSession) -> dict[str, Any]:
        now = self.clock()
        latest = session.samples[-1].watts if session.samples else None
        return {
            "profile_id": session.profile_id,
            "status": session.status,
            "mode": session.mode,
            "plan": copy.deepcopy(session.plan),
            "power_source": {"kind": session.power_source_kind, "entity": session.power_entity},
            "control_entity": session.control_entity,
            "started_at": session.started_at,
            "started_at_iso": session.started_at_iso,
            "elapsed_s": max(0.0, now - session.started_at),
            "sample_count": len(session.samples),
            "latest_power_w": latest,
            "prompt": copy.deepcopy(session.prompt) if session.prompt else None,
            "error": session.error,
            "abort_reason": session.abort_reason,
            "report": copy.deepcopy(session.report) if session.report else None,
        }

    def get_evaluation(self, profile_id: str) -> dict[str, Any]:
        session = self._sessions.get(profile_id)
        if session is not None:
            return {"active": self._session_public(session), "report": self.data["evaluations"].get(profile_id)}
        return {
            "active": None,
            "report": self.data["evaluations"].get(profile_id),
            "last_state": self._last_session_state.get(profile_id),
        }

    def confirm_evaluation(self, profile_id: str) -> dict[str, Any]:
        session = self._sessions.get(profile_id)
        if session is None or session.mode != "guided" or session.prompt is None:
            raise ValueError("This evaluation is not waiting for confirmation.")
        session.confirm_seq += 1
        session.prompt["confirmed"] = True
        return self._session_public(session)

    async def async_stop_evaluation(self, profile_id: str) -> dict[str, Any]:
        session = self._sessions.get(profile_id)
        if session is None:
            raise KeyError(profile_id)
        session.stop_requested = True
        if session.task is not None:
            try:
                await session.task
            except Exception:  # pragma: no cover - defensive
                _LOGGER.debug("EnergyAccountant evaluation stop ended task", exc_info=True)
        return self.get_evaluation(profile_id)

    async def _run_session(self, session: EvaluationSession) -> None:
        status = "completed"
        try:
            session.status = "running"
            if session.mode == "observe":
                await self._run_observe(session)
            elif session.mode == "guided":
                await self._run_guided(session)
            else:
                await self._run_automatic(session)
        except SessionAbort as exc:
            session.error = exc.reason
            status = "stopped" if exc.reason == "stopped" else "failed"
        except asyncio.CancelledError:
            session.error = "cancelled"
            status = "stopped"
            raise
        except Exception as exc:  # pragma: no cover - defensive catch
            _LOGGER.exception("EnergyAccountant evaluation failed for %s", session.profile_id)
            session.error = str(exc)
            status = "failed"
        finally:
            session.status = status
            if session.mode == "automatic":
                await self._restore_device(session)
            try:
                self._finalize_session(session)
            except Exception:  # pragma: no cover - defensive
                _LOGGER.exception("EnergyAccountant evaluation report failed for %s", session.profile_id)

    def _check_session(self, session: EvaluationSession) -> None:
        if session.stop_requested:
            raise SessionAbort("stopped")
        if session.abort_reason:
            raise SessionAbort(session.abort_reason)
        if session.missing_power_count >= 3:
            raise SessionAbort("missing_power")

    def _session_sample(self, session: EvaluationSession) -> None:
        timestamp = self.clock()
        watts = read_power_w(self.hass, session.power_entity)
        session.samples.append(PowerPoint(timestamp, watts))
        self._append_power_sample(session.power_entity, timestamp, watts)
        if watts is None:
            session.missing_power_count += 1
        else:
            session.missing_power_count = 0

    async def _sleep_for(self, seconds: float) -> None:
        if seconds <= 0:
            await self._sleep(0)
            return
        await self._sleep(seconds)

    async def _wait(self, session: EvaluationSession, seconds: float, *, poll: float = SAMPLE_POLL_S) -> None:
        end = self.clock() + max(0.0, seconds)
        while True:
            self._check_session(session)
            self._session_sample(session)
            remaining = end - self.clock()
            if remaining <= 0:
                break
            await self._sleep_for(min(poll, remaining))
        self._check_session(session)
        self._session_sample(session)

    async def _record_phase(
        self,
        session: EvaluationSession,
        phase_id: str,
        label: str,
        state_id: str | None,
        duration_s: float,
        *,
        observe_stages: bool = False,
        poll: float = SAMPLE_POLL_S,
    ) -> None:
        start = self.clock()
        end = start + max(0.0, duration_s)
        try:
            while True:
                self._check_session(session)
                self._session_sample(session)
                remaining = end - self.clock()
                if remaining <= 0:
                    break
                await self._sleep_for(min(poll, remaining))
            self._session_sample(session)
        except SessionAbort:
            actual_end = self.clock()
            self._append_phase(
                session,
                phase_id,
                label,
                state_id,
                start,
                actual_end,
                observe_stages=observe_stages,
            )
            raise
        actual_end = end
        self._append_phase(
            session,
            phase_id,
            label,
            state_id,
            start,
            actual_end,
            observe_stages=observe_stages,
        )

    def _append_phase(
        self,
        session: EvaluationSession,
        phase_id: str,
        label: str,
        state_id: str | None,
        start: float,
        end: float,
        *,
        observe_stages: bool,
    ) -> None:
        session.phases.append(
            {
                "id": phase_id,
                "label": label,
                "state_id": state_id or phase_id,
                "start": start,
                "end": end,
                "observe_stages": observe_stages,
            }
        )

    async def _run_observe(self, session: EvaluationSession) -> None:
        session.status = "running"
        duration = session.duration_s
        if duration is None:
            duration = float(session.plan.get("duration_s") or SESSION_DURATION_DEFAULT_S)
        await self._wait(session, duration, poll=OBSERVE_POLL_S)

    async def _run_guided(self, session: EvaluationSession) -> None:
        steps = session.plan.get("steps")
        if not isinstance(steps, list) or not steps:
            steps = [
                {
                    "id": "off",
                    "label": "Off",
                    "prompt": "Turn the device off.",
                    "state": "off",
                    "record_s": 15,
                },
                {
                    "id": "on",
                    "label": "On",
                    "prompt": "Turn the device on.",
                    "state": "on",
                    "record_s": 30,
                },
            ]
        settle = float(session.plan.get("settle_s") or 2.0)
        for index, raw_step in enumerate(steps):
            step = dict(raw_step) if isinstance(raw_step, Mapping) else {}
            step_id = str(step.get("id") or f"step_{index + 1}")
            label = str(step.get("label") or step_id)
            prompt_text = str(step.get("prompt") or f"Change the device to {label}.")
            expected = step.get("state")
            session.step_index = index
            session.pending_transition_ts = None
            session.prompt = {
                "step_index": index,
                "id": step_id,
                "label": label,
                "prompt": prompt_text,
                "state": expected,
                "record_s": step.get("record_s"),
                "state_detected": False,
                "detected_state": None,
                "confirmed": False,
                "observe_stages": bool(step.get("observe_stages")),
            }
            session.status = "waiting"
            while session.confirm_seq <= session.consumed_confirm_seq:
                self._check_session(session)
                self._session_sample(session)
                await self._sleep_for(SAMPLE_POLL_S)
            session.consumed_confirm_seq = session.confirm_seq
            confirmed_prompt = session.prompt
            session.prompt = None
            session.status = "recording"
            confirm_ts = session.pending_transition_ts or self.clock()
            transition_state = str(expected or step_id)
            session.transitions.append(
                {
                    "timestamp": confirm_ts,
                    "state_id": transition_state,
                    "settle_s": settle,
                }
            )
            await self._wait(session, settle)
            record_s = float(step.get("record_s") or 30.0)
            await self._record_phase(
                session,
                step_id,
                label,
                transition_state,
                record_s,
                observe_stages=bool(confirmed_prompt.get("observe_stages")),
                poll=OBSERVE_POLL_S if confirmed_prompt.get("observe_stages") else SAMPLE_POLL_S,
            )
            session.pending_transition_ts = None

    def _transition_expecting_until(self, session: EvaluationSession) -> float:
        settle = float(session.plan.get("settle_s") or SETTLE_S)
        return self.clock() + max(5.0, settle + 2.0)

    async def _call_service(
        self,
        domain: str,
        service: str,
        entity_id: str,
        data: Mapping[str, Any] | None = None,
    ) -> None:
        payload: dict[str, Any] = {"entity_id": entity_id}
        if data:
            payload.update(data)
        await self.hass.services.async_call(domain, service, payload, blocking=True)

    async def _binary_action(self, session: EvaluationSession, turn_on: bool) -> float:
        assert session.control_entity is not None and session.control_domain is not None
        session.expecting_change_until = self._transition_expecting_until(session)
        await self._call_service(
            session.control_domain,
            "turn_on" if turn_on else "turn_off",
            session.control_entity,
        )
        timestamp = self.clock()
        session.expecting_change_until = max(session.expecting_change_until, self._transition_expecting_until(session))
        return timestamp

    async def _apply_level(self, session: EvaluationSession, level: Any) -> float:
        assert session.control_entity is not None and session.control_domain is not None
        number = to_float(level)
        if number is None:
            raise ValueError("Invalid test level")
        session.expecting_change_until = self._transition_expecting_until(session)
        if session.control_domain == "light":
            if number <= 0:
                await self._call_service("light", "turn_off", session.control_entity)
            else:
                await self._call_service(
                    "light",
                    "turn_on",
                    session.control_entity,
                    {"brightness_pct": int(round(number))},
                )
        elif session.control_domain == "fan":
            if number <= 0:
                await self._call_service("fan", "turn_off", session.control_entity)
            else:
                await self._call_service(
                    "fan",
                    "set_percentage",
                    session.control_entity,
                    {"percentage": int(round(number))},
                )
        else:
            await self._call_service(
                session.control_domain,
                "turn_on" if number > 0 else "turn_off",
                session.control_entity,
            )
        timestamp = self.clock()
        session.expecting_change_until = max(session.expecting_change_until, self._transition_expecting_until(session))
        return timestamp

    def _state_for_level(
        self,
        power_definition: Mapping[str, Any],
        level: Any,
    ) -> dict[str, Any]:
        number = to_float(level)
        for raw_state in power_definition.get("states") or []:
            if not isinstance(raw_state, Mapping):
                continue
            for candidate in raw_state.get("levels") or []:
                candidate_number = to_float(candidate)
                if candidate_number is not None and number is not None and abs(candidate_number - number) < 1e-9:
                    return dict(raw_state)
        return {"id": f"level_{level}", "label": f"{level}%", "roles": [], "levels": []}

    async def _run_automatic(self, session: EvaluationSession) -> None:
        session.status = "running"
        plan = session.plan
        profile = self.manager._profiles.get(session.profile_id) or {}
        power_definition = _power_definition(profile)
        settle = float(plan.get("settle_s") or SETTLE_S)
        record_s = max(0.5, float(plan.get("record_s") or 20.0))
        if plan.get("levels") is not None:
            levels = list(plan.get("levels") or [])
            for raw_level in levels:
                action_ts = await self._apply_level(session, raw_level)
                state = self._state_for_level(power_definition, raw_level)
                state_id = str(state.get("id") or f"level_{raw_level}")
                label = str(state.get("label") or state_id)
                session.transitions.append(
                    {
                        "timestamp": action_ts,
                        "state_id": state_id,
                        "settle_s": settle,
                    }
                )
                await self._wait(session, settle)
                await self._record_phase(session, state_id, label, state_id, record_s)
            return

        repeats = max(1, int(plan.get("repeats") or 1))
        min_off = float(plan.get("min_off_s") or 0.0)
        max_on = float(plan.get("max_on_s") or record_s)
        cooldown = float(plan.get("cooldown_s") or 0.0)
        on_duration = max(0.5, min(record_s, max_on))
        initial_on = _state_is_on(session.initial_state, power_definition)
        last_off_at: float | None = None

        # Start from the off state and record its baseline.
        off_ts = await self._binary_action(session, False)
        last_off_at = off_ts
        session.transitions.append(
            {"timestamp": off_ts, "state_id": "off", "settle_s": settle}
        )
        await self._wait(session, settle)
        await self._record_phase(session, "off", "Off", "off", record_s)

        for _index in range(repeats):
            if last_off_at is not None:
                elapsed_since_off = self.clock() - last_off_at
                if elapsed_since_off < min_off:
                    await self._wait(session, min_off - elapsed_since_off)
            on_ts = await self._binary_action(session, True)
            session.transitions.append(
                {"timestamp": on_ts, "state_id": "on", "settle_s": settle}
            )
            await self._wait(session, settle)
            await self._record_phase(session, "on", "On", "on", on_duration)
            off_ts = await self._binary_action(session, False)
            last_off_at = off_ts
            session.transitions.append(
                {"timestamp": off_ts, "state_id": "off", "settle_s": settle}
            )
            await self._wait(session, settle)
            await self._record_phase(session, "off", "Off", "off", record_s)

        if initial_on and last_off_at is not None:
            wait_s = max(min_off, cooldown) - max(0.0, self.clock() - last_off_at)
            if wait_s > 0:
                await self._wait(session, wait_s)
            await self._binary_action(session, True)

    async def _restore_device(self, session: EvaluationSession) -> None:
        if not session.control_entity or not session.control_domain:
            return
        entity_id = session.control_entity
        domain = session.control_domain
        initial_state = session.initial_state
        if initial_state is None:
            return
        try:
            if domain == "light":
                if initial_state == "off":
                    await self._call_service("light", "turn_off", entity_id)
                else:
                    data: dict[str, Any] = {}
                    brightness = session.initial_attributes.get("brightness")
                    if brightness is not None:
                        data["brightness"] = brightness
                    await self._call_service("light", "turn_on", entity_id, data)
            elif domain == "fan":
                if initial_state == "off":
                    await self._call_service("fan", "turn_off", entity_id)
                else:
                    percentage = session.initial_attributes.get("percentage")
                    if percentage is not None:
                        await self._call_service(
                            "fan",
                            "set_percentage",
                            entity_id,
                            {"percentage": percentage},
                        )
                    else:
                        await self._call_service("fan", "turn_on", entity_id)
            elif domain == "water_heater":
                if initial_state == "off":
                    await self._call_service("water_heater", "turn_off", entity_id)
                elif initial_state == "on":
                    await self._call_service("water_heater", "turn_on", entity_id)
                else:
                    await self._call_service(
                        "water_heater",
                        "set_operation_mode",
                        entity_id,
                        {"operation_mode": initial_state},
                    )
            elif domain == "climate":
                if initial_state in ("off", "on"):
                    await self._call_service(
                        "climate",
                        "turn_on" if initial_state == "on" else "turn_off",
                        entity_id,
                    )
                else:
                    await self._call_service(
                        "climate",
                        "set_hvac_mode",
                        entity_id,
                        {"hvac_mode": initial_state},
                    )
            elif domain in _AUTOMATIC_DOMAINS:
                if initial_state == "on":
                    await self._call_service(domain, "turn_on", entity_id)
                elif initial_state == "off":
                    await self._call_service(domain, "turn_off", entity_id)
        except Exception as exc:  # pragma: no cover - defensive
            session.restore_error = str(exc)
            _LOGGER.debug("EnergyAccountant could not restore %s", entity_id, exc_info=True)

    def _finalize_session(self, session: EvaluationSession) -> None:
        profile = self.manager._profiles.get(session.profile_id) or {}
        power_definition = _power_definition(profile)
        finished = self.clock()
        report = summarize_recording(
            plan=session.plan,
            samples=session.samples,
            profile=profile,
            power_definition=power_definition,
            phases=session.phases,
            transitions=session.transitions,
            other_events=session.other_events if session.power_source_kind == "whole_home" else [],
            started_at=session.started_at,
            finished_at=finished,
            power_source_kind=session.power_source_kind,
            anchor_w=session.anchor_w,
            baseline_total_w=session.baseline_total_w,
        )
        report.update(
            {
                "profile_id": session.profile_id,
                "profile_name": profile.get("name"),
                "status": session.status,
                "mode": session.mode,
                "plan_id": session.plan.get("id"),
                "requested_plan_id": session.plan.get("fallback_from"),
                "started_at": session.started_at,
                "finished_at": finished,
                "started_at_iso": session.started_at_iso,
                "finished_at_iso": now_iso(),
                "power_source": {
                    "kind": session.power_source_kind,
                    "entity": session.power_entity,
                },
                "error": session.error,
                "restore_error": session.restore_error,
                "measurement_basis": "whole_home_relative"
                if session.power_source_kind == "whole_home"
                else "device_power",
            }
        )
        session.report = report
        self.data["evaluations"][session.profile_id] = report
        self._last_session_state[session.profile_id] = {
            "status": session.status,
            "mode": session.mode,
            "finished_at": finished,
            "finished_at_iso": report["finished_at_iso"],
            "error": session.error,
        }
        if self._sessions.get(session.profile_id) is session:
            self._sessions.pop(session.profile_id, None)
        self.manager._schedule_save()

    # ------------------------------------------------------------------
    # Apply suggestions and activity detection
    # ------------------------------------------------------------------

    async def async_apply_evaluation(
        self,
        profile_id: str,
        *,
        apply_cells: bool = True,
        apply_rating: bool = False,
        replace_cells: bool = False,
    ) -> dict[str, Any]:
        report = self.data["evaluations"].get(profile_id)
        if not isinstance(report, Mapping):
            raise ValueError("No evaluation report exists for this device.")
        profile = self.manager.get_profile(profile_id)
        if profile is None:
            raise KeyError(profile_id)
        kwargs: dict[str, Any] = {}
        if apply_cells and (profile.get("type") or "table") == "table" and report.get("suggested_cells"):
            config = config_with_cell_suggestions(
                profile.get("config") or {},
                report,
                replace=replace_cells,
            )
            if config != profile.get("config"):
                kwargs["config"] = config
        if apply_rating and report.get("suggested_rating"):
            rating = rating_with_suggestions(
                profile.get("rating"),
                report,
                available_voltages=available_voltages(self.manager._settings),
            )
            if rating is not None and rating != rating_public(profile.get("rating")):
                kwargs["rating"] = rating
        if not kwargs:
            raise ValueError("This report has no suggestions to apply.")
        updated: dict[str, Any] = await self.manager.async_update_profile(profile_id, **kwargs)
        return updated

    async def async_apply_learning(
        self,
        profile_id: str,
        state_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        profile = self.manager.get_profile(profile_id)
        if profile is None:
            raise KeyError(profile_id)
        transitions = self.data["transitions"].get(profile_id)
        if not isinstance(transitions, Mapping):
            raise ValueError("No learned readings exist for this device.")
        states: list[dict[str, Any]] = []
        selected = set(state_ids) if state_ids else None
        for state_id, raw in (transitions.get("states") or {}).items():
            if selected is not None and str(state_id) not in selected:
                continue
            if not isinstance(raw, Mapping):
                continue
            readings = list(raw.get("readings") or [])
            if not readings:
                continue
            states.append(
                {
                    "id": state_id,
                    "label": raw.get("label"),
                    "roles": list(raw.get("roles") or []),
                    "axis_levels": list(raw.get("axis_levels") or []),
                    "watts": raw.get("watts"),
                    "readings": readings,
                    "usable": True,
                    "confidence": raw.get("confidence") or "low",
                }
            )
        suggested = suggest_cells(profile, states)
        if not suggested:
            raise ValueError("No learned readings match this device's table.")
        config = config_with_cell_suggestions(
            profile.get("config") or {},
            {"suggested_cells": suggested},
        )
        updated: dict[str, Any] = await self.manager.async_update_profile(profile_id, config=config)
        return updated

    def learning_snapshot(self) -> dict[str, Any]:
        return copy.deepcopy(self.data)

    def list_detected_activity(self, profile_id: str | None = None) -> dict[str, Any]:
        reference = self.manager._settings.get("reference_power_entity")
        if not isinstance(reference, str) or not reference:
            return {"detections": [], "reason": "no_reference_power", "power_entity": None, "samples": 0}
        buffer = list(self._buffers.get(reference, deque()))
        if len(buffer) < 2:
            return {"detections": [], "reason": "not_enough_power_samples", "power_entity": reference, "samples": len(buffer)}
        now = self.clock()
        window_start = now - 1800.0
        samples = [sample for sample in buffer if sample.timestamp >= window_start]
        if len(samples) < 2:
            samples = buffer[-2:]
        signatures = []
        for _item_id, profile in self.manager._profiles.items():
            if not isinstance(profile, Mapping) or not profile.get("enabled", True):
                continue
            definition = _power_definition(profile)
            signature = build_signature(profile, definition)
            if signature is not None:
                signatures.append(signature)
        started_at = samples[0].timestamp
        finished_at = samples[-1].timestamp
        detections = detect_activity(
            samples,
            signatures,
            started_at=started_at,
            finished_at=finished_at,
        )
        if profile_id:
            detections = [item for item in detections if item.get("profile_id") == profile_id]
        real_now = time_module.time()
        mono_now = self.clock()
        for detection in detections:
            for key in ("timestamp", "start", "end"):
                value = detection.get(key)
                if isinstance(value, (int, float)) and math.isfinite(float(value)):
                    wall = real_now - (mono_now - float(value))
                    detection[f"{key}_iso"] = datetime.fromtimestamp(wall, UTC).isoformat()
        return {
            "detections": detections,
            "reason": None,
            "power_entity": reference,
            "samples": len(samples),
            "window_start": started_at,
            "window_end": finished_at,
        }
