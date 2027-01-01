"""Profile records and revision history."""

from __future__ import annotations

import copy
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from ..const import (
    PROFILE_TYPE_ESTIMATOR,
    PROFILE_TYPE_EXTERNAL_ENERGY,
    PROFILE_TYPE_TABLE,
)
from .categories import category_public, normalize_category
from .rating import normalize_rating, rating_public
from .schema import (
    ACCOUNTING_MODE_OWN_ENERGY,
    config_from_public,
    config_to_public,
    normalize_config,
    normalize_estimator_config,
    normalize_external_config,
)

_UNSET = object()

PROFILE_TYPES = (PROFILE_TYPE_TABLE, PROFILE_TYPE_EXTERNAL_ENERGY, PROFILE_TYPE_ESTIMATOR)


def now_iso(now: datetime | None = None) -> str:
    """Return an ISO 8601 UTC timestamp."""
    moment = now or datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat()


def normalize_profile_config(config: Any, profile_type: str = PROFILE_TYPE_TABLE) -> dict[str, Any]:
    """Accept either internal canonical config or websocket-style config."""
    if profile_type == PROFILE_TYPE_TABLE:
        if isinstance(config, Mapping) and isinstance(config.get("cells"), (list, tuple)):
            return config_from_public(config)
        return normalize_config(config)
    if profile_type == PROFILE_TYPE_EXTERNAL_ENERGY:
        return normalize_external_config(config)
    if profile_type == PROFILE_TYPE_ESTIMATOR:
        return normalize_estimator_config(config)
    raise ValueError(f"Unknown profile type: {profile_type!r}")


def normalize_organization(raw: Any) -> dict[str, str | None]:
    """Normalize organization metadata. Metadata never determines identity."""
    source = raw if isinstance(raw, Mapping) else {}
    result: dict[str, str | None] = {}
    for key in ("area_id", "device_id", "target_entity"):
        value = source.get(key)
        if isinstance(value, str) and value.strip():
            result[key] = value.strip()
        else:
            result[key] = None
    return result


def _normalize_name(raw: Any) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Profile name is required")
    return raw.strip()


def profile_ownership(profile: Mapping[str, Any]) -> dict[str, Any]:
    """Describe which sensors EnergyAccountant owns for a profile."""
    profile_type = profile.get("type") or PROFILE_TYPE_TABLE
    config = profile.get("config") or {}
    if profile_type == PROFILE_TYPE_TABLE:
        return {"power": "owned", "energy": "owned", "breakdown": True}
    if profile_type == PROFILE_TYPE_ESTIMATOR:
        return {"power": "owned", "energy": "owned", "breakdown": False}
    if profile_type == PROFILE_TYPE_EXTERNAL_ENERGY:
        if config.get("accounting_mode") == ACCOUNTING_MODE_OWN_ENERGY:
            return {"power": "external", "energy": "owned", "breakdown": False}
        return {
            "power": "external" if config.get("power_entity") else "none",
            "energy": "external" if config.get("energy_entity") else "none",
            "breakdown": False,
        }
    return {"power": "none", "energy": "none", "breakdown": False}


def _config_to_public(profile_type: str, config: Mapping[str, Any]) -> dict[str, Any]:
    if profile_type != PROFILE_TYPE_TABLE:
        return copy.deepcopy(dict(config))
    return config_to_public(
        config.get("axes") or [],
        config.get("cells") or {},
        config.get("breakdown_axis_id"),
    )


def new_profile(
    *,
    name: Any,
    enabled: Any = True,
    organization: Any = None,
    category: Any = None,
    rating: Any = None,
    config: Mapping[str, Any],
    profile_type: str = PROFILE_TYPE_TABLE,
    profile_id: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Create a new profile record at revision 1."""
    if profile_type not in PROFILE_TYPES:
        raise ValueError(f"Unknown profile type: {profile_type!r}")
    normalized_config = normalize_profile_config(config, profile_type)
    normalized_category = normalize_category(category)
    normalized_rating = normalize_rating(rating)
    timestamp = now_iso(now)
    profile_uuid = profile_id or str(uuid.uuid4())
    try:
        uuid.UUID(profile_uuid)
    except (ValueError, TypeError) as exc:
        raise ValueError("Profile ID must be a UUID") from exc
    return {
        "id": profile_uuid,
        "type": profile_type,
        "name": _normalize_name(name),
        "enabled": bool(enabled),
        "organization": normalize_organization(organization),
        "category": normalized_category,
        "rating": normalized_rating,
        "created_at": timestamp,
        "updated_at": timestamp,
        "revision": 1,
        "effective_from": timestamp,
        "config": normalized_config,
        "revisions": [
            {
                "revision": 1,
                "effective_from": timestamp,
                "created_at": timestamp,
                "config": copy.deepcopy(normalized_config),
            }
        ],
    }


def update_profile(
    profile: Mapping[str, Any],
    *,
    name: Any = _UNSET,
    enabled: Any = _UNSET,
    organization: Any = _UNSET,
    category: Any = _UNSET,
    rating: Any = _UNSET,
    config: Any = _UNSET,
    now: datetime | None = None,
) -> tuple[dict[str, Any], bool, bool]:
    """Apply a profile update.

    Returns ``(updated_profile, config_changed, metadata_changed)``. Any change
    to provider config, axes, cells or breakdown creates a new revision with an
    effective time; name, enabled and organization metadata edits do not.
    """
    updated = copy.deepcopy(dict(profile))
    timestamp = now_iso(now)
    metadata_changed = False
    config_changed = False
    profile_type = updated.get("type") or PROFILE_TYPE_TABLE

    if name is not _UNSET:
        new_name = _normalize_name(name)
        if new_name != updated.get("name"):
            updated["name"] = new_name
            metadata_changed = True

    if enabled is not _UNSET:
        new_enabled = bool(enabled)
        if new_enabled != bool(updated.get("enabled")):
            updated["enabled"] = new_enabled
            metadata_changed = True

    if organization is not _UNSET:
        new_org = normalize_organization(organization)
        if new_org != updated.get("organization"):
            updated["organization"] = new_org
            metadata_changed = True

    if category is not _UNSET:
        new_category = normalize_category(category)
        if new_category != normalize_category(updated.get("category")):
            updated["category"] = new_category
            metadata_changed = True

    if rating is not _UNSET:
        new_rating = normalize_rating(rating)
        if new_rating != rating_public(updated.get("rating")):
            updated["rating"] = new_rating
            metadata_changed = True

    if config is not _UNSET:
        normalized = normalize_profile_config(config, profile_type)
        if normalized != updated.get("config"):
            revision = int(updated.get("revision", 1)) + 1
            updated["config"] = normalized
            updated["revision"] = revision
            updated["effective_from"] = timestamp
            revisions = list(updated.get("revisions") or [])
            revisions.append(
                {
                    "revision": revision,
                    "effective_from": timestamp,
                    "created_at": timestamp,
                    "config": copy.deepcopy(normalized),
                }
            )
            updated["revisions"] = revisions
            config_changed = True

    if metadata_changed or config_changed:
        updated["updated_at"] = timestamp
    return updated, config_changed, metadata_changed


def profile_to_public(profile: Mapping[str, Any]) -> dict[str, Any]:
    """Serialize a profile for the websocket API and panel."""
    profile_type = profile.get("type") or PROFILE_TYPE_TABLE
    config = profile.get("config") or {}
    revisions = [
        {
            "revision": item.get("revision"),
            "effective_from": item.get("effective_from"),
            "created_at": item.get("created_at"),
        }
        for item in profile.get("revisions") or []
    ]
    return {
        "id": profile.get("id"),
        "type": profile_type,
        "name": profile.get("name"),
        "enabled": bool(profile.get("enabled", True)),
        "organization": normalize_organization(profile.get("organization")),
        "category": category_public(profile.get("category")),
        "rating": rating_public(profile.get("rating")),
        "created_at": profile.get("created_at"),
        "updated_at": profile.get("updated_at"),
        "revision": profile.get("revision"),
        "effective_from": profile.get("effective_from"),
        "config": _config_to_public(profile_type, config),
        "ownership": profile_ownership(profile),
        "revisions": revisions,
    }


def revision_config(profile: Mapping[str, Any], revision: int) -> dict[str, Any] | None:
    """Return the public config snapshot for one revision, if present."""
    profile_type = profile.get("type") or PROFILE_TYPE_TABLE
    for item in profile.get("revisions") or []:
        if item.get("revision") == revision:
            config = item.get("config") or {}
            snapshot: dict[str, Any] = {
                "revision": revision,
                "type": profile_type,
                "effective_from": item.get("effective_from"),
                "created_at": item.get("created_at"),
            }
            snapshot.update(_config_to_public(profile_type, config))
            return snapshot
    return None
