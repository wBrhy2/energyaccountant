"""Pure-Python constrained trainer for table profiles.

The trainer consumes fixed training windows (see ``core/history.py``) and fits
a watts table over the profile's existing axis levels with the same multilinear
basis used at runtime. Constraints keep all fitted cell powers non-negative.
Nothing here writes to a profile; the result is a proposed revision that needs
explicit approval.
"""

from __future__ import annotations

import itertools
import math
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..const import AXIS_KIND_CATEGORICAL, AXIS_KIND_NUMERIC
from .history import TrainingWindow
from .schema import (
    SEVERITY_ERROR,
    SEVERITY_WARNING,
    ValidationIssue,
    canonical_cell_key,
    grid_coordinates,
    make_cell,
    normalize_config,
)
from .units import to_float

TRAINER_MAX_CELLS = 256
_DEFAULT_MIN_WINDOWS = 5


@dataclass
class TrainingResult:
    status: str
    issues: list[ValidationIssue] = field(default_factory=list)
    diagnostics: dict[str, Any] = field(default_factory=dict)
    proposed_config: dict[str, Any] | None = None
    proposed_cells: dict[str, dict[str, Any]] = field(default_factory=dict)
    background_w: float | None = None

    @property
    def proposed(self) -> bool:
        return self.status == "proposed" and self.proposed_config is not None

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "issues": [issue.as_dict() for issue in self.issues],
            "diagnostics": self.diagnostics,
            "proposed_config": self.proposed_config,
            "background_w": self.background_w,
        }

    def proposal_config_public(self) -> dict[str, Any] | None:
        if not self.proposed_config:
            return None
        from .schema import config_to_public

        return config_to_public(
            self.proposed_config["axes"],
            self.proposed_config["cells"],
            self.proposed_config.get("breakdown_axis_id"),
        )


def _issue(severity: str, code: str, message: str, **context: Any) -> ValidationIssue:
    return ValidationIssue(severity, code, message, context)


def _resolve_axis_options(axis: Mapping[str, Any], value: Any) -> list[tuple[Any, float]] | None:
    if axis.get("kind") == AXIS_KIND_NUMERIC:
        number = to_float(value)
        if number is None:
            return None
        levels: list[float] = axis["levels"]
        clamped = min(max(number, levels[0]), levels[-1])
        if len(levels) == 1 or clamped <= levels[0]:
            return [(levels[0], 1.0)]
        if clamped >= levels[-1]:
            return [(levels[-1], 1.0)]
        for index in range(len(levels) - 1):
            low = levels[index]
            high = levels[index + 1]
            if low <= clamped <= high:
                if clamped == low:
                    return [(low, 1.0)]
                if clamped == high:
                    return [(high, 1.0)]
                weight = (clamped - low) / (high - low)
                return [(low, 1.0 - weight), (high, weight)]
        return [(levels[-1], 1.0)]
    if axis.get("kind") == AXIS_KIND_CATEGORICAL:
        if not isinstance(value, str):
            return None
        if value not in (axis.get("levels") or []):
            return None
        return [(value, 1.0)]
    return None


def _grid_setup(axes: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str], dict[str, int]]:
    coordinates = grid_coordinates(axes)
    keys = [canonical_cell_key(axes, coordinate) for coordinate in coordinates]
    index_by_key = {key: index for index, key in enumerate(keys)}
    return coordinates, keys, index_by_key


def _weights_for_values(
    axes: list[dict[str, Any]],
    index_by_key: Mapping[str, int],
    size: int,
    values: Mapping[str, Any],
) -> list[float] | None:
    options: list[list[tuple[Any, float]]] = []
    for axis in axes:
        axis_options = _resolve_axis_options(axis, values.get(axis["id"]))
        if axis_options is None:
            return None
        options.append(axis_options)
    weights = [0.0] * size
    for combination in itertools.product(*options):
        coordinate: dict[str, Any] = {}
        weight = 1.0
        for axis, (level, axis_weight) in zip(axes, combination, strict=True):
            coordinate[axis["id"]] = level
            weight *= axis_weight
        key = canonical_cell_key(axes, coordinate)
        index = index_by_key.get(key)
        if index is None:
            return None
        weights[index] += weight
    return weights


def _default_baseline(axes: list[dict[str, Any]]) -> dict[str, Any]:
    baseline: dict[str, Any] = {}
    for axis in axes:
        levels = axis["levels"]
        if axis["kind"] == AXIS_KIND_NUMERIC:
            baseline[axis["id"]] = float(levels[0])
        else:
            baseline[axis["id"]] = levels[0]
    return baseline


def _normalize_baseline(
    axes: list[dict[str, Any]],
    baseline: Mapping[str, Any] | None,
    issues: list[ValidationIssue],
) -> dict[str, Any] | None:
    if baseline is None:
        return _default_baseline(axes)
    if not isinstance(baseline, Mapping):
        issues.append(_issue(SEVERITY_ERROR, "invalid_baseline", "The always-on combination is not valid."))
        return None
    result: dict[str, Any] = {}
    for axis in axes:
        axis_id = axis["id"]
        if axis_id not in baseline:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_baseline",
                    f"The always-on combination is missing input {axis['label']!r}.",
                    axis_id=axis_id,
                )
            )
            return None
        value = baseline[axis_id]
        if axis["kind"] == AXIS_KIND_NUMERIC:
            number = to_float(value)
            if number is None or number not in axis["levels"]:
                issues.append(
                    _issue(
                        SEVERITY_ERROR,
                        "invalid_baseline",
                        f"The always-on value {value!r} does not match any listed value for input {axis['label']!r}.",
                        axis_id=axis_id,
                    )
                )
                return None
            result[axis_id] = float(number)
        else:
            if not isinstance(value, str) or value not in axis["levels"]:
                issues.append(
                    _issue(
                        SEVERITY_ERROR,
                        "invalid_baseline",
                        f"The always-on value {value!r} does not match any listed value for input {axis['label']!r}.",
                        axis_id=axis_id,
                    )
                )
                return None
            result[axis_id] = value
    return result


def _center(vector: Sequence[float]) -> tuple[list[float], float]:
    mean = sum(vector) / len(vector) if vector else 0.0
    return [value - mean for value in vector], mean


def _variance(centered: Sequence[float]) -> float:
    return sum(value * value for value in centered) / len(centered) if centered else 0.0


def _pearson(a: Sequence[float], b: Sequence[float]) -> float | None:
    centered_a, _ = _center(a)
    centered_b, _ = _center(b)
    var_a = _variance(centered_a)
    var_b = _variance(centered_b)
    if var_a <= 1e-15 or var_b <= 1e-15:
        return None
    dot = sum(x * y for x, y in zip(centered_a, centered_b, strict=True))
    return dot / math.sqrt(var_a * var_b * len(a) ** 2)


def _matrix_rank(columns: list[list[float]], tol: float = 1e-8) -> int:
    if not columns:
        return 0
    basis: list[list[float]] = []
    for column in columns:
        vector = list(column)
        norm = math.sqrt(sum(value * value for value in vector))
        if norm <= 1e-12:
            continue
        for q in basis:
            dot = sum(x * y for x, y in zip(vector, q, strict=True))
            vector = [x - dot * y for x, y in zip(vector, q, strict=True)]
        residual_norm = math.sqrt(sum(value * value for value in vector))
        if residual_norm > tol * max(1.0, norm):
            basis.append([value / residual_norm for value in vector])
    return len(basis)


def _solve_linear(matrix: list[list[float]], rhs: list[float]) -> list[float] | None:
    """Solve a small dense linear system with partial pivoting."""
    size = len(rhs)
    if size == 0:
        return []
    augmented = [list(matrix[row]) + [rhs[row]] for row in range(size)]
    for column in range(size):
        pivot_row = max(range(column, size), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot_row][column]) < 1e-12:
            return None
        if pivot_row != column:
            augmented[column], augmented[pivot_row] = augmented[pivot_row], augmented[column]
        pivot = augmented[column][column]
        for row in range(column + 1, size):
            factor = augmented[row][column] / pivot
            if factor == 0:
                continue
            for col in range(column, size + 1):
                augmented[row][col] -= factor * augmented[column][col]
    solution = [0.0] * size
    for row in range(size - 1, -1, -1):
        total = augmented[row][size] - sum(
            augmented[row][col] * solution[col] for col in range(row + 1, size)
        )
        solution[row] = total / augmented[row][row]
    return solution


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def nnls(rows: list[list[float]], target: list[float], tol: float = 1e-9, max_iter: int = 5000) -> list[float]:
    """Non-negative least squares (Lawson-Hanson active set)."""
    n = len(target)
    if n == 0 or not rows:
        return []
    m = len(rows[0])
    columns = [[rows[i][j] for i in range(n)] for j in range(m)]
    norms = [_dot(column, column) for column in columns]
    scale = max(1.0, max(norms) if norms else 1.0)
    ridge = 1e-10 * scale
    x = [0.0] * m
    passive: list[int] = []
    active: set[int] = set(range(m))

    def residual() -> list[float]:
        result = list(target)
        for j in passive:
            coeff = x[j]
            if coeff:
                column = columns[j]
                for i in range(n):
                    result[i] -= coeff * column[i]
        return result

    w = [_dot(columns[j], target) for j in range(m)]
    iterations = 0
    while active and iterations < max_iter:
        candidate = max(active, key=lambda j: w[j])
        if w[candidate] <= tol * max(1.0, abs(target[0]) + 1.0):
            break
        passive.append(candidate)
        active.remove(candidate)
        while passive and iterations < max_iter:
            iterations += 1
            size = len(passive)
            gram = [[0.0] * size for _ in range(size)]
            rhs = [0.0] * size
            for a in range(size):
                ja = passive[a]
                rhs[a] = _dot(columns[ja], target)
                for b in range(a, size):
                    value = _dot(columns[ja], columns[passive[b]])
                    if a == b:
                        value += ridge
                    gram[a][b] = value
                    gram[b][a] = value
            solution = _solve_linear(gram, rhs) or [0.0] * size
            if all(value > tol for value in solution):
                for position, j in enumerate(passive):
                    x[j] = solution[position]
                break
            alpha: float | None = None
            for position, j in enumerate(passive):
                if solution[position] <= tol:
                    denominator = x[j] - solution[position]
                    if denominator > 1e-15:
                        ratio = x[j] / denominator
                        if alpha is None or ratio < alpha:
                            alpha = ratio
            if alpha is None:
                alpha = 0.0
            for position, j in enumerate(passive):
                x[j] = x[j] + alpha * (solution[position] - x[j])
            remaining: list[int] = []
            for j in passive:
                if x[j] <= tol:
                    x[j] = 0.0
                    active.add(j)
                else:
                    remaining.append(j)
            passive = remaining
        if not passive:
            # Recompute active gradients and try the next candidate.
            current_residual = target
        else:
            current_residual = residual()
        w = [_dot(columns[j], current_residual) if j in active else 0.0 for j in range(m)]
    return [max(0.0, value) for value in x]


def _robust_fit(
    design: list[list[float]],
    target: list[float],
    *,
    iterations: int = 2,
) -> tuple[list[float], list[float], int]:
    """Fit with Huber reweighting. Returns (coefs, weights, outlier_count)."""
    n = len(target)
    weights = [1.0] * n
    coefficients: list[float] = []
    outliers = 0
    for iteration in range(iterations + 1):
        scaled_rows: list[list[float]] = []
        scaled_target: list[float] = []
        for row, value, weight in zip(design, target, weights, strict=True):
            root = math.sqrt(weight)
            scaled_rows.append([entry * root for entry in row])
            scaled_target.append(value * root)
        coefficients = nnls(scaled_rows, scaled_target)
        residuals = []
        for row, value in zip(design, target, strict=True):
            prediction = _dot(row, coefficients)
            residuals.append(value - prediction)
        abs_residuals = sorted(abs(value) for value in residuals)
        median = (
            abs_residuals[len(abs_residuals) // 2]
            if abs_residuals
            else 0.0
        )
        delta = max(3.0 * 1.4826 * median, 1.0)
        outliers = sum(1 for value in residuals if abs(value) > delta)
        if iteration == iterations:
            break
        new_weights = []
        for value in residuals:
            absolute = abs(value)
            new_weights.append(1.0 if absolute <= delta else delta / absolute)
        if abs(sum(new_weights) - sum(weights)) < 1e-9 and new_weights == weights:
            break
        weights = new_weights
    return coefficients, weights, outliers


def _error_metrics(predictions: Sequence[float], targets: Sequence[float]) -> dict[str, float | None]:
    count = len(targets)
    if count == 0:
        return {"rmse_w": None, "mae_w": None, "r2": None}
    errors = [prediction - target for prediction, target in zip(predictions, targets, strict=True)]
    mse = sum(error * error for error in errors) / count
    mae = sum(abs(error) for error in errors) / count
    mean_target = sum(targets) / count
    total_variance = sum((target - mean_target) ** 2 for target in targets)
    residual_variance = sum(error * error for error in errors)
    r2 = 1.0 - (residual_variance / total_variance) if total_variance > 1e-12 else None
    return {
        "rmse_w": math.sqrt(mse),
        "mae_w": mae,
        "r2": r2,
    }


def _axis_level_weights(
    axes: list[dict[str, Any]],
    windows: list[TrainingWindow],
) -> dict[str, dict[str, float]]:
    excitation: dict[str, dict[str, float]] = {
        axis["id"]: {str(level): 0.0 for level in axis["levels"]} for axis in axes
    }
    for window in windows:
        for axis in axes:
            options = _resolve_axis_options(axis, window.axis_values.get(axis["id"]))
            if options is None:
                continue
            for level, weight in options:
                excitation[axis["id"]][str(level)] += weight
    return excitation


def _confounded_axis_pairs(
    axes: list[dict[str, Any]],
    windows: list[TrainingWindow],
) -> list[dict[str, Any]]:
    pairs: list[dict[str, Any]] = []
    for first_index, first in enumerate(axes):
        for second in axes[first_index + 1 :]:
            first_values = [window.axis_values.get(first["id"]) for window in windows]
            second_values = [window.axis_values.get(second["id"]) for window in windows]
            first_distinct = {str(value) for value in first_values}
            second_distinct = {str(value) for value in second_values}
            if len(first_distinct) < 2 or len(second_distinct) < 2:
                continue
            mapping_f: dict[str, set[str]] = {}
            mapping_s: dict[str, set[str]] = {}
            for a, b in zip(first_values, second_values, strict=True):
                mapping_f.setdefault(str(a), set()).add(str(b))
                mapping_s.setdefault(str(b), set()).add(str(a))
            # A constant value on one side can break the reverse map on its own.
            # A bijection between the level strings means the axes are confounded.
            all_left = [next(iter(value)) for value in mapping_f.values() if len(value) == 1]
            all_right = [next(iter(value)) for value in mapping_s.values() if len(value) == 1]
            if (
                len(all_left) == len(mapping_f)
                and len(all_right) == len(mapping_s)
                and len(mapping_f) == len(mapping_s)
            ):
                pairs.append(
                    {
                        "axes": [first["id"], second["id"]],
                        "labels": [first["label"], second["label"]],
                        "reason": "one_to_one_levels",
                    }
                )
                continue
            # Numeric correlation check for correlated continuous controls.
            numeric_a = [to_float(value) for value in first_values]
            numeric_b = [to_float(value) for value in second_values]
            if all(value is not None for value in numeric_a) and all(value is not None for value in numeric_b):
                correlation = _pearson(numeric_a, numeric_b)  # type: ignore[arg-type]
                if correlation is not None and abs(correlation) > 0.995:
                    pairs.append(
                        {
                            "axes": [first["id"], second["id"]],
                            "labels": [first["label"], second["label"]],
                            "reason": "high_correlation",
                            "correlation": correlation,
                        }
                    )
    return pairs


def train_table_profile(
    config: Mapping[str, Any],
    windows: Sequence[TrainingWindow],
    *,
    dataset_diagnostics: Mapping[str, Any] | None = None,
    baseline_coordinate: Mapping[str, Any] | None = None,
    seed: int = 0,
    min_windows: int | None = None,
) -> TrainingResult:
    """Fit a proposed watts table over the profile's existing axis levels."""
    issues: list[ValidationIssue] = []
    diagnostics: dict[str, Any] = {
        "history": dict(dataset_diagnostics or {}),
        "sample_count": len(windows),
        "training_window_seconds": (
            windows[0].duration_seconds if windows else None
        ),
    }

    try:
        normalized = normalize_config(
            {
                "axes": config.get("axes") or [],
                "cells": config.get("cells") or {},
                "breakdown_axis_id": config.get("breakdown_axis_id"),
            }
        )
    except Exception as exc:
        issues.append(
            _issue(SEVERITY_ERROR, "invalid_config", f"The device profile needs fixing before learning from history: {exc}")
        )
        return TrainingResult("rejected", issues, diagnostics)

    axes: list[dict[str, Any]] = normalized["axes"]
    measured_cells = normalized["cells"]
    coordinates, keys, index_by_key = _grid_setup(axes)
    cell_count = len(coordinates)
    if cell_count > TRAINER_MAX_CELLS:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "too_many_cells",
                f"Learning from history supports up to {TRAINER_MAX_CELLS} combinations; this device profile has {cell_count}.",
                grid_size=cell_count,
            )
        )
        return TrainingResult("rejected", issues, diagnostics)

    baseline = _normalize_baseline(axes, baseline_coordinate, issues)
    if baseline is None:
        return TrainingResult("rejected", issues, diagnostics)
    baseline_key = canonical_cell_key(axes, baseline)
    baseline_index = index_by_key[baseline_key]
    diagnostics["baseline_coordinate"] = baseline

    valid_windows: list[TrainingWindow] = []
    grid_rows: list[list[float]] = []
    invalid_windows: dict[str, int] = {}
    negative_residual_windows = 0
    for window in sorted(windows, key=lambda item: item.start):
        if window.power_w is None or not math.isfinite(window.power_w):
            invalid_windows["missing_power"] = invalid_windows.get("missing_power", 0) + 1
            continue
        weights = _weights_for_values(axes, index_by_key, cell_count, window.axis_values)
        if weights is None:
            invalid_windows["invalid_axis_value"] = invalid_windows.get("invalid_axis_value", 0) + 1
            continue
        if window.power_w < 0:
            negative_residual_windows += 1
        valid_windows.append(window)
        grid_rows.append(weights)
    n = len(valid_windows)
    diagnostics["valid_sample_count"] = n
    diagnostics["invalid_windows"] = invalid_windows
    diagnostics["negative_residual_windows"] = negative_residual_windows

    required = min_windows if min_windows is not None else max(_DEFAULT_MIN_WINDOWS, min(cell_count + 1, 20))
    if n == 0 or n < required:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "insufficient_samples",
                f"Need at least {required} usable time windows; found {n}.",
                valid_windows=n,
                required=required,
            )
        )
        return TrainingResult("rejected", issues, diagnostics)

    target = [float(window.power_w) for window in valid_windows if window.power_w is not None]
    grid_columns = [[grid_rows[i][j] for i in range(n)] for j in range(cell_count)]
    excitation_weights = [sum(column) for column in grid_columns]
    excitation_counts = [sum(1 for value in column if value > 1e-9) for column in grid_columns]
    observed_indices = [index for index, value in enumerate(excitation_weights) if value > 1e-9]
    unobserved_cells = [
        coordinates[index] for index in range(cell_count) if excitation_weights[index] <= 1e-9
    ]
    diagnostics["excitation"] = {
        "cell_weights": {keys[index]: excitation_weights[index] for index in range(cell_count)},
        "cell_windows": {keys[index]: excitation_counts[index] for index in range(cell_count)},
        "unobserved_cells": unobserved_cells,
        "axis_levels": _axis_level_weights(axes, valid_windows),
    }

    observed_grid_columns = [grid_columns[index] for index in observed_indices]
    rank = _matrix_rank(observed_grid_columns)
    max_corr = 0.0
    for first in range(len(observed_grid_columns)):
        for second in range(first + 1, len(observed_grid_columns)):
            correlation = _pearson(observed_grid_columns[first], observed_grid_columns[second])
            if correlation is not None and abs(correlation) > max_corr:
                max_corr = abs(correlation)
    confounded_pairs = _confounded_axis_pairs(axes, valid_windows)
    diagnostics["collinearity"] = {
        "max_abs_correlation": max_corr,
        "rank": rank,
        "observed_cell_count": len(observed_indices),
        "rank_deficient": rank < len(observed_indices),
    }
    diagnostics["confounded_axes"] = confounded_pairs
    diagnostics["unobserved_levels"] = {
        axis_id: [level for level, weight in levels.items() if weight <= 1e-9]
        for axis_id, levels in diagnostics["excitation"]["axis_levels"].items()
    }
    diagnostics["unobserved_levels"] = {
        axis_id: levels
        for axis_id, levels in diagnostics["unobserved_levels"].items()
        if levels
    }

    if diagnostics["unobserved_levels"] or unobserved_cells:
        issues.append(
            _issue(
                SEVERITY_WARNING,
                "weak_excitation",
                "Some input values or combinations never occurred during this period.",
                unobserved_levels=diagnostics["unobserved_levels"],
                unobserved_cells=len(unobserved_cells),
            )
        )
    if confounded_pairs:
        issues.append(
            _issue(
                SEVERITY_WARNING,
                "confounded_axes",
                "Some inputs always changed together during this period, so their effects cannot be separated.",
                pairs=confounded_pairs,
            )
        )
    if diagnostics["collinearity"]["rank_deficient"]:
        issues.append(
            _issue(
                SEVERITY_WARNING,
                "collinearity",
                "The recorded states do not vary enough to determine every combination separately.",
                rank=rank,
                observed=len(observed_indices),
                max_abs_correlation=max_corr,
            )
        )

    # Context terms (elapsed time and/or duty) are optional nuisance columns.
    context_terms: list[dict[str, Any]] = []
    context_columns: list[list[float]] = []
    for name in ("elapsed_seconds", "duty"):
        raw_values = [getattr(window, name) for window in valid_windows]
        if all(value is None for value in raw_values):
            continue
        if any(value is None or not isinstance(value, (int, float)) for value in raw_values):
            diagnostics.setdefault("dropped_context_terms", []).append(
                {"name": name, "reason": "missing_values"}
            )
            continue
        numeric_values = [float(value) for value in raw_values if value is not None]
        centered, mean = _center(numeric_values)
        std = math.sqrt(_variance(centered)) if centered else 0.0
        if std <= 1e-12:
            diagnostics.setdefault("dropped_context_terms", []).append(
                {"name": name, "reason": "constant"}
            )
            continue
        scaled = [(value - mean) / std for value in numeric_values]
        max_context_corr = 0.0
        for column in observed_grid_columns:
            correlation = _pearson(scaled, column)
            if correlation is not None and abs(correlation) > max_context_corr:
                max_context_corr = abs(correlation)
        if max_context_corr > 0.98:
            diagnostics.setdefault("dropped_context_terms", []).append(
                {
                    "name": name,
                    "reason": "collinear_with_grid",
                    "max_abs_correlation": max_context_corr,
                }
            )
            continue
        context_terms.append({"name": name, "mean": mean, "std": std})
        context_columns.append(scaled)

    design: list[list[float]] = []
    for row_index in range(n):
        row = list(grid_rows[row_index])
        for column in context_columns:
            value = column[row_index]
            row.append(value)
            row.append(-value)
        design.append(row)

    def context_coefficients(coefficients: list[float]) -> list[dict[str, Any]]:
        result = []
        for offset, term in enumerate(context_terms):
            position = cell_count + 2 * offset
            signed_scaled = coefficients[position] - coefficients[position + 1]
            result.append(
                {
                    "name": term["name"],
                    "coefficient_w": signed_scaled,
                    "coefficient_raw_w": signed_scaled / term["std"] if term["std"] else None,
                    "mean": term["mean"],
                    "std": term["std"],
                }
            )
        return result

    rng = random.Random(seed)
    indices = list(range(n))
    holdout_count = max(1, n // 5) if n >= 6 else 0
    holdout_indices = set(rng.sample(indices, holdout_count)) if holdout_count else set()
    train_indices = [index for index in indices if index not in holdout_indices]

    grid_predictions = lambda coefficients: [  # noqa: E731
        sum(grid_rows[i][j] * coefficients[j] for j in range(cell_count)) for i in range(n)
    ]

    holdout_error: dict[str, Any] | None = None
    train_error: dict[str, Any] | None = None
    if holdout_indices and train_indices:
        train_design = [design[i] for i in train_indices]
        train_target = [target[i] for i in train_indices]
        train_coefficients, _weights, _outliers = _robust_fit(train_design, train_target)
        train_predictions_all = grid_predictions(train_coefficients)
        train_error = _error_metrics(
            [train_predictions_all[i] for i in train_indices],
            [target[i] for i in train_indices],
        )
        holdout_indices_sorted = sorted(holdout_indices)
        holdout_error = _error_metrics(
            [train_predictions_all[i] for i in holdout_indices_sorted],
            [target[i] for i in holdout_indices_sorted],
        )
    diagnostics["train_sample_count"] = len(train_indices)
    diagnostics["holdout_sample_count"] = len(holdout_indices)
    diagnostics["train_error"] = train_error
    diagnostics["holdout_error"] = holdout_error

    final_coefficients, _final_weights, outliers = _robust_fit(design, target)
    final_predictions = grid_predictions(final_coefficients)
    diagnostics["fit_error"] = _error_metrics(final_predictions, target)
    diagnostics["outliers_downweighted"] = outliers
    diagnostics["context_terms"] = context_coefficients(final_coefficients)

    grid_theta = [max(0.0, final_coefficients[j]) for j in range(cell_count)]
    baseline_observed = excitation_weights[baseline_index] > 1e-9
    background = grid_theta[baseline_index] if baseline_observed else None
    diagnostics["baseline_observed"] = baseline_observed
    diagnostics["background_w"] = background

    proposed_cells: dict[str, dict[str, Any]] = {}
    for index in observed_indices:
        proposed_cells[keys[index]] = make_cell([round(grid_theta[index], 6)])

    if not proposed_cells:
        issues.append(
            _issue(SEVERITY_ERROR, "no_excited_cells", "None of the combinations occurred during this period.")
        )
        diagnostics["context_terms"] = context_coefficients(final_coefficients)
        return TrainingResult("rejected", issues, diagnostics)

    # Compare the learned table with existing measured cells.
    comparison_entries: list[dict[str, Any]] = []
    for index, key in enumerate(keys):
        if key not in measured_cells:
            continue
        measured = to_float(measured_cells[key].get("watts")) if isinstance(measured_cells[key], Mapping) else None
        if measured is None:
            continue
        fitted = grid_theta[index]
        comparison_entries.append(
            {
                "coordinate": coordinates[index],
                "measured_w": measured,
                "fitted_w": fitted,
                "difference_w": fitted - measured,
            }
        )
    if comparison_entries:
        abs_diffs = [abs(entry["difference_w"]) for entry in comparison_entries]
        max_diff = max(abs_diffs)
        mean_diff = sum(abs_diffs) / len(abs_diffs)
        max_measured = max(abs(entry["measured_w"]) for entry in comparison_entries)
        diagnostics["measurement_comparison"] = {
            "count": len(comparison_entries),
            "mean_abs_difference_w": mean_diff,
            "max_abs_difference_w": max_diff,
            "entries": comparison_entries,
        }
        if max_diff > max(50.0, 0.5 * max_measured):
            issues.append(
                _issue(
                    SEVERITY_WARNING,
                    "measurement_mismatch",
                    "The learned values differ significantly from the measurements already entered.",
                    max_abs_difference_w=max_diff,
                    count=len(comparison_entries),
                )
            )
    else:
        diagnostics["measurement_comparison"] = {"count": 0, "entries": []}

    proposed_config = normalize_config(
        {
            "axes": axes,
            "cells": proposed_cells,
            "breakdown_axis_id": normalized.get("breakdown_axis_id"),
        }
    )
    diagnostics["proposed_cell_count"] = len(proposed_cells)

    return TrainingResult(
        status="proposed",
        issues=issues,
        diagnostics=diagnostics,
        proposed_config=proposed_config,
        proposed_cells=proposed_cells,
        background_w=background,
    )
