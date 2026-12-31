"""Live whole-house residual calculations.

The reference validates and observes; it never assigns residual energy to a
profile. Missing modeled loads make the residual incomplete and are listed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class LoadPower:
    profile_id: str
    name: str
    power_w: float | None
    available: bool
    reason: str | None = None


@dataclass(frozen=True)
class ResidualResult:
    configured: bool
    reference_power_w: float | None
    reference_available: bool
    reference_reason: str | None
    modeled_power_w: float
    residual_power_w: float | None
    complete: bool
    missing_profiles: tuple[dict[str, Any], ...]

    @property
    def status(self) -> str:
        if not self.configured:
            return "not_configured"
        if not self.reference_available:
            return "reference_unavailable"
        if not self.complete:
            return "incomplete"
        return "complete"

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "configured": self.configured,
            "reference_power_w": self.reference_power_w,
            "reference_available": self.reference_available,
            "reference_reason": self.reference_reason,
            "modeled_power_w": self.modeled_power_w,
            "residual_power_w": self.residual_power_w,
            "complete": self.complete,
            "missing_profiles": list(self.missing_profiles),
        }


def compute_residual(
    *,
    reference_configured: bool,
    reference_power_w: float | None,
    reference_available: bool,
    reference_reason: str | None,
    loads: list[LoadPower],
) -> ResidualResult:
    """Compute live residual = reference power minus available modeled loads."""
    missing: list[dict[str, Any]] = []
    modeled = 0.0
    for load in loads:
        if load.available and load.power_w is not None:
            modeled += load.power_w
        else:
            missing.append(
                {
                    "profile_id": load.profile_id,
                    "name": load.name,
                    "reason": load.reason or "unavailable",
                }
            )

    if not reference_configured:
        return ResidualResult(
            configured=False,
            reference_power_w=None,
            reference_available=False,
            reference_reason="not_configured",
            modeled_power_w=modeled,
            residual_power_w=None,
            complete=False,
            missing_profiles=tuple(missing),
        )

    if not reference_available or reference_power_w is None:
        return ResidualResult(
            configured=True,
            reference_power_w=None,
            reference_available=False,
            reference_reason=reference_reason or "reference_unavailable",
            modeled_power_w=modeled,
            residual_power_w=None,
            complete=False,
            missing_profiles=tuple(missing),
        )

    return ResidualResult(
        configured=True,
        reference_power_w=reference_power_w,
        reference_available=True,
        reference_reason=None,
        modeled_power_w=modeled,
        residual_power_w=reference_power_w - modeled,
        complete=not missing,
        missing_profiles=tuple(missing),
    )
