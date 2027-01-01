"""Diagnostics support for EnergyAccountant."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import CURRENT_SCHEMA_VERSION, DOMAIN, PROVIDER_POLL_INTERVAL_SECONDS, TICK_INTERVAL_SECONDS, VERSION
from .core.profile import profile_ownership
from .core.rating import compare_power_to_rating, rating_public


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: Any) -> dict[str, Any]:
    """Return store summary, provider status, reference and residual health."""
    data = hass.data.get(DOMAIN) or {}
    manager = data.get("manager")
    if manager is None:
        return {"loaded": False, "version": VERSION}

    profiles: list[dict[str, Any]] = []
    for profile_id in manager.profile_ids:
        profile = manager.get_profile(profile_id) or {}
        status = manager.get_status(profile_id)
        accounter = manager.get_accounter(profile_id)
        config = profile.get("config") or {}
        profiles.append(
            {
                "id": profile_id,
                "name": profile.get("name"),
                "type": profile.get("type"),
                "ownership": profile_ownership(profile),
                "enabled": bool(profile.get("enabled", True)),
                "revision": profile.get("revision"),
                "revision_count": len(profile.get("revisions") or []),
                "axis_count": len(config.get("axes") or []),
                "cell_count": len(config.get("cells") or {}) if isinstance(config.get("cells"), dict) else 0,
                "breakdown_axis_id": config.get("breakdown_axis_id"),
                "status": status.as_dict(),
                "rating": rating_public(profile.get("rating")),
                "rating_check": compare_power_to_rating(
                    status.power_w if status.available else None,
                    profile.get("rating"),
                ),
                "energy_kwh": manager.profile_energy_kwh(profile_id),
                "generation": accounter.generation if accounter is not None else None,
                "interval_open": accounter.interval_open if accounter is not None else False,
                "accounting_source": (
                    accounter.to_accounting_dict().get("source") if accounter is not None else None
                ),
            }
        )

    settings_payload = manager.settings_payload()
    provider_overview = manager.provider_overview(refresh=False)
    providers = provider_overview.get("providers", [])
    thermal = next((item for item in providers if item.get("domain") == "thermalaccountant"), None)
    reference = settings_payload["reference"]
    residual = settings_payload["residual"]
    reference["residual_complete"] = bool(residual.get("complete"))
    reference["residual_status"] = residual.get("status")
    reference["missing_profiles"] = residual.get("missing_profiles", [])

    calibration = manager.calibration
    accepted_sources: list[dict[str, Any]] = []
    for provider, provider_calibration in calibration.items():
        if not isinstance(provider_calibration, dict):
            continue
        for source_id, entry in (provider_calibration.get("sources") or {}).items():
            if not isinstance(entry, dict):
                continue
            accepted_sources.append(
                {
                    "provider": provider,
                    "source_id": source_id,
                    "generation": entry.get("generation", 1),
                    "parameters": entry.get("parameters"),
                    "applied_at": entry.get("applied_at"),
                    "model_version": entry.get("model_version"),
                    "contract_version": entry.get("contract_version"),
                }
            )
    evidence_summary: dict[str, dict[str, dict[str, int]]] = {}
    for provider, sources in (manager.calibration_evidence or {}).items():
        if not isinstance(sources, dict):
            continue
        evidence_summary[provider] = {}
        for source_id, samples in sources.items():
            if not isinstance(samples, list):
                continue
            evidence_summary[provider][source_id] = {
                "samples": len(samples),
                "usable": sum(
                    1 for sample in samples if isinstance(sample, dict) and sample.get("usable", True)
                ),
            }
    calibration_summary = {
        "provider_keys": sorted(calibration.keys()),
        "source_count": len(accepted_sources),
        "accepted_sources": accepted_sources,
        "proposals": manager.calibration_proposal_counts(),
        "evidence": evidence_summary,
    }
    learning_snapshot = manager.learning_snapshot()

    return {
        "loaded": True,
        "version": VERSION,
        "schema_version": CURRENT_SCHEMA_VERSION,
        "store": {
            "profile_count": len(manager.profile_ids),
            "revision_total": sum(len((manager.get_profile(pid) or {}).get("revisions") or []) for pid in manager.profile_ids),
            "generation_history_count": len(manager.generation_history),
            "calibration": calibration_summary,
            "proposals": manager.proposal_counts(),
            "learning": {
                "evaluation_reports": len(learning_snapshot.get("evaluations") or {}),
                "transition_profiles": len(learning_snapshot.get("transitions") or {}),
            },
        },
        "providers": {
            "status": "integrations configured" if providers else "no integrations",
            "thermalaccountant_connected": bool(thermal and thermal.get("available")),
            "providers": providers,
        },
        "reference": reference,
        "residual": residual,
        "accounting": {
            "tick_interval_seconds": TICK_INTERVAL_SECONDS,
            "provider_poll_interval_seconds": PROVIDER_POLL_INTERVAL_SECONDS,
            "enabled_profiles": sum(1 for item in profiles if item["enabled"]),
            "open_intervals": sum(1 for item in profiles if item["interval_open"]),
            "unavailable_profiles": [
                {
                    "id": item["id"],
                    "name": item["name"],
                    "reason": item["status"]["reason"],
                    "unavailable_axes": item["status"]["unavailable_axes"],
                    "missing_corners": len(item["status"]["missing_corners"]),
                }
                for item in profiles
                if item["enabled"] and not item["status"]["available"]
            ],
        },
        "profiles": profiles,
    }
