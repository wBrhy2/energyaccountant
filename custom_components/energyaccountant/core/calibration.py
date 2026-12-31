"""Pure bounded calibration proposals for estimator providers.

EnergyAccountant never calculates the provider's COP or thermal model. It
gathers reference evidence where the source is distinguishable, asks the
provider model for the relative effect of candidate parameter values through a
supplied response callable, and produces a bounded, shrunk proposal. Nothing
is applied here; accepted calibration is persisted and applied by the runtime.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from .schema import SEVERITY_ERROR, SEVERITY_WARNING, ValidationIssue
from .units import to_float


@dataclass(frozen=True)
class ParameterSpec:
    name: str
    default: float
    minimum: float
    maximum: float
    shrinkage: float = 0.5
    description: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "default": self.default,
            "min": self.minimum,
            "max": self.maximum,
            "shrinkage": self.shrinkage,
            "description": self.description,
        }


@dataclass(frozen=True)
class EvidenceSample:
    timestamp: float
    predicted_power_w: float | None
    observed_power_w: float | None
    usable: bool = True
    excluded_reason: str | None = None
    mode: str | None = None
    confidence: str | None = None
    model_version: str | None = None
    contract_version: int | None = None
    calibration_generation: int | None = None
    conditions: dict[str, Any] = field(default_factory=dict)
    reference_power_w: float | None = None
    other_power_w: float | None = None

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> EvidenceSample:
        contract = raw.get("contract_version")
        generation = raw.get("calibration_generation")
        return cls(
            timestamp=float(raw.get("timestamp", 0.0) or 0.0),
            predicted_power_w=to_float(raw.get("predicted_power_w")),
            observed_power_w=to_float(raw.get("observed_power_w")),
            usable=bool(raw.get("usable", True)),
            excluded_reason=raw.get("excluded_reason") if isinstance(raw.get("excluded_reason"), str) else None,
            mode=raw.get("mode") if isinstance(raw.get("mode"), str) else None,
            confidence=raw.get("confidence") if isinstance(raw.get("confidence"), str) else None,
            model_version=(
                str(raw.get("model_version")) if raw.get("model_version") is not None else None
            ),
            contract_version=(
                int(contract)
                if isinstance(contract, int) and not isinstance(contract, bool)
                else None
            ),
            calibration_generation=(
                int(generation)
                if isinstance(generation, int) and not isinstance(generation, bool)
                else None
            ),
            conditions=dict(raw.get("conditions") or {}),
            reference_power_w=to_float(raw.get("reference_power_w")),
            other_power_w=to_float(raw.get("other_power_w")),
        )


@dataclass
class CalibrationResult:
    status: str
    issues: list[ValidationIssue] = field(default_factory=list)
    diagnostics: dict[str, Any] = field(default_factory=dict)
    proposed_parameters: dict[str, float] | None = None
    current_parameters: dict[str, float] | None = None

    @property
    def proposed(self) -> bool:
        return self.status == "proposed" and self.proposed_parameters is not None

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "issues": [issue.as_dict() for issue in self.issues],
            "diagnostics": self.diagnostics,
            "proposed_parameters": self.proposed_parameters,
            "current_parameters": self.current_parameters,
        }


def _issue(severity: str, code: str, message: str, **context: Any) -> ValidationIssue:
    return ValidationIssue(severity, code, message, context)


def parse_parameters_schema(
    parameters: Mapping[str, Any] | None,
) -> tuple[dict[str, ParameterSpec] | None, list[ValidationIssue]]:
    """Parse a provider parameter schema with bounds and shrinkage rules."""
    issues: list[ValidationIssue] = []
    if not isinstance(parameters, Mapping) or not parameters:
        return None, [
            _issue(SEVERITY_ERROR, "no_calibration_schema", "Provider declares no calibration parameters.")
        ]
    specs: dict[str, ParameterSpec] = {}
    for name, raw in parameters.items():
        if not isinstance(name, str) or not name.strip():
            issues.append(_issue(SEVERITY_ERROR, "invalid_calibration_schema", "Parameter name is invalid."))
            continue
        if not isinstance(raw, Mapping):
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_calibration_schema",
                    f"Parameter {name!r} spec must be an object.",
                    parameter=name,
                )
            )
            continue
        minimum = to_float(raw.get("min"))
        maximum = to_float(raw.get("max"))
        default = to_float(raw.get("default", minimum if minimum is not None else 0.0))
        if minimum is None or maximum is None or default is None:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_calibration_schema",
                    f"Parameter {name!r} needs numeric default, min and max.",
                    parameter=name,
                )
            )
            continue
        if minimum > maximum:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_calibration_schema",
                    f"Parameter {name!r} has min greater than max.",
                    parameter=name,
                )
            )
            continue
        if not (minimum <= default <= maximum):
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_calibration_schema",
                    f"Parameter {name!r} default is outside its bounds.",
                    parameter=name,
                )
            )
            continue
        shrinkage_raw = raw.get("shrinkage", 0.5)
        shrinkage = to_float(shrinkage_raw)
        if shrinkage is None:
            shrinkage = 0.5
        shrinkage = min(max(shrinkage, 0.0), 1.0)
        description = raw.get("description") if isinstance(raw.get("description"), str) else None
        specs[name] = ParameterSpec(
            name=name,
            default=default,
            minimum=minimum,
            maximum=maximum,
            shrinkage=shrinkage,
            description=description,
        )
    if any(issue.severity == SEVERITY_ERROR for issue in issues):
        return None, issues
    return specs, issues


def validate_parameters(
    parameters_schema: Mapping[str, Any] | None,
    values: Mapping[str, Any] | None,
    *,
    base: Mapping[str, Any] | None = None,
    require_all: bool = False,
) -> tuple[dict[str, float] | None, list[ValidationIssue]]:
    """Validate calibration values against provider bounds without clamping."""
    specs, issues = parse_parameters_schema(parameters_schema)
    if specs is None:
        return None, issues
    values = values if isinstance(values, Mapping) else {}
    base = base if isinstance(base, Mapping) else {}
    unknown = [key for key in values if key not in specs]
    if unknown:
        issues.append(
            _issue(
                SEVERITY_ERROR,
                "unknown_parameter",
                f"Unknown calibration parameter(s): {', '.join(sorted(str(key) for key in unknown))}.",
                parameters=sorted(str(key) for key in unknown),
            )
        )
    result: dict[str, float] = {}
    for name, spec in specs.items():
        if name in values:
            raw_value = values[name]
        elif name in base:
            raw_value = base[name]
        elif require_all:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "missing_parameter",
                    f"Calibration parameter {name!r} is required.",
                    parameter=name,
                )
            )
            continue
        else:
            raw_value = spec.default
        if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
            number = to_float(raw_value)
        else:
            number = to_float(raw_value)
        if number is None or not math.isfinite(number):
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "invalid_parameter_value",
                    f"Calibration parameter {name!r} must be a finite number.",
                    parameter=name,
                    value=raw_value,
                )
            )
            continue
        if number < spec.minimum or number > spec.maximum:
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "parameter_out_of_bounds",
                    f"Calibration parameter {name!r} value {number} is outside [{spec.minimum}, {spec.maximum}].",
                    parameter=name,
                    value=number,
                    minimum=spec.minimum,
                    maximum=spec.maximum,
                )
            )
            continue
        result[name] = float(number)
    if any(issue.severity == SEVERITY_ERROR for issue in issues):
        return None, issues
    return result, issues


def _iso(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, UTC).isoformat()


def _ratio_bounds(
    specs: Mapping[str, ParameterSpec],
    response: Callable[[Mapping[str, float]], float | None],
) -> tuple[float | None, float | None]:
    values: list[float] = []
    low = {name: spec.minimum for name, spec in specs.items()}
    high = {name: spec.maximum for name, spec in specs.items()}
    for candidate in (low, high):
        ratio = response(candidate)
        if ratio is not None and ratio > 0 and math.isfinite(ratio):
            values.append(float(ratio))
    if not values:
        return None, None
    return min(values), max(values)


def _optimize_parameters(
    specs: Mapping[str, ParameterSpec],
    current: Mapping[str, float],
    target_ratio: float,
    response: Callable[[Mapping[str, float]], float | None],
    *,
    max_evaluations: int = 80,
) -> tuple[dict[str, float], float | None, int]:
    cache: dict[tuple[tuple[str, float], ...], float | None] = {}
    evaluations = 0

    def evaluate(values: Mapping[str, float]) -> float | None:
        nonlocal evaluations
        key = tuple((name, round(float(values[name]), 9)) for name in sorted(specs))
        if key in cache:
            return cache[key]
        if evaluations >= max_evaluations:
            return None
        evaluations += 1
        ratio = response(values)
        if ratio is None or not math.isfinite(ratio) or ratio <= 0:
            cache[key] = None
            return None
        cache[key] = float(ratio)
        return cache[key]

    best = dict(current)
    best_ratio = evaluate(best)
    best_error = abs(best_ratio - target_ratio) if best_ratio is not None else float("inf")

    for _pass in range(3):
        improved = False
        for spec in specs.values():
            grid = [spec.minimum + (spec.maximum - spec.minimum) * step / 8.0 for step in range(9)]
            if current[spec.name] not in grid:
                grid.append(current[spec.name])
            for candidate_value in sorted(set(grid)):
                if evaluations >= max_evaluations:
                    break
                trial = dict(best)
                trial[spec.name] = float(candidate_value)
                ratio = evaluate(trial)
                if ratio is None:
                    continue
                error = abs(ratio - target_ratio)
                if error < best_error - 1e-9:
                    best = trial
                    best_ratio = ratio
                    best_error = error
                    improved = True
        if not improved or evaluations >= max_evaluations:
            break

    # Local refinement around the best point for each parameter.
    for spec in specs.values():
        if evaluations >= max_evaluations:
            break
        span = (spec.maximum - spec.minimum) / 8.0
        low = max(spec.minimum, best[spec.name] - span)
        high = min(spec.maximum, best[spec.name] + span)
        for step in range(5):
            if evaluations >= max_evaluations:
                break
            candidate_value = low + (high - low) * step / 4.0
            trial = dict(best)
            trial[spec.name] = float(candidate_value)
            ratio = evaluate(trial)
            if ratio is None:
                continue
            error = abs(ratio - target_ratio)
            if error < best_error - 1e-9:
                best = trial
                best_ratio = ratio
                best_error = error

    return best, best_ratio, evaluations


def propose_calibration(
    parameters_schema: Mapping[str, Any] | None,
    *,
    current_parameters: Mapping[str, Any] | None,
    current_generation: int,
    evidence: Sequence[EvidenceSample],
    model_version: str | None,
    contract_version: int | None,
    response_ratio: Callable[[Mapping[str, float]], float | None],
    min_evidence_samples: int = 3,
    min_predicted_power_w: float = 25.0,
    max_ratio_deviation: float = 4.0,
) -> CalibrationResult:
    """Produce a bounded, shrunk calibration proposal from evidence."""
    diagnostics: dict[str, Any] = {
        "model_version": model_version,
        "contract_version": contract_version,
        "current_generation": current_generation,
    }
    specs, schema_issues = parse_parameters_schema(parameters_schema)
    if specs is None:
        return CalibrationResult("rejected", schema_issues, diagnostics)
    current, current_issues = validate_parameters(
        parameters_schema, current_parameters, require_all=False
    )
    if current is None:
        return CalibrationResult("rejected", current_issues, diagnostics)
    diagnostics["current_parameters"] = dict(current)
    diagnostics["schema_parameters"] = {name: spec.as_dict() for name, spec in specs.items()}
    diagnostics["bounds"] = {name: [spec.minimum, spec.maximum] for name, spec in specs.items()}

    baseline_ratio = response_ratio(current)
    if baseline_ratio is None or not math.isfinite(baseline_ratio) or baseline_ratio <= 0:
        issues = [
            _issue(
                SEVERITY_ERROR,
                "provider_response_failed",
                "The provider model did not return a usable response for the current parameters.",
            )
        ]
        return CalibrationResult("rejected", issues, diagnostics)
    diagnostics["response_at_current"] = baseline_ratio

    excluded: Counter[str] = Counter()
    used: list[EvidenceSample] = []
    for sample in evidence:
        if not sample.usable:
            excluded[sample.excluded_reason or "unusable"] += 1
            continue
        if sample.model_version is not None and model_version is not None and sample.model_version != model_version:
            excluded["model_version_mismatch"] += 1
            continue
        if (
            sample.contract_version is not None
            and contract_version is not None
            and sample.contract_version != contract_version
        ):
            excluded["contract_version_mismatch"] += 1
            continue
        if sample.calibration_generation is not None and sample.calibration_generation != current_generation:
            excluded["generation_mismatch"] += 1
            continue
        if sample.predicted_power_w is None or sample.observed_power_w is None:
            excluded["incomplete_coverage"] += 1
            continue
        if sample.predicted_power_w < min_predicted_power_w:
            excluded["below_min_power"] += 1
            continue
        if sample.observed_power_w <= 0:
            excluded["nonpositive_observed"] += 1
            continue
        ratio = sample.observed_power_w / sample.predicted_power_w
        if ratio <= 0 or ratio > max_ratio_deviation or ratio < 1.0 / max_ratio_deviation:
            excluded["unexplained_change"] += 1
            continue
        used.append(sample)

    if len(used) < min_evidence_samples:
        issues = [
            _issue(
                SEVERITY_ERROR,
                "insufficient_evidence",
                f"Need at least {min_evidence_samples} usable evidence samples; found {len(used)}.",
                usable=len(used),
                excluded=dict(excluded),
            )
        ]
        if excluded.get("model_version_mismatch") or excluded.get("contract_version_mismatch"):
            issues.append(
                _issue(
                    SEVERITY_ERROR,
                    "version_mismatch",
                    "Evidence was recorded under a different provider contract or model version.",
                    excluded=dict(excluded),
                )
            )
        diagnostics["evidence"] = {"total_samples": len(evidence), "usable_samples": len(used), "excluded": dict(excluded)}
        return CalibrationResult("rejected", issues, diagnostics)

    # Robust outlier removal on log ratios using MAD.
    ratios: list[float] = []
    for sample in used:
        if sample.predicted_power_w and sample.observed_power_w is not None:
            ratios.append(sample.observed_power_w / sample.predicted_power_w)
    log_ratios = sorted(math.log(ratio) for ratio in ratios)
    median_log = log_ratios[len(log_ratios) // 2]
    deviations = sorted(abs(value - median_log) for value in log_ratios)
    mad = deviations[len(deviations) // 2]
    threshold = 3.0 * 1.4826 * mad if mad > 0 else 0.25
    filtered: list[EvidenceSample] = []
    for sample in used:
        assert sample.predicted_power_w is not None and sample.observed_power_w is not None
        ratio = sample.observed_power_w / sample.predicted_power_w
        if abs(math.log(ratio) - median_log) > max(threshold, 0.25):
            excluded["outlier_window"] += 1
            continue
        filtered.append(sample)
    used = filtered
    if len(used) < min_evidence_samples:
        issues = [
            _issue(
                SEVERITY_ERROR,
                "insufficient_evidence",
                "Too few usable evidence samples remain after outlier filtering.",
                usable=len(used),
                excluded=dict(excluded),
            )
        ]
        diagnostics["evidence"] = {"total_samples": len(evidence), "usable_samples": len(used), "excluded": dict(excluded)}
        return CalibrationResult("rejected", issues, diagnostics)

    numerator = sum(
        (sample.predicted_power_w or 0.0) * (sample.observed_power_w or 0.0) for sample in used
    )
    denominator = sum((sample.predicted_power_w or 0.0) ** 2 for sample in used)
    target_ratio = numerator / denominator if denominator > 0 else baseline_ratio

    achievable_low, achievable_high = _ratio_bounds(specs, response_ratio)
    if achievable_low is not None and achievable_high is not None:
        margin_low = achievable_low * 0.9
        margin_high = achievable_high * 1.1
        if target_ratio < margin_low or target_ratio > margin_high:
            issues = [
                _issue(
                    SEVERITY_ERROR,
                    "unexplained_change",
                    "The observed household difference exceeds what the declared calibration bounds can explain; it is not treated as efficiency evidence.",
                    observed_scale_ratio=target_ratio,
                    achievable_ratio_range=[achievable_low, achievable_high],
                )
            ]
            diagnostics["observed_scale_ratio"] = target_ratio
            diagnostics["achievable_ratio_range"] = [achievable_low, achievable_high]
            diagnostics["evidence"] = {
                "total_samples": len(evidence),
                "usable_samples": len(used),
                "excluded": dict(excluded),
            }
            return CalibrationResult("rejected", issues, diagnostics)

    best_parameters, best_ratio, evaluations = _optimize_parameters(
        specs, current, target_ratio, response_ratio
    )
    diagnostics["optimizer_evaluations"] = evaluations
    diagnostics["pre_shrink_parameters"] = dict(best_parameters)
    diagnostics["observed_scale_ratio"] = target_ratio
    diagnostics["achievable_ratio_range"] = (
        [achievable_low, achievable_high] if achievable_low is not None and achievable_high is not None else None
    )

    shrinkages: dict[str, float] = {}
    proposed: dict[str, float] = {}
    for name, spec in specs.items():
        shrink = spec.shrinkage
        shrinkages[name] = shrink
        value = current[name] + shrink * (best_parameters[name] - current[name])
        # Bound safety and "small corrections" step cap.
        maximum_step = (spec.maximum - spec.minimum) * 0.25
        step = value - current[name]
        if abs(step) > maximum_step:
            value = current[name] + math.copysign(maximum_step, step)
        proposed[name] = min(max(value, spec.minimum), spec.maximum)
    validated, proposed_issues = validate_parameters(
        parameters_schema, proposed, require_all=True
    )
    if validated is None or any(issue.severity == SEVERITY_ERROR for issue in proposed_issues):
        return CalibrationResult("rejected", proposed_issues, diagnostics)
    diagnostics["proposed_parameters"] = dict(validated)
    diagnostics["shrinkage"] = shrinkages

    result_issues: list[ValidationIssue] = []
    if excluded:
        result_issues.append(
            _issue(
                SEVERITY_WARNING,
                "evidence_excluded",
                "Some evidence samples were excluded from calibration fitting.",
                excluded=dict(excluded),
            )
        )
    if all(abs(validated[name] - current[name]) < 1e-6 for name in specs):
        result_issues.append(
            _issue(
                SEVERITY_WARNING,
                "no_meaningful_change",
                "The evidence does not support a meaningful calibration change within bounds.",
            )
        )
        diagnostics["evidence"] = {
            "total_samples": len(evidence),
            "usable_samples": len(used),
            "excluded": dict(excluded),
        }
        return CalibrationResult("rejected", result_issues, diagnostics)

    conditions = _summarize_conditions(used, evidence, excluded, current_generation, model_version, contract_version)
    diagnostics["evidence"] = conditions
    diagnostics["response_at_best"] = best_ratio
    diagnostics["best_fit_error"] = (
        abs(best_ratio - target_ratio) if best_ratio is not None else None
    )
    diagnostics["within_bounds"] = True
    diagnostics["certainty_note"] = (
        "Proposal is shrunk toward the current calibration; certainty is lower outside "
        "the observed modes, part-load and delivered-output ranges."
    )
    return CalibrationResult(
        status="proposed",
        issues=result_issues,
        diagnostics=diagnostics,
        proposed_parameters=validated,
        current_parameters=current,
    )


def _range(values: Sequence[float]) -> dict[str, float] | None:
    if not values:
        return None
    return {"min": min(values), "max": max(values), "mean": sum(values) / len(values)}


def _summarize_conditions(
    used: Sequence[EvidenceSample],
    all_samples: Sequence[EvidenceSample],
    excluded: Mapping[str, int],
    current_generation: int,
    model_version: str | None,
    contract_version: int | None,
) -> dict[str, Any]:
    modes = Counter(sample.mode or "unknown" for sample in used)
    confidences = Counter(sample.confidence or "unknown" for sample in used)
    part_loads = [
        value
        for sample in used
        if isinstance(sample.conditions.get("part_load"), (int, float))
        for value in [float(sample.conditions["part_load"])]
    ]
    delivered = [
        value
        for sample in used
        if isinstance(sample.conditions.get("delivered_w"), (int, float))
        for value in [float(sample.conditions["delivered_w"])]
    ]
    predicted = [sample.predicted_power_w for sample in used if sample.predicted_power_w is not None]
    observed = [sample.observed_power_w for sample in used if sample.observed_power_w is not None]
    ratios = [
        sample.observed_power_w / sample.predicted_power_w
        for sample in used
        if sample.predicted_power_w and sample.observed_power_w is not None
    ]
    timestamps = [sample.timestamp for sample in used]
    return {
        "total_samples": len(all_samples),
        "used_samples": len(used),
        "excluded_samples": dict(excluded),
        "period_start": _iso(min(timestamps)) if timestamps else None,
        "period_end": _iso(max(timestamps)) if timestamps else None,
        "calibration_generation": current_generation,
        "model_version": model_version,
        "contract_version": contract_version,
        "conditions": {
            "modes": dict(modes),
            "confidence": dict(confidences),
            "predicted_power_w": _range(predicted),
            "observed_power_w": _range(observed),
            "ratio": _range(ratios),
            "part_load": _range(part_loads),
            "delivered_w": _range(delivered),
            "reference_available": True,
            "single_source_distinguishable": True,
        },
    }
