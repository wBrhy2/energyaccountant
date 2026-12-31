# EnergyAccountant

EnergyAccountant is a Home Assistant custom integration that maps arbitrary device states and measured readings to estimated electrical power, integrates that power into Energy-dashboard-ready energy sensors, and keeps everything as versioned configurations and totals.

This repository implements all four phases of the initial plan: table profiles and accounting, external energy providers, estimator providers (ThermalAccountant adapter), whole-house reference settings, live residual, diagnostic sensors, period reconciliation, the table profile trainer with proposed revisions and approval, and bounded feedback calibration for estimator providers with declared parameters.

Profile examples are included below.

## Features

- Table profiles with one or more numeric or categorical axes.
- External energy providers: read-only references to external power and/or energy sensors, or explicit own-energy mode that accrues an EnergyAccountant-owned energy sensor from an external power sensor. Supplying an external energy sensor and own-energy accrual at the same time is rejected.
- Estimator provider adapter for ThermalAccountant through its versioned `hass.data["thermalaccountant"]["electrical_estimator"]` contract. No ThermalAccountant code is imported.
- Physical-source accounting: one series per provider source ID, with model version, contract version, calibration generation, and interval metadata recorded.
- Whole-house reference settings, live residual with incomplete-coverage reporting and missing profile list, diagnostic sensors, and period reconciliation over recorder statistics with coverage, shares, and gaps.
- Trainer: recorder history resampling, constrained non-negative multilinear fitting, robust outlier downweighting, excitation/collinearity/confounding diagnostics, measurement comparison, and proposed revisions that require explicit approval.
- Feedback calibration: bounded estimator parameter proposals from reference evidence, provider-model response evaluation, shrinkage and step caps, explicit approval, persisted generations, and resend after provider reloads.
- Versioned release pipeline: manifest.json is the single version source; `vX.Y.Z` tags gate the manual GitHub mirror job.
- Piecewise-linear and multilinear interpolation over measured watts grids, clamped outside the measured range. No extrapolation.
- Categorical axes with exact state matching and an optional categorical breakdown axis.
- Canonical cell storage, so reordering axes or levels does not change measurements.
- Power sensors in W (`device_class: power`, `state_class: measurement`) and energy sensors in kWh (`device_class: energy`, `state_class: total_increasing`) owned by EnergyAccountant.
- Event-driven interval integration using monotonic elapsed time, a periodic tick for stable loads, and a clean interval close on missing inputs, unload, or shutdown.
- Totals restored from storage; accrual starts only after valid input is available again.
- Deliberate energy reset creates a new recorded accounting generation.
- Revision history with effective timestamps for every config change; name, enabled state, and organization metadata edits do not create revisions.
- Sidebar panel with profile listing, editing, generated measurement grid, multiple readings averaged per cell, generated measurement plan, validation, live preview, breakdown selection, revision viewing, and generation history.
- Versioned Store document with a migration entry point and diagnostics endpoint.

## Non-goals for this phase

- No device control or actuation. EnergyAccountant only observes states and reads sensors.
- No automatic application of learned values or calibration.
- No backfill or statistics import yet. Revisions and effective dates are kept so it can be added later.
- No automatic assignment of residual energy to loads.
- ThermalAccountant is not imported or required.

## Installation

Copy `custom_components/energyaccountant` into your Home Assistant `custom_components` directory, restart Home Assistant, then add the integration from **Settings > Devices & services > Add integration > EnergyAccountant**. The integration is a single-instance hub; profiles are managed from the **EnergyAccountant** sidebar panel.

HACS metadata is in `hacs.json` at the repository root.

## Table profiles

A table profile produces power for one load. It has a stable UUID, name, enabled flag, organization metadata (area, device, target entity), revision, effective time, timestamps, and a list of revisions. Identity never depends on organization metadata.

Profile config has three parts:

- `axes`: one to four axes. Each axis has a stable `id`, `label`, `kind` (`numeric` or `categorical`), `source_entity`, optional `attribute`, optional `unit` label, and `levels`.
  - Numeric levels are sorted finite numbers. Values between levels interpolate linearly; values outside the measured range clamp to the endpoint. One numeric axis is piecewise-linear; several numeric axes use multilinear interpolation across the containing cell corners.
  - Categorical levels are an explicit ordered list of exact strings. The input must match a level exactly.
- `cells`: measured watts for grid coordinates. A cell stores one or more non-negative readings and the averaged watts value. Sparse cells are allowed; a missing corner makes an interpolation that needs it unavailable and is reported in validation and live status.
- `breakdown_axis_id`: optional ID of a categorical axis. When selected, EnergyAccountant creates one energy sensor per level plus an Unattributed child sensor.

Limits: at most 4 axes, 32 levels per axis, 1024 grid cells. Grids above 256 cells show a warning in validation, and the panel asks for confirmation before generating a large grid.

### Example: on/off pump

```json
{
  "axes": [
    {
      "id": "state",
      "label": "State",
      "kind": "categorical",
      "source_entity": "switch.pump",
      "levels": ["off", "on"]
    }
  ],
  "cells": [
    {"coordinate": {"state": "off"}, "watts": 0},
    {"coordinate": {"state": "on"}, "readings": [950, 1020, 1010]}
  ],
  "breakdown_axis_id": null
}
```

### Example: dimmer

```json
{
  "axes": [
    {
      "id": "brightness",
      "label": "Brightness",
      "kind": "numeric",
      "source_entity": "light.lamp",
      "attribute": "brightness",
      "levels": [0, 100, 200]
    }
  ],
  "cells": [
    {"coordinate": {"brightness": 0}, "watts": 0},
    {"coordinate": {"brightness": 100}, "readings": [8, 12]},
    {"coordinate": {"brightness": 200}, "watts": 25}
  ],
  "breakdown_axis_id": null
}
```

## Energy calculation and sensors

For every table profile EnergyAccountant creates a virtual device with:

- Power sensor in W, `device_class: power`, `state_class: measurement`.
- Energy sensor in kWh, `device_class: energy`, `state_class: total_increasing`.

Accounting rules:

- Internal energy is stored in Wh and published in kWh.
- Accumulation uses elapsed monotonic seconds and the preceding interval's power.
- On a power change the previous interval accrues to the change instant before the new power applies.
- A 60 second tick accrues stable loads and keeps long-term statistics current.
- Missing, unknown, unavailable, non-numeric, or unmatched inputs close the interval with no energy added. A later valid state starts a new interval; downtime is never bridged.
- On unload or shutdown the open interval accrues to the current instant and is persisted immediately.
- On startup totals restore and no energy accrues until valid state is available.
- Accidental decreases are not possible. The panel's Reset energy total creates a new accounting generation and records the closed generation and its total in generation history.
- Energy sensors are published only for EnergyAccountant-owned profiles. Entity unique IDs derive from the profile UUID (and axis ID plus level for breakdown sensors), so renaming a profile or changing area metadata changes labels only.

### Breakdown sensors

A breakdown exists only for the selected categorical axis. Its children are one energy sensor per level plus `Unattributed`. The sum of all children including Unattributed equals the parent total.

- Energy accrued before a breakdown is selected goes to Unattributed.
- Switching to another breakdown axis moves all previously accrued energy into the new axis's Unattributed bucket.
- Removing a level folds its total into Unattributed; adding a level starts it at zero.

Adding both the parent energy sensor and its breakdown children to the Energy dashboard double counts. Add either the parent or the children, not both.

## Sidebar panel

The panel is plain static JavaScript with no build step. It supports:

- Profile list with live power, energy, generation, and validation status.
- Create, edit, enable/disable, and delete profiles.
- Axis editor with source entity, attribute, kind, and ordered levels.
- Measurement grid generated from axis levels and rebuilt when axes change. Enter comma-separated watt readings per cell; multiple readings are averaged.
- Generated measurement plan listing unmeasured coordinates and the source entity levels to set.
- Validation report covering axis/cell/grid errors, large-grid warnings, and missing corners.
- Live preview of evaluated power or unavailable reason with resolved inputs and missing corners.
- Breakdown axis selection, revision snapshots, and generation history.

## Providers, residual, and period reconciliation

### External energy providers

- `read_only` mode requires an external energy entity and may optionally reference an external power entity. EnergyAccountant creates no owned sensor or virtual device and never duplicates the external energy total. The supplied external energy series is used for reconciliation.
- `own_energy` mode requires an external power entity and no external energy entity. EnergyAccountant owns a new energy sensor accrued from the external power; the external power sensor remains the live power reference. The ownership is shown in the profile payload and panel.
- Power and energy units are read from the entity unit attribute (`W`, `kW`, `Wh`, `kWh`) or an optional configured override, then converted to internal W and Wh.
- Ordinary external providers do not accept model calibration.

### Estimator providers (ThermalAccountant adapter)

- The adapter reads only the versioned contract at `hass.data["thermalaccountant"]["electrical_estimator"]` with `estimate_sources()` and `calibration_schema`.
- Contract version 1 and the declared model version are checked. Missing providers, missing model versions, contract mismatches, missing source IDs, and missing estimate inputs make the profile unavailable and close the interval.
- A known off estimate is zero watts. Missing inputs mean no estimate.
- Estimates are polled every 10 seconds. Only intervals bounded by valid estimates at both polls accrue energy. Missing samples, provider reloads, restarts, and unavailable providers create gaps without invented energy.
- A compressor group or standalone exterior unit is one physical source. Rooms never define accounting identity. Duplicate source entries are deduplicated by source ID.
- A disappearing source stops accruing and retains its total. A new source ID starts a new series; totals are never transferred or redistributed automatically.
- Accepted calibration parameters and generation live in EnergyAccountant storage; future calibration changes apply prospectively and leave historical totals untouched.

### Reference and residual

- Settings select a reference power entity and a reference energy entity.
- Live residual is reference power minus the sum of available modeled loads. If any enabled load is unavailable, residual is marked incomplete and lists the missing profiles with their reasons. The reference observes and validates only; residual energy is never assigned to profiles.
- Diagnostic sensors on the EnergyAccountant hub device expose reference power, modeled power, residual power, and residual status.

### Period reconciliation

- Compares hourly recorder statistics for the reference energy entity and each enabled profile's energy entity.
- Handles cumulative resets and missing change columns by falling back to cumulative state with reset detection.
- Reports reference and profile totals, coverage ratios, shares of reference and modeled totals, gaps, resets, and a missing-statistics list. Missing statistics stay missing and are never treated as zero.
- Available through the `energyaccountant/reconcile_period` websocket command and the panel.

## Trainer

The trainer belongs to EnergyAccountant because it needs profiles, residual calculations, history, and revisions.

- Data acquisition is separate from fitting: `history_loader.py` queries recorder state history, `core/history.py` resamples it into fixed multi-minute windows with stable axis states, and `core/trainer.py` consumes only window objects. Another history source can replace the recorder loader without touching the fitter.
- Reference energy history (or reference power history when no reference energy is configured) is reduced per window and other enabled profiles' energy histories are subtracted as residual loads. Cumulative resets are handled.
- The model uses the same multilinear grid basis as runtime evaluation: categorical levels become active indicators and numeric levels become piecewise-linear level terms. Optional elapsed-time and duty terms are supported as context columns and are dropped when collinear with the grid.
- Fitting is constrained to non-negative watts per cell with a Lawson-Hanson NNLS solver and Huber robust reweighting. The baseline/off corner reports the background level.
- Diagnostics report sample count, valid/excluded windows, excitation per cell and axis level, collinearity and rank, confounded axis pairs, background level, fit and holdout error (RMSE, MAE, R2), context terms, outlier count, and comparison against existing measured cells.
- Weak excitation, unobserved levels or cells, confounded axes, collinearity, and measurement mismatches produce warnings. Too few valid windows, no reference, invalid baseline, or other missing data reject the fit. No proposal is applied automatically.
- A successful fit becomes a stored proposal. Explicit approval creates a new profile revision; prior revisions remain available for history and future backfill. Rejected proposals are recorded and never applied.

## Feedback calibration

Feedback calibration is separate from the trainer. It adjusts declared parameters of an existing physical estimator provider; it never creates table formulas or recalculates historical totals.

- Evidence is recorded periodically only when the reference power is available, all other enabled loads are available, the source has a valid estimate, and no other estimator source changed at the same time. Periods without a usable baseline or with concurrent source changes are excluded.
- The reference validates and observes; residual energy is never assigned to loads.
- The provider schema supplies parameter bounds, defaults, and optional shrinkage. EnergyAccountant does not calculate the provider's COP or thermal model. It asks the provider model how candidate parameters alter its current estimate through a temporary preview that restores the accepted baseline immediately.
- Fitting filters unusable, version-mismatched, generation-mismatched, incomplete, and outlier samples; large unexplained household changes outside the achievable response bounds are rejected rather than treated as efficiency evidence.
- Proposals apply provider bounds, shrinkage toward the current calibration, and a small-correction step cap. They report the evidence conditions that support them: period, modes, confidence, part-load and delivered ranges, predicted/observed power, ratios, exclusions, response bounds, and fit error.
- Approval validates bounds, rechecks provider model/contract versions, applies the calibration to the provider, increments and records the calibration generation, and resends accepted calibration after provider reloads. It changes future estimates only; accumulated totals stay fixed.
- Version mismatches, out-of-bounds values, unknown parameters, and non-numeric values are rejected. Ordinary external energy providers do not accept model calibration.

## Storage, diagnostics, and translations

- Store key: `energyaccountant.data`, schema version 2. `core/document.py` holds migrations (v1 to v2 adds proposals), settings (`reference_power_entity`, `reference_energy_entity`), profiles, accounting totals with provider source metadata, calibration with generations, calibration evidence and proposals, generation history, and trainer proposals.
- Websocket commands are authenticated Home Assistant commands under `energyaccountant/...` with validated payloads: `list_profiles`, `get_profile`, `get_revision`, `save_profile`, `delete_profile`, `validate_profile`, `preview_profile`, `set_breakdown`, `reset_energy`, `list_generations`, `list_providers`, `get_settings`, `save_settings`, `reconcile_period`, `train_profile`, `list_proposals`, `get_proposal`, `approve_proposal`, `reject_proposal`, `propose_calibration`, `list_calibration_proposals`, `get_calibration_proposal`, `approve_calibration_proposal`, `reject_calibration_proposal`.
- Diagnostics show store summary, provider status and versions, accepted calibration generations, calibration proposal counts, evidence sample counts, reference availability, residual completeness and missing profiles, profile status with details, and accounting health.
- UI strings for the config flow and entity names live in `strings.json` and `translations/en.json`.
- `manifest.json` declares `recorder` in `after_dependencies`. ThermalAccountant is not a dependency and no ThermalAccountant code is imported.

