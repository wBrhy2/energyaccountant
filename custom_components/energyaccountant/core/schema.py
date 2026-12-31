"""Profile schema, canonical cell storage and validation.

A table profile config has three keys: ``axes``, ``cells`` and
``breakdown_axis_id``. Cells are stored canonically as a mapping from a
canonical JSON key to a cell measurement so that reordering axes or levels can
never change which measurement belongs to which coordinate.
"""

from __future__ import annotations

import itertools
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from ..const import (
    AXIS_KIND_CATEGORICAL,
    AXIS_KIND_NUMERIC,
    MAX_AXES,
    MAX_CELLS,
    MAX_LEVELS_PER_AXIS,
    PROFILE_TYPE_ESTIMATOR,
    PROFILE_TYPE_EXTERNAL_ENERGY,
    PROFILE_TYPE_TABLE,
    WARN_CELLS,
)
from .units import ENERGY_TO_WH, POWER_TO_WATTS, to_float

SEVERITY_ERROR = "error"
SEVERITY_WARNING = "warning"

CELL_WATTS = "watts"
CELL_READINGS = "readings"


@dataclass(frozen=True)
class ValidationIssue:
    """One validation finding for a profile config."""

    severity: str
    code: str
    message: str
    context: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "context": self.context,
        }


class ProfileConfigError(ValueError):
    """Raised when a profile config has blocking validation errors."""

    def __init__(self, issues: Iterable[ValidationIssue]) -> None:
        self.issues = list(issues)
        super().__init__("; ".join(issue.message for issue in self.issues))


def _issue(
    severity: str,
    code: str,
    message: str,
    **context: Any,
) -> ValidationIssue:
    return ValidationIssue(severity, code, message, context)


def _normalize_readings(raw: Any) -> list[float] | None:
    """Return a non-empty list of finite non-negative readings."""
    if not isinstance(raw, (list, tuple)) or not raw:
        return None
    readings: list[float] = []
    for item in raw:
        value = to_float(item)
        if value is None or value < 0:
            return None
        readings.append(value)
    return readings


def _normalize_cell(raw: Any) -> dict[str, Any] | None:
    """Normalize one cell to ``{"watts": float, "readings": [float, ...]}``."""
    if isinstance(raw, Mapping):
        readings_raw = raw.get(CELL_READINGS)
        if readings_raw is not None:
            readings = _normalize_readings(readings_raw)
            if readings is None:
                return None
            watts = sum(readings) / len(readings)
            return {CELL_WATTS: watts, CELL_READINGS: readings}
        watts_number = to_float(raw.get(CELL_WATTS))
        if watts_number is None or watts_number < 0:
            return None
        return {CELL_WATTS: watts_number, CELL_READINGS: [watts_number]}
    number = to_float(raw)
    if number is None or number < 0:
        return None
    return {CELL_WATTS: number, CELL_READINGS: [number]}


def cell_watts(cell: Any) -> float | None:
    """Extract the watts value from a stored cell."""
    if isinstance(cell, Mapping):
        value = to_float(cell.get(CELL_WATTS))
        if value is not None and value >= 0:
            return value
        return None
    value = to_float(cell)
    if value is None or value < 0:
        return None
    return value


def cell_readings(cell: Any) -> list[float]:
    """Extract the stored readings from a cell."""
    if isinstance(cell, Mapping):
        readings = cell.get(CELL_READINGS)
        if isinstance(readings, (list, tuple)):
            normalized = _normalize_readings(readings)
            if normalized is not None:
                return normalized
        watts = cell_watts(cell)
        return [watts] if watts is not None else []
    watts = cell_watts(cell)
    return [watts] if watts is not None else []


def make_cell(readings: Iterable[Any]) -> dict[str, Any]:
    """Build a canonical cell by averaging one or more readings."""
    normalized = _normalize_readings(list(readings))
    if normalized is None:
        raise ValueError("Cell readings must be a non-empty list of non-negative numbers")
    watts = sum(normalized) / len(normalized)
    return {CELL_WATTS: watts, CELL_READINGS: normalized}


def _normalize_axis(
    raw: Any,
    index: int,
    seen_ids: set[str],
    issues: list[ValidationIssue],
) -> dict[str, Any] | None:
    before = len([i for i in issues if i.severity == SEVERITY_ERROR])
    if not isinstance(raw, Mapping):
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_axis",
                f"Axis {index + 1} must be an object.",
                index=index,
            )
        )
        return None

    axis_id = raw.get("id")
    if not isinstance(axis_id, str) or not axis_id.strip():
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_axis",
                f"Axis {index + 1} needs a stable ID.",
                index=index,
            )
        )
    else:
        axis_id = axis_id.strip()
        if axis_id in seen_ids:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "duplicate_axis_id",
                    f"Axis ID {axis_id!r} is used more than once.",
                    axis_id=axis_id,
                )
            )
        else:
            seen_ids.add(axis_id)

    kind = raw.get("kind")
    if kind not in (AXIS_KIND_NUMERIC, AXIS_KIND_CATEGORICAL):
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_axis",
                f"Axis {axis_id or index + 1} has an unknown kind.",
                index=index,
                axis_id=axis_id,
            )
        )
        kind = None

    label = raw.get("label")
    if not isinstance(label, str) or not label.strip():
        label = axis_id if isinstance(axis_id, str) and axis_id else f"Axis {index + 1}"
    label = label.strip()

    source_entity = raw.get("source_entity")
    if not isinstance(source_entity, str) or not source_entity.strip():
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_axis",
                f"Axis {label!r} needs a source entity.",
                index=index,
                axis_id=axis_id,
            )
        )
        source_entity = ""
    else:
        source_entity = source_entity.strip()

    attribute = raw.get("attribute")
    if attribute is not None:
        if not isinstance(attribute, str):
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_axis",
                    f"Axis {label!r} has an invalid attribute.",
                    axis_id=axis_id,
                )
            )
            attribute = None
        else:
            attribute = attribute.strip() or None

    unit = raw.get("unit")
    if unit is not None:
        if not isinstance(unit, str):
            unit = None
        else:
            unit = unit.strip() or None

    raw_levels = raw.get("levels")
    levels: list[float] | list[str] = []
    if not isinstance(raw_levels, (list, tuple)) or not raw_levels:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_levels",
                f"Axis {label!r} needs at least one level.",
                axis_id=axis_id,
            )
        )
    elif len(raw_levels) > MAX_LEVELS_PER_AXIS:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "too_many_levels",
                f"Axis {label!r} has more than {MAX_LEVELS_PER_AXIS} levels.",
                axis_id=axis_id,
            )
        )
    elif kind == AXIS_KIND_NUMERIC:
        numeric_levels: list[float] = []
        for level in raw_levels:
            number = to_float(level)
            if number is None:
                issues.append(
                    _issue(
                        SEVERITY_ERROR,
                        "invalid_levels",
                        f"Axis {label!r} has a non-numeric level.",
                        axis_id=axis_id,
                        level=level,
                    )
                )
                continue
            numeric_levels.append(number)
        if len(set(numeric_levels)) != len(numeric_levels):
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "duplicate_level",
                    f"Axis {label!r} has duplicate numeric levels.",
                    axis_id=axis_id,
                )
            )
        levels = sorted(numeric_levels)
    elif kind == AXIS_KIND_CATEGORICAL:
        categorical_levels: list[str] = []
        for level in raw_levels:
            if not isinstance(level, str) or level == "":
                issues.append(
                    _issue(
                        SEVERITY_ERROR,
                        "invalid_levels",
                        f"Axis {label!r} has a categorical level that is not a non-empty string.",
                        axis_id=axis_id,
                        level=level,
                    )
                )
                continue
            categorical_levels.append(level)
        if len(set(categorical_levels)) != len(categorical_levels):
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "duplicate_level",
                    f"Axis {label!r} has duplicate categorical levels.",
                    axis_id=axis_id,
                )
            )
        levels = categorical_levels

    if len([i for i in issues if i.severity == SEVERITY_ERROR]) > before:
        return None

    return {
        "id": axis_id,
        "label": label,
        "kind": kind,
        "source_entity": source_entity,
        "attribute": attribute,
        "unit": unit,
        "levels": levels,
    }


def canonical_cell_key(axes: list[dict[str, Any]], coordinate: Mapping[str, Any]) -> str:
    """Return the canonical storage key for one coordinate.

    Axes are sorted by stable axis ID and values are emitted as JSON so
    reordering axes or levels in the UI never changes a cell's key.
    """
    by_id = {axis["id"]: axis for axis in axes}
    pairs: list[list[Any]] = []
    for axis_id in sorted(by_id):
        if axis_id not in coordinate:
            raise ValueError(f"Coordinate is missing axis {axis_id!r}")
        axis = by_id[axis_id]
        value = coordinate[axis_id]
        if axis["kind"] == AXIS_KIND_NUMERIC:
            number = to_float(value)
            if number is None or number not in axis["levels"]:
                raise ValueError(f"Unknown level {value!r} for axis {axis_id!r}")
            pairs.append([axis_id, float(number)])
        else:
            if not isinstance(value, str) or value not in axis["levels"]:
                raise ValueError(f"Unknown level {value!r} for axis {axis_id!r}")
            pairs.append([axis_id, value])
    return json.dumps(pairs, separators=(",", ":"), ensure_ascii=False)


def parse_cell_key(key: str) -> dict[str, Any]:
    """Parse a canonical cell key back into a coordinate mapping."""
    data = json.loads(key)
    if not isinstance(data, list):
        raise ValueError("Invalid cell key")
    coordinate: dict[str, Any] = {}
    for pair in data:
        if not isinstance(pair, list) or len(pair) != 2 or not isinstance(pair[0], str):
            raise ValueError("Invalid cell key")
        axis_id, value = pair
        if axis_id in coordinate:
            raise ValueError("Duplicate axis in cell key")
        coordinate[axis_id] = value
    return coordinate


def grid_size(axes: list[dict[str, Any]]) -> int:
    """Number of cells in the full Cartesian grid."""
    total = 1
    for axis in axes:
        total *= max(1, len(axis["levels"]))
    return total


def grid_coordinates(axes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return every coordinate in the full Cartesian grid, in level order."""
    ids = [axis["id"] for axis in axes]
    coordinates: list[dict[str, Any]] = []
    if not ids:
        return coordinates
    for values in itertools.product(*(axis["levels"] for axis in axes)):
        coordinates.append(dict(zip(ids, values, strict=True)))
    return coordinates


def missing_corners(axes: list[dict[str, Any]], cells: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return grid coordinates that have no measurement."""
    missing: list[dict[str, Any]] = []
    for coordinate in grid_coordinates(axes):
        key = canonical_cell_key(axes, coordinate)
        if key not in cells:
            missing.append(coordinate)
    return missing


def measurement_plan(axes: list[dict[str, Any]], cells: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return every grid coordinate with its measured state and cell values."""
    plan: list[dict[str, Any]] = []
    for coordinate in grid_coordinates(axes):
        key = canonical_cell_key(axes, coordinate)
        cell = cells.get(key)
        plan.append(
            {
                "coordinate": coordinate,
                "measured": cell is not None,
                "watts": cell_watts(cell) if cell is not None else None,
                "readings": cell_readings(cell) if cell is not None else [],
            }
        )
    return plan


def _validate_cell_coordinate(
    axes: list[dict[str, Any]],
    key: str,
    issues: list[ValidationIssue],
) -> dict[str, Any] | None:
    by_id = {axis["id"]: axis for axis in axes}
    try:
        coordinate = parse_cell_key(key)
    except (ValueError, TypeError, json.JSONDecodeError):
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_cell",
                f"Cell key {key!r} is not valid.",
                key=key,
            )
        )
        return None
    if set(coordinate) != set(by_id):
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_cell",
                "A cell does not cover exactly the profile axes.",
                key=key,
                coordinate=coordinate,
            )
        )
        return None
    canonical: dict[str, Any] = {}
    for axis_id, value in coordinate.items():
        axis = by_id[axis_id]
        if axis["kind"] == AXIS_KIND_NUMERIC:
            number = to_float(value)
            if number is None or number not in axis["levels"]:
                issues.append(
                    _issue(
                        SEVERITY_ERROR,
                        "invalid_cell",
                        f"Cell uses unknown level {value!r} for axis {axis['label']!r}.",
                        key=key,
                        axis_id=axis_id,
                    )
                )
                return None
            canonical[axis_id] = float(number)
        else:
            if not isinstance(value, str) or value not in axis["levels"]:
                issues.append(
                    _issue(
                        SEVERITY_ERROR,
                        "invalid_cell",
                        f"Cell uses unknown level {value!r} for axis {axis['label']!r}.",
                        key=key,
                        axis_id=axis_id,
                    )
                )
                return None
            canonical[axis_id] = value
    try:
        expected_key = canonical_cell_key(axes, canonical)
    except ValueError:
        return None
    if expected_key != key:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_cell",
                "Cell key is not in canonical form.",
                key=key,
            )
        )
        return None
    return canonical


def analyze_config(
    config: Mapping[str, Any] | None,
) -> tuple[dict[str, Any] | None, list[ValidationIssue]]:
    """Validate and normalize a table profile config.

    Returns ``(normalized_config_or_none, issues)``. Errors make the normalized
    config ``None``; missing corners and large grids are warnings and do not
    block saving.
    """
    issues: list[ValidationIssue] = []
    if not isinstance(config, Mapping):
        issues.append(_issue(SEVERITY_ERROR, "invalid_config", "Profile config must be an object."))
        return None, issues

    raw_axes = config.get("axes")
    axes: list[dict[str, Any]] = []
    if not isinstance(raw_axes, (list, tuple)) or not raw_axes:
        issues.append(
            _issue(SEVERITY_ERROR, "invalid_axes", "A table profile needs at least one axis.")
        )
        raw_axes = []
    elif len(raw_axes) > MAX_AXES:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "too_many_axes",
                f"A table profile supports at most {MAX_AXES} axes.",
            )
        )

    seen_ids: set[str] = set()
    for index, raw_axis in enumerate(raw_axes):
        axis = _normalize_axis(raw_axis, index, seen_ids, issues)
        if axis is not None:
            axes.append(axis)

    axis_ids = {axis["id"] for axis in axes}
    axis_by_id = {axis["id"]: axis for axis in axes}

    breakdown_axis_id = config.get("breakdown_axis_id")
    if breakdown_axis_id in (None, ""):
        breakdown_axis_id = None
    elif not isinstance(breakdown_axis_id, str) or breakdown_axis_id not in axis_ids:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_breakdown_axis",
                "Breakdown axis must reference one of the profile axes.",
                breakdown_axis_id=breakdown_axis_id,
            )
        )
        breakdown_axis_id = None
    elif axis_by_id[breakdown_axis_id]["kind"] != AXIS_KIND_CATEGORICAL:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_breakdown_axis",
                "Breakdown axis must be a categorical axis.",
                breakdown_axis_id=breakdown_axis_id,
            )
        )
        breakdown_axis_id = None

    raw_cells = config.get("cells")
    cells: dict[str, dict[str, Any]] = {}
    if raw_cells is None:
        raw_cells = {}
    if not isinstance(raw_cells, Mapping):
        issues.append(_issue(SEVERITY_ERROR, "invalid_cell", "Cells must be a mapping."))
        raw_cells = {}
    for key, raw_cell in raw_cells.items():
        if not isinstance(key, str):
            issues.append(
                _issue(SEVERITY_ERROR, "invalid_cell", "Cell keys must be strings.", key=key)
            )
            continue
        cell = _normalize_cell(raw_cell)
        if cell is None:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_cell_value",
                    "Cell measurement must be a non-negative number or a list of readings.",
                    key=key,
                )
            )
            continue
        if axes:
            coordinate = _validate_cell_coordinate(axes, key, issues)
            if coordinate is None:
                continue
        cells[key] = cell

    has_errors = any(issue.severity == SEVERITY_ERROR for issue in issues)
    if has_errors:
        return None, issues

    normalized: dict[str, Any] = {
        "axes": axes,
        "cells": cells,
        "breakdown_axis_id": breakdown_axis_id,
    }

    total_cells = grid_size(axes)
    if total_cells > MAX_CELLS:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "too_many_cells",
                f"The grid has {total_cells} cells; the limit is {MAX_CELLS}.",
                grid_size=total_cells,
            )
        )
    elif total_cells > WARN_CELLS:
        issues.append(
            _issue(
                SEVERITY_WARNING,
                "large_grid",
                f"The grid has {total_cells} cells, which is large to measure and edit.",
                grid_size=total_cells,
            )
        )

    if total_cells <= MAX_CELLS:
        missing = missing_corners(axes, cells)
        if missing:
            issues.append(
                _issue(
                    SEVERITY_WARNING,
                    "missing_corners",
                    f"{len(missing)} grid cell(s) have no measurement and will evaluate as unavailable.",
                    count=len(missing),
                    coordinates=missing,
                )
            )
            for coordinate in missing:
                issues.append(
                    _issue(
                        SEVERITY_WARNING,
                        "missing_corner",
                        "A required grid cell has no measurement.",
                        coordinate=coordinate,
                    )
                )

    if any(issue.severity == SEVERITY_ERROR for issue in issues):
        return None, issues
    return normalized, issues


ACCOUNTING_MODE_READ_ONLY = "read_only"
ACCOUNTING_MODE_OWN_ENERGY = "own_energy"
ACCOUNTING_MODES = (ACCOUNTING_MODE_READ_ONLY, ACCOUNTING_MODE_OWN_ENERGY)


def _optional_text(raw: Any, field: str, issues: list[ValidationIssue]) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str):
        issues.append(
            _issue(SEVERITY_ERROR, "invalid_config", f"{field} must be a string or null.", field=field)
        )
        return None
    text = raw.strip()
    return text or None


def _optional_unit(
    raw: Any,
    field: str,
    supported: Mapping[str, float],
    issues: list[ValidationIssue],
) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str):
        issues.append(
            _issue(SEVERITY_ERROR, "invalid_unit", f"{field} must be a string or null.", field=field)
        )
        return None
    unit = raw.strip()
    if not unit:
        return None
    if unit not in supported:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_unit",
                f"{field} {unit!r} is not supported; use one of {', '.join(sorted(supported))}.",
                field=field,
                unit=unit,
            )
        )
        return None
    return unit


def analyze_external_config(
    config: Mapping[str, Any] | None,
) -> tuple[dict[str, Any] | None, list[ValidationIssue]]:
    """Validate and normalize an external energy provider config."""
    issues: list[ValidationIssue] = []
    if not isinstance(config, Mapping):
        return None, [_issue(SEVERITY_ERROR, "invalid_config", "Provider config must be an object.")]

    power_entity = _optional_text(config.get("power_entity"), "power_entity", issues)
    energy_entity = _optional_text(config.get("energy_entity"), "energy_entity", issues)
    power_unit = _optional_unit(config.get("power_unit"), "power_unit", POWER_TO_WATTS, issues)
    energy_unit = _optional_unit(config.get("energy_unit"), "energy_unit", ENERGY_TO_WH, issues)
    accounting_mode = config.get("accounting_mode")

    if accounting_mode not in ACCOUNTING_MODES:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_accounting_mode",
                f"accounting_mode must be one of {', '.join(ACCOUNTING_MODES)}.",
                accounting_mode=accounting_mode,
            )
        )
    if power_entity is None and energy_entity is None:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_external_config",
                "An external energy provider needs a power entity, an energy entity, or both.",
            )
        )
    if accounting_mode == ACCOUNTING_MODE_READ_ONLY and energy_entity is None:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "invalid_accounting_mode",
                "Read-only mode requires an external energy sensor. Use own_energy to accrue from a power sensor.",
            )
        )
    if accounting_mode == ACCOUNTING_MODE_OWN_ENERGY:
        if energy_entity is not None:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "ownership_conflict",
                    "Supplying an external energy sensor and owning accrual for the same load is invalid.",
                )
            )
        if power_entity is None:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_accounting_mode",
                    "Own-energy mode requires an external power sensor.",
                )
            )

    if any(issue.severity == SEVERITY_ERROR for issue in issues):
        return None, issues
    return {
        "power_entity": power_entity,
        "energy_entity": energy_entity,
        "power_unit": power_unit,
        "energy_unit": energy_unit,
        "accounting_mode": accounting_mode,
    }, issues


def normalize_external_config(config: Mapping[str, Any] | None) -> dict[str, Any]:
    normalized, issues = analyze_external_config(config)
    if normalized is None:
        raise ProfileConfigError([issue for issue in issues if issue.severity == SEVERITY_ERROR])
    return normalized


def analyze_estimator_config(
    config: Mapping[str, Any] | None,
) -> tuple[dict[str, Any] | None, list[ValidationIssue]]:
    """Validate and normalize an estimator provider source config."""
    issues: list[ValidationIssue] = []
    if not isinstance(config, Mapping):
        return None, [_issue(SEVERITY_ERROR, "invalid_config", "Provider config must be an object.")]
    provider = _optional_text(config.get("provider"), "provider", issues)
    source_id = _optional_text(config.get("source_id"), "source_id", issues)
    if provider is None:
        issues.append(
            _issue(SEVERITY_ERROR, "invalid_config", "Estimator profile needs a provider identifier.")
        )
    if source_id is None:
        issues.append(
            _issue(SEVERITY_ERROR, "invalid_config", "Estimator profile needs a source ID.")
        )
    if any(issue.severity == SEVERITY_ERROR for issue in issues):
        return None, issues
    return {"provider": provider, "source_id": source_id}, issues


def normalize_estimator_config(config: Mapping[str, Any] | None) -> dict[str, Any]:
    normalized, issues = analyze_estimator_config(config)
    if normalized is None:
        raise ProfileConfigError([issue for issue in issues if issue.severity == SEVERITY_ERROR])
    return normalized


def analyze_typed_config(
    config: Mapping[str, Any] | None,
    profile_type: str = PROFILE_TYPE_TABLE,
) -> tuple[dict[str, Any] | None, list[ValidationIssue]]:
    """Analyze a config for any supported profile type."""
    if profile_type == PROFILE_TYPE_TABLE:
        return analyze_public_config(config) if isinstance(config, Mapping) and isinstance(config.get("cells"), (list, tuple)) else analyze_config(config)
    if profile_type == PROFILE_TYPE_EXTERNAL_ENERGY:
        return analyze_external_config(config)
    if profile_type == PROFILE_TYPE_ESTIMATOR:
        return analyze_estimator_config(config)
    return None, [_issue(SEVERITY_ERROR, "invalid_profile_type", f"Unknown profile type {profile_type!r}.")]


def normalize_typed_config(
    config: Mapping[str, Any] | None,
    profile_type: str = PROFILE_TYPE_TABLE,
) -> dict[str, Any]:
    normalized, issues = analyze_typed_config(config, profile_type)
    if normalized is None:
        raise ProfileConfigError([issue for issue in issues if issue.severity == SEVERITY_ERROR])
    return normalized


def validate_config(config: Mapping[str, Any] | None) -> list[ValidationIssue]:
    """Return validation issues for a profile config."""
    return analyze_config(config)[1]


def normalize_config(config: Mapping[str, Any] | None) -> dict[str, Any]:
    """Validate and normalize a config, raising on blocking errors."""
    normalized, issues = analyze_config(config)
    if normalized is None:
        errors = [issue for issue in issues if issue.severity == SEVERITY_ERROR]
        raise ProfileConfigError(errors)
    return normalized


def cells_from_list(
    axes: list[dict[str, Any]],
    entries: Iterable[Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Convert websocket-style cell entries with coordinates to canonical cells."""
    cells: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise ValueError("Cell entry must be an object")
        coordinate = entry.get("coordinate")
        if not isinstance(coordinate, Mapping):
            raise ValueError("Cell entry needs a coordinate")
        key = canonical_cell_key(axes, coordinate)
        if key in cells:
            raise ValueError(f"Duplicate cell for coordinate {coordinate!r}")
        if entry.get("readings") is not None:
            cells[key] = make_cell(entry["readings"])
        elif entry.get("watts") is not None:
            cells[key] = make_cell([entry["watts"]])
        else:
            raise ValueError("Cell entry needs readings or watts")
    return cells


def cells_to_list(
    axes: list[dict[str, Any]],
    cells: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Convert canonical cells to websocket-style entries with coordinates."""
    entries: list[dict[str, Any]] = []
    for key, cell in cells.items():
        coordinate = parse_cell_key(key)
        entries.append(
            {
                "coordinate": coordinate,
                "watts": cell_watts(cell),
                "readings": cell_readings(cell),
            }
        )
    entries.sort(key=lambda item: json.dumps(item["coordinate"], sort_keys=True))
    return entries


def config_to_public(axes: list[dict[str, Any]], cells: Mapping[str, Any], breakdown_axis_id: str | None) -> dict[str, Any]:
    """Serialize a config for the websocket API and panel."""
    normalized, issues = analyze_config(
        {"axes": axes, "cells": cells, "breakdown_axis_id": breakdown_axis_id}
    )
    if normalized is None:
        return {"axes": axes, "cells": cells_to_list(axes, cells), "breakdown_axis_id": breakdown_axis_id}
    return {
        "axes": normalized["axes"],
        "cells": cells_to_list(normalized["axes"], normalized["cells"]),
        "breakdown_axis_id": normalized["breakdown_axis_id"],
    }


def analyze_public_config(
    config: Mapping[str, Any] | None,
) -> tuple[dict[str, Any] | None, list[ValidationIssue]]:
    """Validate and normalize a config that may carry websocket-style cell lists."""
    if not isinstance(config, Mapping):
        return None, [_issue(SEVERITY_ERROR, "invalid_config", "Profile config must be an object.")]
    base_norm, base_issues = analyze_config(
        {
            "axes": config.get("axes"),
            "cells": {},
            "breakdown_axis_id": config.get("breakdown_axis_id"),
        }
    )
    if base_norm is None:
        filtered = [
            issue
            for issue in base_issues
            if issue.code not in ("missing_corners", "missing_corner", "large_grid")
        ]
        return None, filtered

    raw_cells = config.get("cells")
    if raw_cells is None:
        cells: dict[str, Any] = {}
    elif isinstance(raw_cells, Mapping):
        cells = dict(raw_cells)
    elif isinstance(raw_cells, (list, tuple)):
        cells = {}
        cell_issues: list[ValidationIssue] = []
        for entry in raw_cells:
            try:
                if not isinstance(entry, Mapping):
                    raise ValueError("Cell entry must be an object")
                coordinate = entry.get("coordinate")
                if not isinstance(coordinate, Mapping):
                    raise ValueError("Cell entry needs a coordinate")
                key = canonical_cell_key(base_norm["axes"], coordinate)
                if key in cells:
                    raise ValueError(f"Duplicate cell for coordinate {coordinate!r}")
                if entry.get("readings") is not None:
                    cells[key] = make_cell(entry["readings"])
                elif entry.get("watts") is not None:
                    cells[key] = make_cell([entry["watts"]])
                else:
                    raise ValueError("Cell entry needs readings or watts")
            except (ValueError, TypeError) as exc:
                cell_issues.append(
                    _issue(
                        SEVERITY_ERROR,
                        "invalid_cell_value",
                        str(exc),
                        entry=dict(entry) if isinstance(entry, Mapping) else entry,
                    )
                )
        if cell_issues:
            return None, cell_issues
    else:
        return None, [_issue(SEVERITY_ERROR, "invalid_cell", "Cells must be a list or mapping.")]

    return analyze_config(
        {
            "axes": base_norm["axes"],
            "cells": cells,
            "breakdown_axis_id": base_norm["breakdown_axis_id"],
        }
    )


def config_from_public(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Convert websocket/panel payload with cell entries to canonical config."""
    normalized, issues = analyze_public_config(payload)
    if normalized is None:
        errors = [issue for issue in issues if issue.severity == SEVERITY_ERROR]
        raise ProfileConfigError(errors)
    return normalized
