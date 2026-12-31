"""Energy accounting core: monotonic interval integration in watt-hours."""

from __future__ import annotations

import copy
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ..const import AXIS_KIND_CATEGORICAL
from .units import to_float


def _non_negative_float(value: Any, default: float = 0.0) -> float:
    number = to_float(value)
    if number is None or number < 0:
        return default
    return number


@dataclass
class ProfileAccounter:
    """Integrates one profile's power into energy.

    All energy is stored in Wh. Accumulation uses elapsed monotonic seconds only.
    The previous interval's power is used, so a power change first accrues up to
    the change instant. Missing inputs close the interval without adding energy.
    """

    total_wh: float = 0.0
    generation: int = 1
    generation_started_at: str | None = None
    breakdown_axis_id: str | None = None
    breakdown_levels: list[str] = field(default_factory=list)
    breakdown_totals_wh: dict[str, float] = field(default_factory=dict)
    breakdown_unattributed_wh: float = 0.0
    power_w: float | None = None
    breakdown_level: str | None = None
    last_mono: float | None = None
    # Provider/source metadata recorded with accounting intervals.
    provider: str | None = None
    source_id: str | None = None
    provider_model_version: str | None = None
    contract_version: int | None = None
    calibration_generation: int = 1
    last_interval_meta: dict[str, Any] = field(default_factory=dict)

    @property
    def breakdown_enabled(self) -> bool:
        return self.breakdown_axis_id is not None

    @property
    def interval_open(self) -> bool:
        return self.power_w is not None and self.last_mono is not None

    @property
    def kwh(self) -> float:
        return self.total_wh / 1000.0

    def configure_breakdown(self, axis_id: str | None, levels: list[str]) -> None:
        """Apply the selected breakdown axis and its ordered levels.

        Selecting a new axis starts fresh child buckets and puts all previously
        accrued energy into the unattributed bucket so the children still sum
        to the parent total. Adding levels keeps existing totals; removing a
        level folds its total into unattributed.
        """
        if axis_id is None:
            self.breakdown_axis_id = None
            self.breakdown_levels = []
            self.breakdown_totals_wh = {}
            self.breakdown_unattributed_wh = 0.0
            self.breakdown_level = None
            return

        levels = [str(level) for level in levels]
        if axis_id != self.breakdown_axis_id:
            self.breakdown_axis_id = axis_id
            self.breakdown_levels = levels
            self.breakdown_totals_wh = {level: 0.0 for level in levels}
            self.breakdown_unattributed_wh = self.total_wh
            self.breakdown_level = None
        else:
            old_totals = self.breakdown_totals_wh
            new_totals = {level: old_totals.get(level, 0.0) for level in levels}
            for level, value in old_totals.items():
                if level not in new_totals:
                    self.breakdown_unattributed_wh += value
            self.breakdown_levels = levels
            self.breakdown_totals_wh = new_totals
            if self.breakdown_level not in levels:
                self.breakdown_level = None
        self._reconcile_breakdown()

    def _reconcile_breakdown(self) -> None:
        if self.breakdown_axis_id is None:
            return
        level_sum = sum(self.breakdown_totals_wh.values())
        if level_sum > self.total_wh:
            if level_sum > 0:
                scale = self.total_wh / level_sum
                self.breakdown_totals_wh = {
                    level: value * scale for level, value in self.breakdown_totals_wh.items()
                }
            self.breakdown_unattributed_wh = 0.0
        else:
            self.breakdown_unattributed_wh = self.total_wh - level_sum

    def _accrue_to(self, now_mono: float) -> float:
        if self.power_w is None or self.last_mono is None:
            return 0.0
        if now_mono <= self.last_mono:
            return 0.0
        delta_hours = (now_mono - self.last_mono) / 3600.0
        delta_wh = self.power_w * delta_hours
        self.last_mono = now_mono
        if delta_wh <= 0.0 or not math.isfinite(delta_wh):
            return 0.0
        self.total_wh += delta_wh
        if self.breakdown_axis_id is not None:
            level = self.breakdown_level
            if level is not None and level in self.breakdown_totals_wh:
                self.breakdown_totals_wh[level] += delta_wh
            else:
                self.breakdown_unattributed_wh += delta_wh
        return delta_wh

    def set_provider_meta(
        self,
        *,
        provider: str | None = None,
        source_id: str | None = None,
        model_version: str | None = None,
        contract_version: int | None = None,
        calibration_generation: int | None = None,
    ) -> None:
        """Record provider identity and versions for future accounting intervals."""
        self.provider = provider
        self.source_id = source_id
        self.provider_model_version = model_version
        self.contract_version = contract_version
        if calibration_generation is not None and calibration_generation >= 1:
            self.calibration_generation = calibration_generation

    def _interval_meta(self, breakdown_level: str | None, meta: Mapping[str, Any] | None) -> dict[str, Any]:
        result: dict[str, Any] = {
            "provider": self.provider,
            "source_id": self.source_id,
            "model_version": self.provider_model_version,
            "contract_version": self.contract_version,
            "calibration_generation": self.calibration_generation,
            "breakdown_level": breakdown_level,
        }
        if meta:
            result.update(dict(meta))
        return result

    def feed(
        self,
        power_w: float | None,
        now_mono: float,
        breakdown_level: str | None = None,
        meta: Mapping[str, Any] | None = None,
    ) -> float:
        """Feed a new power sample at monotonic time ``now_mono``.

        Accrues the preceding interval first. ``None`` closes the interval.
        Returns the energy accrued during this call in Wh.
        """
        if power_w is None:
            return self.mark_unavailable(now_mono)
        if not math.isfinite(power_w) or power_w < 0:
            return self.mark_unavailable(now_mono)
        if not math.isfinite(now_mono):
            raise ValueError("now_mono must be finite")

        delta_wh = 0.0
        if self.power_w is not None and self.last_mono is not None:
            delta_wh = self._accrue_to(now_mono)

        self.power_w = float(power_w)
        self.breakdown_level = breakdown_level if self.breakdown_axis_id is not None else None
        self.last_mono = now_mono
        self.last_interval_meta = self._interval_meta(self.breakdown_level, meta)
        return delta_wh

    def mark_unavailable(self, now_mono: float) -> float:
        """Accrue up to now and close the interval without bridging the gap."""
        delta_wh = 0.0
        if self.power_w is not None and self.last_mono is not None:
            delta_wh = self._accrue_to(now_mono)
        self.power_w = None
        self.breakdown_level = None
        self.last_mono = None
        return delta_wh

    def abandon_interval(self) -> None:
        """Close an open interval without accruing the pending partial interval.

        Used when a polled estimator reports no sample or its provider reloads:
        accruing would assume the previous estimate held across an unknown gap.
        """
        self.power_w = None
        self.breakdown_level = None
        self.last_mono = None

    def tick(self, now_mono: float) -> float:
        """Accrue the open interval up to ``now_mono`` and keep it open."""
        return self._accrue_to(now_mono)

    def reset_generation(self, now_iso: str | None = None) -> float:
        """Deliberately reset totals into a new recorded accounting generation."""
        old_total = self.total_wh
        self.generation += 1
        self.generation_started_at = now_iso
        self.total_wh = 0.0
        if self.breakdown_axis_id is not None:
            self.breakdown_totals_wh = {level: 0.0 for level in self.breakdown_levels}
        self.breakdown_unattributed_wh = 0.0
        self.power_w = None
        self.breakdown_level = None
        self.last_mono = None
        self.last_interval_meta = {}
        return old_total

    def to_accounting_dict(self) -> dict[str, Any]:
        return {
            "total_wh": self.total_wh,
            "generation": self.generation,
            "generation_started_at": self.generation_started_at,
            "breakdown": {
                "axis_id": self.breakdown_axis_id,
                "totals_wh": dict(self.breakdown_totals_wh),
                "unattributed_wh": self.breakdown_unattributed_wh,
            },
            "source": {
                "provider": self.provider,
                "source_id": self.source_id,
                "model_version": self.provider_model_version,
                "contract_version": self.contract_version,
                "calibration_generation": self.calibration_generation,
                "last_interval": copy.deepcopy(self.last_interval_meta),
            },
        }

    @classmethod
    def from_accounting(
        cls,
        config: Mapping[str, Any],
        data: Mapping[str, Any] | None,
    ) -> ProfileAccounter:
        """Restore a profile's totals and wait for valid input before accruing."""
        acc = cls()
        source = data if isinstance(data, Mapping) else {}
        acc.total_wh = _non_negative_float(source.get("total_wh"))
        generation = source.get("generation")
        if isinstance(generation, int) and not isinstance(generation, bool) and generation >= 1:
            acc.generation = generation
        started = source.get("generation_started_at")
        if isinstance(started, str) or started is None:
            acc.generation_started_at = started

        stored_source = source.get("source")
        if isinstance(stored_source, Mapping):
            provider = stored_source.get("provider")
            acc.provider = provider if isinstance(provider, str) else None
            source_id = stored_source.get("source_id")
            acc.source_id = source_id if isinstance(source_id, str) else None
            model_version = stored_source.get("model_version")
            acc.provider_model_version = model_version if isinstance(model_version, str) else None
            contract_version = stored_source.get("contract_version")
            if isinstance(contract_version, int) and not isinstance(contract_version, bool):
                acc.contract_version = contract_version
            calibration_generation = stored_source.get("calibration_generation")
            if (
                isinstance(calibration_generation, int)
                and not isinstance(calibration_generation, bool)
                and calibration_generation >= 1
            ):
                acc.calibration_generation = calibration_generation
            last_interval = stored_source.get("last_interval")
            if isinstance(last_interval, Mapping):
                acc.last_interval_meta = copy.deepcopy(dict(last_interval))

        axes = config.get("axes") or []
        breakdown_axis_id = config.get("breakdown_axis_id")
        breakdown_axis = None
        for axis in axes:
            if axis.get("id") == breakdown_axis_id and axis.get("kind") == AXIS_KIND_CATEGORICAL:
                breakdown_axis = axis
                break
        if breakdown_axis is not None:
            levels = [str(level) for level in breakdown_axis.get("levels") or []]
            acc.breakdown_axis_id = str(breakdown_axis["id"])
            acc.breakdown_levels = levels
            stored_breakdown = source.get("breakdown")
            if not isinstance(stored_breakdown, Mapping):
                stored_breakdown = {}
            if stored_breakdown.get("axis_id") == acc.breakdown_axis_id:
                stored_totals = stored_breakdown.get("totals_wh")
                if not isinstance(stored_totals, Mapping):
                    stored_totals = {}
                acc.breakdown_totals_wh = {
                    level: _non_negative_float(stored_totals.get(level)) for level in levels
                }
            else:
                acc.breakdown_totals_wh = {level: 0.0 for level in levels}
            acc._reconcile_breakdown()
        return acc
