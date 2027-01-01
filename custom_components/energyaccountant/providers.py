"""Adapters for external estimator providers.

EnergyAccountant only knows the versioned provider contract exposed through
``hass.data["thermalaccountant"]["electrical_estimator"]``. It never imports
ThermalAccountant modules or touches its coordinator internals.
"""

from __future__ import annotations

import copy
import logging
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant

from .core.units import to_float

_LOGGER = logging.getLogger(__name__)

THERMALACCOUNTANT_DOMAIN = "thermalaccountant"
SUPPORTED_CONTRACT_VERSION = 1


@dataclass(frozen=True)
class ProviderSource:
    source_id: str
    kind: str | None = None
    label: str | None = None
    power_w: float | None = None
    mode: str | None = None
    confidence: str | None = None
    missing_inputs: tuple[str, ...] = ()
    model_version: str | None = None
    contract_version: int | None = None
    delivered_w: float | None = None
    areas: tuple[str, ...] = ()
    devices: tuple[str, ...] = ()
    available: bool = False
    reason: str | None = None
    context: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "kind": self.kind,
            "label": self.label,
            "power_w": self.power_w,
            "mode": self.mode,
            "confidence": self.confidence,
            "missing_inputs": list(self.missing_inputs),
            "model_version": self.model_version,
            "contract_version": self.contract_version,
            "delivered_w": self.delivered_w,
            "areas": list(self.areas),
            "devices": list(self.devices),
            "available": self.available,
            "reason": self.reason,
            "context": dict(self.context),
        }


@dataclass(frozen=True)
class ProviderSnapshot:
    domain: str
    available: bool
    reason: str | None
    error: str | None
    contract_version: int | None
    model_version: str | None
    supported_contract_version: int
    calibration_schema: dict[str, Any] | None
    sources: tuple[ProviderSource, ...] = ()
    reloaded: bool = False
    reload_count: int = 0

    def source_map(self) -> dict[str, ProviderSource]:
        return {source.source_id: source for source in self.sources}

    def status_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "available": self.available,
            "reason": self.reason,
            "error": self.error,
            "contract_version": self.contract_version,
            "model_version": self.model_version,
            "supported_contract_version": self.supported_contract_version,
            "calibration_schema": copy.deepcopy(self.calibration_schema),
            "source_count": len(self.sources),
            "reload_count": self.reload_count,
        }

    def as_dict(self) -> dict[str, Any]:
        payload = self.status_dict()
        payload["reloaded"] = self.reloaded
        payload["sources"] = [source.as_dict() for source in self.sources]
        return payload


def _string_list(raw: Any) -> tuple[str, ...]:
    if not isinstance(raw, (list, tuple)):
        return ()
    return tuple(str(item) for item in raw if item is not None and str(item))


def _optional_str(raw: Any) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        return raw
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return str(raw)
    return None


class ThermalAccountantAdapter:
    """Read the ThermalAccountant electrical estimator through its public contract."""

    domain = THERMALACCOUNTANT_DOMAIN
    supported_contract_version = SUPPORTED_CONTRACT_VERSION

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._last_provider: Any = None
        self._reload_count = 0
        self._last_snapshot: ProviderSnapshot | None = None

    @property
    def last_snapshot(self) -> ProviderSnapshot | None:
        return self._last_snapshot

    def _current_provider(self) -> Any:
        container = self.hass.data.get(THERMALACCOUNTANT_DOMAIN)
        if not isinstance(container, Mapping):
            return None
        return container.get("electrical_estimator")

    def _store(self, snapshot: ProviderSnapshot) -> ProviderSnapshot:
        self._last_snapshot = snapshot
        return snapshot

    def _unavailable(self, reason: str, error: str | None = None, *, reloaded: bool = False) -> ProviderSnapshot:
        snapshot = ProviderSnapshot(
            domain=self.domain,
            available=False,
            reason=reason,
            error=error,
            contract_version=None,
            model_version=None,
            supported_contract_version=self.supported_contract_version,
            calibration_schema=None,
            sources=(),
            reloaded=reloaded,
            reload_count=self._reload_count,
        )
        return self._store(snapshot)

    def refresh(self) -> ProviderSnapshot:
        """Read provider status and source estimates, detecting provider reloads."""
        provider = self._current_provider()
        if provider is None:
            return self._unavailable("provider_missing")

        reloaded = False
        if self._last_provider is not None and provider is not self._last_provider:
            reloaded = True
            self._reload_count += 1
        self._last_provider = provider

        contract = getattr(provider, "contract_version", None)
        if not isinstance(contract, int) or isinstance(contract, bool):
            return self._unavailable("contract_version_missing", reloaded=reloaded)

        schema_raw = getattr(provider, "calibration_schema", None)
        if callable(schema_raw):
            try:
                schema_raw = schema_raw()
            except Exception as exc:  # pragma: no cover - defensive provider boundary
                return self._unavailable("calibration_schema_failed", str(exc), reloaded=reloaded)
        if not isinstance(schema_raw, Mapping):
            return self._unavailable("calibration_schema_missing", reloaded=reloaded)
        schema = copy.deepcopy(dict(schema_raw))
        schema_contract = schema.get("contract_version", contract)
        model_version_raw = schema.get("model_version")
        model_version = _optional_str(model_version_raw)
        if model_version is None or not model_version:
            return self._unavailable("model_version_missing", reloaded=reloaded)
        if contract != self.supported_contract_version or schema_contract != contract:
            snapshot = ProviderSnapshot(
                domain=self.domain,
                available=False,
                reason="version_mismatch",
                error=(
                    f"Integration API version {contract} and settings version {schema_contract} "
                    f"are not compatible with supported version {self.supported_contract_version}."
                ),
                contract_version=contract,
                model_version=model_version,
                supported_contract_version=self.supported_contract_version,
                calibration_schema=schema,
                sources=(),
                reloaded=reloaded,
                reload_count=self._reload_count,
            )
            return self._store(snapshot)

        estimate_sources = getattr(provider, "estimate_sources", None)
        if not callable(estimate_sources):
            return self._unavailable("provider_contract_invalid", reloaded=reloaded)
        try:
            raw_sources = estimate_sources()
        except Exception as exc:
            _LOGGER.debug("ThermalAccountant estimate_sources failed", exc_info=True)
            return self._unavailable("estimate_failed", str(exc), reloaded=reloaded)
        if not isinstance(raw_sources, list):
            return self._unavailable("estimate_failed", "estimate_sources did not return a list", reloaded=reloaded)

        sources: list[ProviderSource] = []
        seen: set[str] = set()
        for entry in raw_sources:
            mapped = self._map_source(entry, contract=contract, model_version=model_version)
            if mapped is None or mapped.source_id in seen:
                continue
            seen.add(mapped.source_id)
            sources.append(mapped)

        snapshot = ProviderSnapshot(
            domain=self.domain,
            available=True,
            reason=None,
            error=None,
            contract_version=contract,
            model_version=model_version,
            supported_contract_version=self.supported_contract_version,
            calibration_schema=schema,
            sources=tuple(sources),
            reloaded=reloaded,
            reload_count=self._reload_count,
        )
        return self._store(snapshot)

    def _map_source(
        self,
        entry: Any,
        *,
        contract: int,
        model_version: str,
    ) -> ProviderSource | None:
        if not isinstance(entry, Mapping):
            return None
        source_id = entry.get("source_id")
        if not isinstance(source_id, str) or not source_id.strip():
            return None
        source_id = source_id.strip()

        entry_contract = entry.get("contract_version", contract)
        entry_model = _optional_str(entry.get("model_version")) or model_version
        missing_inputs = _string_list(entry.get("missing_inputs"))
        mode = _optional_str(entry.get("mode"))
        confidence = _optional_str(entry.get("confidence"))
        delivered = to_float(entry.get("delivered_w"))
        context: dict[str, Any] = {}
        for key in ("cop", "part_load", "capacity_w", "calibration_applied"):
            if key in entry:
                context[key] = entry.get(key)

        available = True
        reason: str | None = None
        power_w: float | None = None
        if not isinstance(entry_contract, int) or isinstance(entry_contract, bool) or entry_contract != contract:
            available = False
            reason = "version_mismatch"
        elif missing_inputs:
            available = False
            reason = "missing_input"
        else:
            raw_power = entry.get("power_w")
            power_w = to_float(raw_power)
            if power_w is not None and power_w < 0:
                power_w = None
            if power_w is None:
                if mode == "off":
                    power_w = 0.0
                else:
                    available = False
                    reason = "no_estimate"

        return ProviderSource(
            source_id=source_id,
            kind=_optional_str(entry.get("kind")),
            label=_optional_str(entry.get("label")),
            power_w=power_w if available else None,
            mode=mode,
            confidence=confidence,
            missing_inputs=missing_inputs,
            model_version=entry_model,
            contract_version=entry_contract if isinstance(entry_contract, int) else None,
            delivered_w=delivered,
            areas=_string_list(entry.get("areas")),
            devices=_string_list(entry.get("devices")),
            available=available,
            reason=reason,
            context=context,
        )

    def apply_calibration(self, source_id: str, parameters: Mapping[str, Any]) -> dict[str, Any]:
        """Delegate accepted calibration parameters to the provider."""
        provider = self._current_provider()
        if provider is None:
            raise RuntimeError("The estimate integration is not loaded.")
        setter = getattr(provider, "set_calibration", None)
        if not callable(setter):
            raise RuntimeError("The estimate integration does not accept adjustments.")
        result = setter(source_id, dict(parameters))
        if not isinstance(result, Mapping):
            raise ValueError("The estimate integration returned an invalid adjustment result.")
        return dict(result)

    def preview_calibration(
        self,
        source_id: str,
        parameters: Mapping[str, float],
        baseline_parameters: Mapping[str, float],
        *,
        baseline_power_w: float | None = None,
    ) -> dict[str, Any]:
        """Ask the provider model how candidate parameters alter its current estimate.

        The provider contract only exposes current estimates and set_calibration,
        so the candidate is applied briefly, the estimate read, and the accepted
        baseline restored immediately.
        """
        provider = self._current_provider()
        if provider is None:
            raise RuntimeError("The estimate integration is not loaded.")
        setter = getattr(provider, "set_calibration", None)
        estimate_sources = getattr(provider, "estimate_sources", None)
        if not callable(setter) or not callable(estimate_sources):
            raise RuntimeError("The estimate integration does not support previewing adjustments.")

        def _read_source_power() -> tuple[float | None, dict[str, Any] | None]:
            sources = estimate_sources()
            if not isinstance(sources, list):
                return None, None
            for entry in sources:
                if isinstance(entry, Mapping) and entry.get("source_id") == source_id:
                    power = to_float(entry.get("power_w"))
                    if power is not None and power < 0:
                        power = None
                    return power, dict(entry)
            return None, None

        baseline_power = to_float(baseline_power_w)
        if baseline_power is None:
            setter(source_id, dict(baseline_parameters))
            baseline_power, _ = _read_source_power()
        entry: dict[str, Any] | None = None
        candidate_power: float | None = None
        try:
            setter(source_id, dict(parameters))
            candidate_power, entry = _read_source_power()
        finally:
            setter(source_id, dict(baseline_parameters))
        ratio: float | None = None
        if (
            baseline_power is not None
            and baseline_power > 0
            and candidate_power is not None
            and math.isfinite(candidate_power)
        ):
            ratio = candidate_power / baseline_power
        return {
            "ratio": ratio,
            "baseline_power_w": baseline_power,
            "candidate_power_w": candidate_power,
            "mode": entry.get("mode") if entry else None,
        }


class ProviderRegistry:
    """Known estimator provider adapters."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._adapters: dict[str, ThermalAccountantAdapter] = {
            THERMALACCOUNTANT_DOMAIN: ThermalAccountantAdapter(hass)
        }

    def get(self, domain: str) -> ThermalAccountantAdapter | None:
        return self._adapters.get(domain)

    def adapters(self) -> dict[str, ThermalAccountantAdapter]:
        return dict(self._adapters)

    def refresh_all(self) -> dict[str, ProviderSnapshot]:
        snapshots: dict[str, ProviderSnapshot] = {}
        for domain, adapter in self._adapters.items():
            snapshots[domain] = adapter.refresh()
        return snapshots
