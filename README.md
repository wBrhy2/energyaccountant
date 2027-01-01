# EnergyAccountant

EnergyAccountant is a Home Assistant custom integration that estimates how much electrical power a device uses from Home Assistant entity states and measured readings, records energy sensors ready for the Energy dashboard, and compares the total with your whole-home meter. Configuration and history stay versioned.

The integration covers measured devices, devices that already have power or energy sensors, and devices estimated by another integration such as ThermalAccountant. It also compares recorded energy over a period, suggests power values from history, and can suggest bounded adjustments to an estimate integration's settings for your approval.

Device profile examples are included below.

## Features

- Measured device profiles with one or more numeric or choice inputs.
- Existing sensors: read an existing energy sensor, or create an EnergyAccountant energy sensor from an existing power sensor. Choosing both an existing energy sensor and a new energy sensor for the same device is rejected.
- Integration estimate adapter for ThermalAccountant through its versioned `hass.data["thermalaccountant"]["electrical_estimator"]` contract. No ThermalAccountant code is imported.
- One tracked series per physical device reported by an estimate integration, with model version, contract version, settings reset count, and interval metadata recorded.
- Whole-home meter settings, live unaccounted power with incomplete-coverage reporting and a list of unavailable device profiles, diagnostic sensors, and period comparison over Home Assistant energy history with coverage, shares, and missing hours.
- Learn from history: resamples recorded history, fits constrained non-negative multilinear values, downweights unusual samples, reports diagnostics, and saves suggestions that require explicit approval.
- Adjust settings from history: suggests bounded integration setting changes from whole-home evidence, evaluates the integration model response, keeps changes close to current values, requires explicit approval, and resends accepted settings after integration reloads.
- Versioned release pipeline: manifest.json is the single version source. `vX.Y.Z` tags gate the manual GitHub mirror job.
- Piecewise-linear and multilinear interpolation over measured power values, clamped outside the measured range. No extrapolation.
- Choice inputs match states exactly and can optionally split energy by state.
- Canonical combination storage, so reordering inputs or values does not change measurements.
- Power sensors in W (`device_class: power`, `state_class: measurement`) and energy sensors in kWh (`device_class: energy`, `state_class: total_increasing`) recorded by EnergyAccountant.
- Event-driven interval integration using monotonic elapsed time, a periodic tick for stable devices, and a clean interval close on missing inputs, unload, or shutdown.
- Totals restored from storage. Accrual starts only after valid input is available again.
- Resetting the energy total starts a new recorded period and keeps the previous total in reset history.
- Saved versions with effective timestamps for every configuration change. Name, enabled state, and organization labels do not create versions.
- Sidebar panel with device profile list, editor, generated measurement combinations, multiple readings averaged per combination, measurement plan, checks, live power estimate, split selection, saved version details, and reset history.
- Versioned Store document with a migration entry point and diagnostics endpoint.

## Non-goals for this phase

- No device control or actuation. EnergyAccountant only observes states and reads sensors.
- No automatic application of learned values or setting adjustments.
- No backfill or statistics import yet. Versions and effective dates are kept so it can be added later.
- No automatic assignment of unaccounted energy to devices.
- ThermalAccountant is not imported or required.

## Installation

Copy `custom_components/energyaccountant` into your Home Assistant `custom_components` directory, restart Home Assistant, then add the integration from **Settings > Devices & services > Add integration > EnergyAccountant**. The integration is a single-instance hub. Device profiles are managed from the **EnergyAccountant** sidebar panel.

HACS metadata is in `hacs.json` at the repository root.

## Device profiles

A device profile estimates or reads power and energy for one device. It has a stable UUID, name, enabled flag, organization labels (area, device, linked entity), version, effective time, timestamps, and a list of saved versions. Identity never depends on organization labels.

The three profile types are:

- **Measured device**: estimates power from device inputs and a measured power table.
- **Existing sensors**: reads an existing energy sensor, or creates an energy sensor from a power sensor.
- **Integration estimate**: reads power estimates reported by another integration.

### Measured devices

The configuration has three parts:

- `axes`: one to four device inputs. Each input has a stable `id`, `label`, `kind` (`numeric` or `categorical`), `source_entity`, optional `attribute`, optional `unit` label, and `levels`.
  - Numeric values are sorted finite numbers. Values between entries interpolate linearly; values outside the measured range clamp to the nearest endpoint. One numeric input is piecewise-linear; several numeric inputs use multilinear interpolation across the surrounding combination values.
  - Choice values are an explicit ordered list of exact strings. The input must match a value exactly.
- `cells`: measured power in watts for input combinations. A combination stores one or more non-negative readings and the averaged watts value. Sparse combinations are allowed. A missing value needed for interpolation makes the estimate unavailable and is reported in Checks and live status.
- `breakdown_axis_id`: optional ID of a choice input. When selected, EnergyAccountant creates one energy sensor per value plus an Unattributed sensor.

Limits: at most 4 inputs, 32 values per input, 1024 combinations. More than 256 combinations shows a warning in Checks, and the panel asks for confirmation before creating a large set of combinations.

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

For every measured device profile and every integration estimate, EnergyAccountant creates a virtual device with:

- Power sensor in W, `device_class: power`, `state_class: measurement`.
- Energy sensor in kWh, `device_class: energy`, `state_class: total_increasing`.

Accounting rules:

- Internal energy is stored in Wh and published in kWh.
- Accumulation uses elapsed monotonic seconds and the preceding interval's power.
- On a power change the previous interval accrues to the change instant before the new power applies.
- A 60 second tick accrues stable devices and keeps long-term statistics current.
- Missing, unknown, unavailable, non-numeric, or unmatched inputs close the interval with no energy added. A later valid state starts a new interval. Downtime is never bridged.
- On unload or shutdown the open interval accrues to the current instant and is persisted immediately.
- On startup totals restore and no energy accrues until valid state is available.
- The panel's Reset energy total starts a new period and records the previous period total in reset history.
- Energy sensors are published only for EnergyAccountant-recorded profiles. Entity unique IDs derive from the profile UUID and, for split sensors, the input ID and value, so renaming a device profile or changing area labels changes display names only.

### Split energy sensors

A split exists only for the selected choice input. Its children are one energy sensor per value plus `Unattributed`. The sum of all children including Unattributed equals the total sensor.

- Energy recorded before a split is selected goes to Unattributed.
- Switching to another split input moves all previously recorded energy into the new input's Unattributed bucket.
- Removing a value folds its total into Unattributed. Adding a value starts it at zero.

Adding both the total energy sensor and its split sensors to the Energy dashboard double counts. Add either the total or the split sensors, not both.

## Sidebar panel

The panel is built from `frontend/` into `custom_components/energyaccountant/frontend/energyaccountant-panel.js`. It supports:

- Device profile list with live power, energy, energy reset count, and availability status.
- Add, edit, turn on/off, and delete device profiles.
- Device input editor with entity search and autocomplete, attribute suggestions, value type, and ordered values.
- Measurement combinations generated from input values and rebuilt when inputs change. Enter comma-separated watt readings per combination. Multiple readings are averaged.
- Remaining measurement list showing missing combinations and the entity values to set.
- Checks covering input, combination, and size errors, large-set warnings, and missing combinations.
- Live power estimate with unavailable reason, current input values, and missing combinations.
- Optional energy split, saved version details, and energy reset history.

## Existing sensors and integration estimates

### Existing sensors

- **Read the existing energy sensor**: requires an existing energy sensor and may optionally reference an existing power sensor. EnergyAccountant creates no recorded sensor or virtual device and never duplicates the existing energy total. The existing energy series is used for period comparison.
- **Calculate energy from the power sensor**: requires an existing power sensor and no existing energy sensor. EnergyAccountant records a new energy sensor from the existing power sensor. The existing power sensor remains the live power reading. The panel shows which sensor is recorded by EnergyAccountant.
- Power and energy units are read from the entity unit attribute (`W`, `kW`, `Wh`, `kWh`) or an optional unit override, then converted to internal W and Wh.
- Existing sensor profiles do not accept setting adjustments.

### Integration estimates (ThermalAccountant adapter)

- The adapter reads only the versioned contract at `hass.data["thermalaccountant"]["electrical_estimator"]` with `estimate_sources()` and `calibration_schema`.
- Contract version 1 and the declared model version are checked. A missing integration, missing model version, contract mismatch, missing device ID, or missing estimate input makes the device profile unavailable and closes the interval.
- A known off estimate is zero watts. Missing inputs mean no estimate.
- Estimates are polled every 10 seconds. Only intervals bounded by valid estimates at both polls accrue energy. Missing samples, integration reloads, restarts, and unavailable integrations create gaps without invented energy.
- A compressor group or standalone exterior unit is one physical device. Rooms never define accounting identity. Duplicate entries are deduplicated by device ID.
- A disappearing device stops accruing and keeps its total. A new device ID starts a new series. Totals are never transferred or redistributed automatically.
- Accepted integration settings and reset count live in EnergyAccountant storage. Future adjustments apply prospectively and leave historical totals untouched.

## Whole-home meter and unaccounted power

- Settings select a whole-home power sensor (live reading, W or kW) and a whole-home energy sensor (running total, kWh).
- Live unaccounted power is whole-home power minus the sum of available device profiles. If any enabled device is unavailable, unaccounted power is marked incomplete and lists the missing devices with their reasons. The whole-home sensor observes and validates only. Unaccounted energy is never assigned to device profiles.
- Diagnostic sensors on the EnergyAccountant hub device show whole-home power, tracked devices power, unaccounted power, and unaccounted power status.

## Compare energy over a period

- Compares hourly recorded statistics for the whole-home energy sensor and each enabled device profile's energy sensor.
- Handles cumulative resets and missing change columns by falling back to cumulative state with reset detection.
- Reports whole-home and device totals, coverage ratios, shares of whole-home and tracked totals, missing hours, resets, and a missing-data list. Hours without recorded data stay missing and are never treated as zero.
- Available through the `energyaccountant/reconcile_period` websocket command and the panel.

## Learn from history

Learn from history belongs to EnergyAccountant because it needs device profiles, unaccounted power calculations, history, and saved versions.

- Data acquisition is separate from fitting: `history_loader.py` queries Home Assistant recorded state history, `core/history.py` resamples it into fixed multi-minute windows with stable input states, and `core/trainer.py` consumes only window objects. Another history source can replace the recorder loader without touching the fitter.
- Whole-home energy history, or whole-home power history when no whole-home energy sensor is set, is reduced per window. Other enabled device profiles' energy histories are subtracted as unaccounted energy. Cumulative resets are handled.
- The model uses the same multilinear grid basis as live evaluation: choice values become active indicators and numeric values become piecewise-linear terms. Optional elapsed-time and duty terms are supported as context columns and are dropped when collinear with the grid.
- Fitting is constrained to non-negative watts per combination with a Lawson-Hanson NNLS solver and Huber robust reweighting. The always-on combination reports the background level.
- Diagnostics report sample count, usable and excluded windows, coverage per combination and input value, collinearity and rank, inputs that moved together, always-on power, fit and test-period error (RMSE, MAE, R2), context terms, unusual sample count, and comparison with existing measured values.
- Weak coverage, unobserved values or combinations, inputs that moved together, collinearity, and measurement mismatches produce warnings. Too few usable windows, no whole-home sensor, invalid always-on combination, or other missing data reject the suggestion. No suggestion is applied automatically.
- A successful fit becomes a stored suggestion. Explicit approval creates a new saved version. Earlier versions remain available for history and future backfill. Rejected suggestions are recorded and never applied.

## Adjust settings from history

Adjusting settings is separate from learning power values. It changes declared settings of an existing integration estimate. It never creates measured device formulas or recalculates historical totals.

- Evidence is recorded periodically only when whole-home power is available, all other enabled devices are available, the estimated device has a valid estimate, and no other estimated device changed at the same time. Periods without a usable always-on baseline or with concurrent changes are excluded.
- The whole-home sensor validates and observes. Unaccounted energy is never assigned to devices.
- The integration schema supplies setting limits, defaults, and optional closeness rules. EnergyAccountant does not calculate the integration's COP or thermal model. It asks the integration model how candidate settings alter its current estimate through a temporary preview that restores the accepted baseline immediately.
- Fitting filters unusable, version-mismatched, reset-mismatched, incomplete, and unusual samples. Large unexplained household changes outside the achievable response limits are rejected rather than treated as efficiency evidence.
- Suggestions apply integration limits, keep close to current settings, and use a small-correction step cap. They report the evidence conditions that support them: period, modes, confidence, part-load and delivered limits, predicted and observed power, ratios, exclusions, response limits, and fit error.
- Approval validates limits, rechecks integration model and API versions, applies the settings to the integration, updates and records the settings reset count, and resends accepted settings after integration reloads. It changes future estimates only. Accumulated totals stay fixed.
- Version mismatches, out-of-limit values, unknown settings, and non-numeric values are rejected. Existing sensor profiles do not accept setting adjustments.

## Storage, diagnostics, and translations

- Store key: `energyaccountant.data`, schema version 2. `core/document.py` holds migrations (v1 to v2 adds suggestions), settings (`reference_power_entity`, `reference_energy_entity`), device profiles, accounting totals with integration device metadata, accepted settings with reset counts, evidence and suggestions, reset history, and learning suggestions.
- Websocket commands are authenticated Home Assistant commands under `energyaccountant/...` with validated payloads: `list_profiles`, `get_profile`, `get_revision`, `save_profile`, `delete_profile`, `validate_profile`, `preview_profile`, `set_breakdown`, `reset_energy`, `list_generations`, `list_providers`, `get_settings`, `save_settings`, `reconcile_period`, `train_profile`, `list_proposals`, `get_proposal`, `approve_proposal`, `reject_proposal`, `propose_calibration`, `list_calibration_proposals`, `get_calibration_proposal`, `approve_calibration_proposal`, `reject_calibration_proposal`.
- Diagnostics show store summary, integration status and versions, accepted settings reset counts, suggestion counts, evidence sample counts, whole-home sensor availability, unaccounted power completeness and missing devices, device profile status with details, and accounting health.
- UI strings for the config flow and entity names live in `strings.json` and `translations/en.json`. Panel strings live in `frontend/src/locales/en.json`.
- `manifest.json` declares `recorder` in `after_dependencies`. ThermalAccountant is not a dependency and no ThermalAccountant code is imported.

