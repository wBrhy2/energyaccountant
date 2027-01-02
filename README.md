# EnergyAccountant

EnergyAccountant is a Home Assistant custom integration that estimates how much electrical power a device uses from entity states and measured readings. It records energy sensors ready for the Energy dashboard and compares the total with your whole-home meter. Configuration and history stay versioned.

It covers measured devices, devices that already have power or energy sensors, and devices estimated by another integration such as ThermalAccountant. It compares recorded energy over a period, suggests power values from history, and can suggest bounded changes to an integration estimate's settings. Device types describe expected power behavior, device ratings hold nameplate limits, and the Evaluate device session measures a device safely. All suggestions apply only after explicit approval.

Device profile examples are included below and in `docs/examples/`.

## Features

- Measured device profiles with one or more numeric or choice inputs.
- Existing sensors profiles: read an existing energy sensor, or create an EnergyAccountant energy sensor from an existing power sensor. Choosing both an existing energy sensor and a new energy sensor for the same device is rejected.
- Integration estimate profiles for ThermalAccountant through its versioned `hass.data["thermalaccountant"]["electrical_estimator"]` contract. No ThermalAccountant code is imported.
- One tracked series per physical device reported by an estimate integration, with model version, API version, settings reset count, and interval metadata recorded.
- Whole-home meter settings, live unaccounted power with incomplete-coverage reporting, unavailable device list, diagnostic sensors, and period comparison over Home Assistant energy history with coverage, shares, and missing hours.
- Learn power values from history: resamples recorded history, fits constrained non-negative multilinear values, downweights unusual samples, reports diagnostics, and saves suggestions that require explicit approval.
- Adjust settings from history: suggests bounded integration setting changes from whole-home evidence, asks the integration model how candidate settings change its estimate, keeps changes close to current values, requires explicit approval, and resends accepted settings after integration reloads.
- Device types with expected power states, typical surge, cycling behavior, safe evaluation plans, heat behavior metadata, and parameters.
- Optional device rating on every profile: maximum continuous watts, surge watts, surge duration, voltage, and rated current. Voltage choices come from the electrical system set in Settings.
- Electrical supply settings with presets for North America split-phase, North America three-phase, 230/400 V systems, or a custom voltage list.
- Evaluate device sessions with automatic control for on/off, light brightness, fan speed, and other supported entities. Guided manual steps run when automation is not possible or when the device type chooses a manual plan.
- Automatic transition learning from normal state changes. Applies to a device power meter or whole-home power, anchors whole-home changes to the off state, and stores learned readings until applied.
- Whole-home activity detection that matches observed steps and cycles to device behavior. It is display only and never changes energy totals.
- Electricity tariff settings with time-of-use periods, price thresholds, lookahead entities, period aliases, manual rate windows, flag entities, and calendars. ThermalAccountant tariff values can be reused read-only.
- Suggested automations that remove measured standby power, with a savings ledger, projected yearly savings, and confidence states. The Home Assistant automation is created only when you add the suggestion.
- Shared configuration sync with ThermalAccountant for tariff, gas source, and heat source definitions. Meter readings, energy totals, and settled costs are never synced.
- Read-only heat source data for ThermalAccountant at `hass.data["energyaccountant"]["heat_source_provider"]`.
- Sidebar panel with Overview, Loads, Automations, and Settings tabs.
- AI assistant and MCP tools registered through Home Assistant's LLM API. The Model Context Protocol server integration exposes them to AI apps.
- Versioned release pipeline: `manifest.json` is the single version source. `vX.Y.Z` tags gate the manual GitHub mirror job.
- Piecewise-linear and multilinear interpolation over measured power values, clamped outside the measured range. No extrapolation.
- Choice inputs match states exactly and can optionally split energy by state.
- Canonical combination storage, so reordering inputs or values does not change measurements.
- Power sensors in W (`device_class: power`, `state_class: measurement`) and energy sensors in kWh (`device_class: energy`, `state_class: total_increasing`) recorded by EnergyAccountant.
- Event-driven interval accounting using monotonic elapsed time, a periodic tick for stable devices, and a clean interval close on missing inputs, unload, or shutdown.
- Totals restored from storage. Accrual starts only after valid input is available again.
- Resetting the energy total starts a new recorded period and keeps the previous total in reset history.
- Saved versions with effective timestamps for every configuration change. Name, enabled state, device type, rating, and organization labels do not create a new saved version.
- Versioned Store document with migrations and a diagnostics endpoint.
- Restart-required repair issue when the integration files on disk are newer than the running code.
- Strict accounting rule: only saved readings, real power sensors, integration estimates, and active switch-off automations add or remove energy. Device type predictions, detected activity, and learning previews do not.

## Non-goals

- No automatic application of learned values, setting adjustments, or automation suggestions.
- No backfill or statistics import. Saved versions and effective dates are kept so backfill can be added later.
- No automatic assignment of unaccounted energy to devices.
- No device control during normal accounting. Device control happens only inside an Evaluate device session and inside an automation you explicitly added.
- ThermalAccountant is not imported or required.

## Requirements and installation

Requirements:

- Home Assistant 2026.2 or newer.
- Recorder enabled for period comparison, history learning, setting adjustment evidence, or reading recorded energy statistics. Live accounting and integration estimates work without Recorder.
- Optional: ThermalAccountant loaded for integration estimates, tariff reuse, or shared configuration sync. EnergyAccountant does not import or require it.

Manual install:

1. Copy `custom_components/energyaccountant` into your Home Assistant `custom_components` directory.
2. Restart Home Assistant.
3. Add the integration from **Settings > Devices & services > Add integration > EnergyAccountant**.

HACS install uses `hacs.json` and the `energyaccountant.zip` release asset produced by the tag-gated GitHub release workflow.

The integration is a single-instance hub. Device profiles are managed from the **EnergyAccountant** sidebar panel. When the files on disk change while Home Assistant runs the old version, a fixable repair issue offers to restart Home Assistant.

## First steps

1. Open the **EnergyAccountant** sidebar panel.
2. In **Settings**, choose the electrical supply voltages and the whole-home power and energy sensors.
3. In **Loads**, use **Add device** to create a device profile:
   - **Estimate from device states** for a device whose power depends on entity states or levels.
   - **Calculate energy from a power sensor** for a smart plug or other existing power sensor.
   - **Read an existing energy sensor** for an energy total that already exists in Home Assistant.
   - **Integration estimates** at the bottom of Loads lists devices reported by another integration such as ThermalAccountant.
4. Open a profile to choose a device type, enter a device rating, or run **Evaluate device**.
5. Check the profile list for **Power**, **Energy**, recorded-by labels, and availability. Power becomes unavailable when required inputs or measured combinations are missing. Energy keeps its total and gaps are never filled in.

## Panel tabs

- **Overview**: live power and energy, devices online, tariff state and price, lifetime and projected savings, whole-home comparison, unaccounted power, and period comparison.
- **Loads**: device profiles, saved version and energy reset counts, live status, **Add device**, and estimates from other integrations.
- **Automations**: suggested automations, tracked automations with savings, and the yearly savings summary.
- **Settings**: Electrical supply, Whole-home meter, Electricity tariff, and Shared configuration sync.

## Device profiles

A device profile estimates or reads power and energy for one device. It has a stable UUID, name, enabled flag, type, organization labels (area, device, linked entity), device type assignment, optional rating, saved version number, effective time, timestamps, and a list of saved versions. Identity never depends on organization labels or the name.

The three profile types are:

- **Measured device** (`type: table`): estimates power from device inputs and a measured power table.
- **Existing sensors** (`type: external_energy`): reads an existing energy sensor, or creates an energy sensor from a power sensor.
- **Integration estimate** (`type: estimator`): reads power estimates reported by another integration.

The public configuration keys keep their stable names for compatibility with saved data and the API. User-facing terms map as follows:

| Configuration key | User-facing term |
| --- | --- |
| `axes` | Device inputs |
| `levels` | Input values |
| `cells` | Measured combinations |
| `breakdown_axis_id` | Split by input |
| `category` | Device type |
| `revision` | Saved version |
| `generation` | Energy reset count |
| `calibration` | Setting adjustment |

### Measured devices

The configuration has three parts:

- `axes`: one to four device inputs. Each input has a stable `id`, `label`, `kind` (`numeric` or `categorical`), `source_entity`, optional `attribute`, optional `unit` label, and `levels`.
  - Numeric values are sorted finite numbers. Values between entries interpolate linearly. Values outside the measured range clamp to the nearest endpoint. One numeric input is piecewise-linear. Several numeric inputs use multilinear interpolation across the surrounding combination values.
  - Choice values are an explicit ordered list of exact strings. The input must match a value exactly.
- `cells`: measured power in watts for input combinations. A combination stores one or more non-negative readings and the averaged watts value. Sparse combinations are allowed. A missing value needed for interpolation makes the estimate unavailable and is reported in Checks and live status.
- `breakdown_axis_id`: optional ID of a choice input. When selected, EnergyAccountant creates one energy sensor per value plus an Unattributed sensor.

Limits: at most 4 inputs, 32 values per input, 1024 combinations. More than 256 combinations shows a warning in Checks, and the panel asks for confirmation before creating a large set of combinations.

Multiple readings per combination are averaged. Empty values, non-numeric values, and negative values are rejected. Checks report missing combinations and large sets before saving. The panel shows the remaining measurement list with the entity values to set.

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

### Existing sensors

Use **Add device** and choose **Read an existing energy sensor** or **Calculate energy from a power sensor** for a smart plug or other sensor that already exists in Home Assistant:

- **Read an existing energy sensor**: requires an existing energy sensor and may optionally reference an existing power sensor. EnergyAccountant creates no recorded sensor or virtual device and never duplicates the existing energy total. The existing energy series is used for period comparison. This mode cannot reset energy totals or accept setting adjustments.
- **Calculate energy from a power sensor**: requires an existing power sensor and no existing energy sensor. EnergyAccountant records a new energy sensor from the existing power sensor. The existing power sensor remains the live power reading. The panel shows which sensor is recorded by EnergyAccountant.

Power and energy units are read from the entity unit attribute (`W`, `kW`, `Wh`, `kWh`) or an optional unit override, then converted to internal W and Wh. The energy source mode cannot change after the profile is saved. Create a new profile to change it.

### Integration estimates

Integration estimate profiles reference an integration and a device ID:

- The adapter reads only the versioned contract at `hass.data["thermalaccountant"]["electrical_estimator"]` with `estimate_sources()` and `calibration_schema`.
- API contract version 1 and the declared model version are checked. A missing integration, missing model version, contract mismatch, missing device ID, or missing estimate input makes the device profile unavailable and closes the interval.
- A known off estimate is zero watts. Missing inputs mean no estimate.
- Estimates are polled every 10 seconds. Only intervals bounded by valid estimates at both polls accrue energy. Missing samples, integration reloads, restarts, and unavailable integrations create gaps without invented energy.
- A compressor group or standalone exterior unit is one physical device. Rooms never define accounting identity. Duplicate entries are deduplicated by device ID.
- A disappearing device stops accruing and keeps its total. A new device ID starts a new series. Totals are never transferred or redistributed automatically.
- Accepted integration settings and the settings reset count live in EnergyAccountant storage. Future adjustments apply prospectively and leave historical totals untouched.
- The integration and device ID cannot change after saving. Create a new device profile for a different device.
- Existing sensor profiles and integration estimates do not support energy splits.

## Device types, ratings, and electrical supply

### Device types

A device type describes the electrical behavior of a device. It holds expected states such as off, standby, running, or heating with typical watts. It can hold typical surge watts and duration, a typical cycle period and duty, program stages, parameters, entity fields, and safe evaluation plans. The device type selected in the profile editor supplies these defaults. Learned values and saved readings take priority. A device type never changes the energy total.

The library includes 18 types:

- `refrigerator_compressor`: Refrigerator, freezer or compressor.
- `dishwasher`: Dishwasher or wet appliance.
- `water_heater_tank`: Water heater with tank.
- `water_heater_instantaneous`: Tankless water heater.
- `gas_appliance`: Gas appliance.
- `washing_machine`: Washing machine.
- `on_off_load`: On/off device.
- `dimmable_light`: Dimmable light.
- `variable_speed_pump_fan`: Variable-speed pump or fan.
- `resistive_heater`: Resistive heater.
- `computer_or_storage`: Computer, server or storage.
- `electronics_standby`: Electronics with standby.
- `ev_charger`: EV charger.
- `clothes_dryer_vented`: Vented clothes dryer.
- `clothes_dryer_condenser`: Condensing clothes dryer.
- `clothes_dryer_heat_pump`: Heat-pump clothes dryer.
- `dehumidifier_refrigerative`: Refrigerative dehumidifier.
- `dehumidifier_desiccant`: Desiccant dehumidifier.

Dishwashers, washing machines and clothes dryers default to guided manual programs. Compressor types default to watching natural cycles. Refrigerative dehumidifiers also default to observation so evaluation does not short-cycle the compressor. Computers and storage default to observation because cutting power can lose data. Desiccant dehumidifiers default to observation. The library reports `library_version: 3`.

Dryers and dehumidifiers separate heat from moisture. A vented dryer and a desiccant dehumidifier send warm moist exhaust outside, so they are not simple room heat sources. Condensing dryers, heat-pump dryers and refrigerative dehumidifiers keep most heat indoors and drain or collect condensate. Heat-pump drying efficiency is not a space-heating COP.

### Electrical supply and device rating

Settings choose an electrical system preset or a custom voltage list:

- North America split-phase (120/240 V).
- North America three-phase (120/208/240/277/480 V).
- Europe, UK and Australia (230/400 V).
- Custom voltage list.

Every device profile can store an optional rating:

- `continuous_w`: maximum continuous power.
- `surge_w` and `surge_duration_s`: higher starting draw and how long it lasts.
- `voltage_v`: selected from the voltages available for the electrical system in Settings.
- `current_a`: rated current.

Maximum continuous watts, voltage and rated current form a two-of-three set. Enter any two and the third is calculated and locked in the editor. Erasing one of the two entered values clears the calculated value so another combination can be entered. The calculated field is stored as `derived_field`. Calculated voltage is not restricted to the preset voltage list.

Warnings appear when live power exceeds the continuous rating or the surge rating. Ratings never alter recorded energy.

### Evaluate device

The Evaluate device section in the profile editor starts a measurement session. The device type selects the safest plan. The session uses the device power sensor when one is configured, otherwise whole-home power.

- Automatic plans call the device control service for short steps. They record steady phases, detect surge, and stop on manual interference or missing power. The device is returned to its starting state.
- Guided plans show prompts and wait for confirmation or the state change. They record each step and can watch a full program.
- Observation plans record natural cycles or a full running program without switching anything.

Whole-home sessions measure changes and anchor the off state to saved readings or the device type typical off draw. The report marks whole-home measurements and warns when the off baseline is assumed. Automatic tests stop on other tracked device changes when using whole-home power. Saving suggested readings, stages, cycle behavior, or rating limits is an explicit action. Saving readings can add measured combinations or replace the table.

### Automatic transition learning

Normal state changes are watched continuously. When a device state changes, the integration measures the stable power before and after. With a device power meter it stores both absolute readings. With whole-home power it uses the signed change and the off anchor. Unstable windows, concurrent tracked changes, and missing power are rejected. Learned readings are grouped by state and stay unapplied until the user saves them.

### Detected activity

Recent whole-home power is matched against device signatures. Signatures use saved readings when present, otherwise device type defaults and the rating. Steps match on/off device watts. Cycling signatures match on watts, period, and duty. Detected activity appears in the device editor with confidence. It never adds energy.

### Heat source metadata

Profiles with a device type that can produce heat expose read-only metadata plus live readings through `hass.data["energyaccountant"]["heat_source_provider"]`. The contract version is 1 and exposes `get_heat_sources()`. Supported models cover stored water heaters, tankless water heaters, gas appliances, and refrigeration. The payload carries source ID, area, model, category, parameters, and readings. EnergyAccountant never writes ThermalAccountant state and imports no ThermalAccountant modules.

## Energy calculation and sensors

For every measured device profile and every integration estimate, EnergyAccountant creates a virtual device with:

- Power sensor in W, `device_class: power`, `state_class: measurement`.
- Energy sensor in kWh, `device_class: energy`, `state_class: total_increasing`.

Existing sensors profiles create sensors only in calculate-energy mode. Read-only existing energy profiles create no sensor or virtual device.

Accounting rules:

- Internal energy is stored in Wh and published in kWh.
- Accumulation uses elapsed monotonic seconds and the preceding interval's power.
- On a power change the previous interval accrues to the change instant before the new power applies.
- A 60 second tick accrues stable devices and keeps long-term statistics current.
- Missing, unknown, unavailable, non-numeric, or unmatched inputs close the interval with no energy added. A later valid state starts a new interval. Downtime is never bridged.
- On unload or shutdown the open interval accrues to the current instant and is persisted immediately.
- On startup totals restore and no energy accrues until valid state is available.
- The panel's Reset energy total starts a new period and records the previous period total in reset history.
- When an active switch-off automation applies to a measured device, the modeled power is set to zero while its condition matches. The saved baseline is recorded in status details and in the savings ledger. Past energy is not rewritten.
- Energy sensors are published only for EnergyAccountant-recorded profiles. Entity unique IDs derive from the profile UUID and, for split sensors, the input ID and value. Renaming a device profile or changing area labels changes display names only.

### Split energy sensors

A split exists only for the selected choice input of a measured device. Its children are one energy sensor per value plus `Unattributed`. The sum of all children including Unattributed equals the total sensor.

- Energy recorded before a split is selected goes to Unattributed.
- Switching to another split input moves all previously recorded energy into the new input's Unattributed bucket.
- Removing a value folds its total into Unattributed. Adding a value starts it at zero.

Adding both the total energy sensor and its split sensors to the Energy dashboard double counts. Add either the total or the split sensors, not both.

## Whole-home meter and unaccounted power

- Settings select a whole-home power sensor (live reading, W or kW) and a whole-home energy sensor (running total, kWh).
- Live unaccounted power is whole-home power minus the sum of available device profiles. If any enabled device is unavailable, unaccounted power is marked incomplete and lists the missing devices with their reasons.
- The whole-home sensor observes and validates only. Unaccounted energy is never assigned to device profiles.
- Diagnostic sensors on the EnergyAccountant hub device show whole-home power, tracked devices power, unaccounted power, and unaccounted power status.

## Compare energy over a period

- Compares hourly recorded statistics for the whole-home energy sensor and each enabled device profile's energy sensor.
- Handles cumulative resets and missing change columns by falling back to cumulative state with reset detection.
- Reports whole-home and device totals, coverage ratios, shares of whole-home and tracked totals, missing hours, resets, and a missing-data list. Hours without recorded data stay missing and are never treated as zero.
- Available in the Overview tab and through the `energyaccountant/reconcile_period` websocket command. The period can cover at most 366 days.

## Learn power values from history

Learn power values from history belongs to EnergyAccountant because it needs device profiles, unaccounted power calculations, history, and saved versions.

- Data acquisition is separate from fitting. `history_loader.py` queries Home Assistant recorded state history, `core/history.py` resamples it into fixed multi-minute windows with stable input states, and `core/trainer.py` consumes only window objects. Another history source can replace the recorder loader without touching the fitter.
- Whole-home energy history, or whole-home power history when no whole-home energy sensor is set, is reduced per window. Other enabled device profiles' energy histories are subtracted as unaccounted energy. Cumulative resets are handled.
- The model uses the same multilinear combination basis as live evaluation. Choice values become active indicators and numeric values become piecewise-linear terms. Optional elapsed-time and duty terms are supported as context columns and are dropped when the measured combinations already explain them.
- Fitting is constrained to non-negative watts per combination with a Lawson-Hanson NNLS solver and Huber reweighting. The always-on combination reports the always-on power.
- Diagnostics report sample count, usable and excluded windows, coverage per combination and input value, inputs that moved together, rank, always-on power, fit and test-period error (RMSE, MAE, R2), context terms, unusual sample count, and comparison with existing measured values.
- Weak coverage, unobserved values or combinations, inputs that moved together, rank deficiency, and measurement mismatches produce warnings. Too few usable windows, no whole-home sensor, invalid always-on combination, or other missing data reject the suggestion. No suggestion is applied automatically.
- A successful fit becomes a stored suggestion. Explicit approval creates a new saved version. Earlier versions remain available for history and future backfill. Rejected suggestions are recorded and never applied.
- A request can cover at most 90 days. Windows can be 60 to 3600 seconds. The panel and the `energyaccountant/train_profile` command use a 300 second default.

## Adjust settings from history

Adjusting settings is separate from learning power values. It changes declared settings of an existing integration estimate. It never creates measured device formulas or recalculates historical totals.

- Evidence is recorded periodically only when whole-home power is available, all other enabled devices are available, the estimated device has a valid estimate, and no other estimated device changed at the same time. Periods without a usable always-on baseline or with concurrent changes are excluded.
- The whole-home sensor validates and observes. Unaccounted energy is never assigned to devices.
- The integration schema supplies setting limits, defaults, and optional closeness rules. EnergyAccountant does not calculate the integration's COP or thermal model. It asks the integration model how candidate settings alter its current estimate through a temporary preview that restores the accepted baseline immediately.
- Fitting filters unusable, version-mismatched, reset-mismatched, incomplete, and unusual samples. Large unexplained household changes outside the achievable response limits are rejected rather than treated as efficiency evidence.
- Suggestions apply integration limits, keep close to current settings, and use a small-correction step cap. They report the evidence conditions that support them: period, modes, confidence, part-load and delivered limits, predicted and observed power, ratios, exclusions, response limits, and fit error.
- Approval validates limits, rechecks integration model and API versions, applies the settings to the integration, updates and records the settings reset count, and resends accepted settings after integration reloads. It changes future estimates only. Accumulated totals stay fixed.
- Version mismatches, out-of-limit values, unknown settings, and non-numeric values are rejected. Existing sensor profiles and measured devices do not accept setting adjustments.

## Electricity tariff and savings

### Tariff settings

The Electricity tariff card in Settings configures time-of-use pricing:

- Enable time-of-use pricing with **Use time-of-use pricing**.
- Choose where the period comes from: automatic, period sensor, price sensor, or flag entities.
- Bind a price sensor, period sensor, next change time sensor, next price sensor, and next period sensor as needed.
- Set price thresholds for peak, mid, off-peak, and ultra low tiers. A price sensor rate is classified by these thresholds.
- Period aliases map raw period states to tiers. Manual rate windows define a rate and active weekdays and hours. Weekly windows wrap past midnight. Rows apply in listed order.
- Flag entities map tiers to boolean entities. Calendars and extra tiers add custom period sources.
- The lookahead setting controls how the next period is read from next-change entities, calendars, or none.
- When **Reuse values from ThermalAccountant** is on, EnergyAccountant reads the linked tariff configuration and live snapshot from `hass.data["thermalaccountant"]["tariff_provider"]` contract version 1. The card becomes read-only and links to ThermalAccountant settings. When ThermalAccountant is unavailable, the last synced values stay visible read-only and are not used for new savings. Local tariff values stay stored underneath the toggle.
- Resolved tariff state shows the current tier, current price, next change time, and next tier. Savings use the resolved rate and the tariff currency when available.

### Suggested automations and savings

EnergyAccountant suggests automations from a declarative catalog. The catalog covers standby and idle cutoff, occupancy auto-off with direct or inferred presence, run-time limits, off-windows, price and solar windows, pool pumps, EV charging, water heaters, dehumidifiers, appliance deferral, cycle notifications, load shedding and battery dispatch. It also includes forgotten-load prompts based on logical evidence such as an empty home, stopped activity, high power while away, or a finished cycle, plus exterior lighting paths driven by sunrise and sunset timing and outdoor name or area keywords. General HVAC climate control stays with ThermalAccountant. Water heaters and dehumidifiers stay with EnergyAccountant, including entities exposed through `climate` when the user confirms the mapping.

Each catalog path declares its roles, options, helpers, savings model and safety rules. A proposal shows the selected entity for each role plus ranked alternatives, with the reason each candidate ranked where it did. Ranking uses device identity, area and floor, attributes, units, names and labels. Global roles such as price, solar surplus and whole-home power are not penalized by area. Local roles such as presence and humidity prefer the same area. Close calls stay visible.

Occupancy can use direct presence or inferred activity from lights, computers, media, network clients and power activity. Inferred presence is labeled as weaker, and the user selects which proxies count. When a role can accept several targets, the panel shows checkboxes. Options are editable before adding.

The current measured ledger remains the constant-power standby ledger. The catalog declares the other savings models so proposals and mappings do not claim measured savings where the model is not yet implemented.

The original standby cut-off detector remains:

- The detector needs a measured device with one choice input. The input must have an off, standby, idle, sleep, or power-off value that still draws at least 1 W.
- The device needs a linked entity from the profile that is a controllable switch, input boolean, light, or fan. The linked entity must differ from the state input entity.
- The suggestion turns the linked entity off after the state stays idle for 10 minutes, when the linked entity is on.
- **Find suggestions** scans profiles and stores suggestions. **Add automation** creates a Home Assistant automation with an `[EnergyAccountant]` alias and an `energyaccountant_` ID. If Home Assistant refuses the direct add, the panel shows JSON to paste into an automation manually and keeps the ID.
- Adding an automation starts a savings ledger from that moment. The ledger accrues the saved baseline while the automation entity is on and the profile matches the idle state. When the device drops off the network after the switch cuts power, the ledger keeps accruing while the target switch is off.
- **Stop tracking** removes the EnergyAccountant tracking record and keeps the Home Assistant automation. Deleting the Home Assistant automation or turning it off pauses savings.
- Confidence is `collecting` while no full day is recorded, `estimated` once a day is recorded, and `verified` after at least 7 days and 7 tracked days. `pending` means the Home Assistant automation is not confirmed yet.
- The savings header shows lifetime saved energy and cost, projected yearly energy and cost from the rolling last 365 days, active automations, and confidence counts. Day rows are capped at 400 days.

## Shared configuration sync

The Shared configuration sync card in Settings synchronizes shared definitions with ThermalAccountant:

- The transport is the Home Assistant service registry. Each peer calls the other's `config_sync_exchange` service with `protocol_version: 1`, `operations`, and `acks`. EnergyAccountant registers `energyaccountant.config_sync_exchange` and responds with the same shape.
- Shared blocks are the time-of-use tariff definition and each gas source and heat source definition. Profiles, meter readings, accumulated energy, savings ledgers, and settled costs are never synchronized.
- Local edits enter a durable outbox. When the peer service is absent, operations stay pending. The next cycle retries.
- Both sides merging different edits to the same block create a conflict. The conflicting block stays locked until you choose **Use local value** or **Use peer value**. A proposed settings save touching a conflicted block is refused until the conflict resolves.
- The sync protocol version is 1. It uses per-block logical clocks, acknowledgements, and rename-free conflict detection from `physics/sync.py`.
- Settings expose `energyaccountant/config_sync/get`, `energyaccountant/config_sync/set`, and `energyaccountant/config_sync/resolve` websocket commands.

## Storage, diagnostics, services, and translations

- Store key: `energyaccountant.data`, storage schema version 4. `core/document.py` holds migrations: v1 to v2 adds history suggestions, v2 to v3 adds tariff and automation data, v3 to v4 adds electrical settings and learning reports. Settings cover whole-home sensor entities, gas sources, heat source devices, electrical system and custom voltages, and tariff fields. Profiles hold device types, ratings, saved versions, and split configuration. Accounting holds totals, reset counts, split totals, integration device metadata, and accepted settings with reset counts. The document also stores evidence, setting adjustment suggestions, energy reset history, history suggestions, evaluation reports, learned transition readings, automation suggestions, automation records with savings ledgers, and shared sync state.
- Websocket commands are authenticated Home Assistant commands under `energyaccountant/` with validated payloads: `list_profiles`, `get_profile`, `get_revision`, `save_profile`, `delete_profile`, `validate_profile`, `preview_profile`, `set_breakdown`, `reset_energy`, `list_generations`, `list_providers`, `list_categories`, `get_settings`, `save_settings`, `config_sync/get`, `config_sync/set`, `config_sync/resolve`, `get_overview`, `list_automations`, `scan_automations`, `approve_automation`, `confirm_automation`, `cancel_automation_add`, `dismiss_automation`, `set_automation_enabled`, `delete_automation`, `reconcile_period`, `train_profile`, `list_proposals`, `get_proposal`, `approve_proposal`, `reject_proposal`, `propose_calibration`, `list_calibration_proposals`, `get_calibration_proposal`, `approve_calibration_proposal`, `reject_calibration_proposal`, `start_evaluation`, `stop_evaluation`, `get_evaluation`, `confirm_evaluation`, `apply_evaluation`, `list_learning`, `apply_learning`, `get_detected_activity`.
- Registered service: `energyaccountant.config_sync_exchange` with `protocol_version`, `operations`, and `acks`, returning the peer exchange response only.
- Diagnostics show store summary, storage schema version, integration status and versions, accepted setting summary, evidence sample counts, history suggestion counts, learning report counts, whole-home sensor availability, unaccounted power completeness and missing devices, device profile status with details, rating checks, and accounting health.
- UI strings for the config flow and entity names live in `strings.json` and `translations/en.json`. Panel strings live in `frontend/src/locales/en.json`.
- `manifest.json` declares `recorder` in `after_dependencies` and `http`, `frontend`, and `websocket_api` in `dependencies`. ThermalAccountant is not a dependency and no ThermalAccountant code is imported.

## Agent access and MCP

EnergyAccountant registers one Home Assistant LLM API with ID `energyaccountant` and name `EnergyAccountant`. Home Assistant serves LLM APIs over the Model Context Protocol through the **Model Context Protocol Server** integration. Every tool name starts with `energyaccountant__`.

Setup:

1. Add the **Model Context Protocol Server** integration in Home Assistant.
2. Select **EnergyAccountant** as an AI tool set. On Home Assistant versions with individual API URLs, the endpoint is `/api/mcp/energyaccountant`. On versions with one main URL, use the main `/api/mcp` URL and include EnergyAccountant in the selected APIs.
3. Sign in with an administrator account. Home Assistant requires administrator access for these tools.
4. Optional: turn on the MCP server Read-only option on Home Assistant versions that support tool annotations. EnergyAccountant marks inspection tools read-only.

Tools cover these groups:

- Overview and settings: `get_overview`, `get_settings`, `save_settings`, `list_device_types`.
- Device profiles: `list_profiles`, `get_profile`, `validate_profile`, `preview_profile`, `save_profile`, `delete_profile`, `reset_energy`, `list_energy_resets`.
- Energy comparison: `reconcile_period`.
- Automations: `list_automations`, `list_automation_catalog`, `get_automation_mapping_guidance`, `preview_automation_config`, `scan_automations`, `dismiss_automation`, `set_automation_enabled`, `delete_automation`. Adding a Home Assistant automation card stays in the panel because the Home Assistant automation config API is HTTP-only. External LLMs can read the catalog and entity map, preview a mapping and leave the final add to the user.
- History suggestions: `train_profile`, `list_history_suggestions`, `get_history_suggestion`, `approve_history_suggestion`, `reject_history_suggestion`.
- Setting adjustment suggestions: `propose_setting_changes`, `list_setting_suggestions`, `get_setting_suggestion`, `approve_setting_suggestion`, `reject_setting_suggestion`.
- Evaluation and learning: `start_evaluation`, `stop_evaluation`, `get_evaluation`, `confirm_evaluation`, `apply_evaluation`, `list_learning`, `apply_learning`, `get_detected_activity`.

Tool arguments:

- `get_overview`, `list_profiles`, `list_device_types`, `get_settings`, `list_automations`, `list_automation_catalog`, `get_automation_mapping_guidance`, `scan_automations`: no arguments.
- `preview_automation_config`: `path_id`, `bindings`, optional `options`, optional `name`.
- `get_profile`, `delete_profile`, `reset_energy`, `get_evaluation`, `confirm_evaluation`, `stop_evaluation`: `profile_id`.
- `list_energy_resets`, `list_history_suggestions`, `list_setting_suggestions`, `list_learning`, `get_detected_activity`: optional `profile_id`.
- `validate_profile`: `config`, optional `profile_type` (`table`, `external_energy`, or `estimator`, default `table`).
- `preview_profile`: optional `profile_id`, optional `config`, optional `profile_type`.
- `save_profile`: optional `profile_id`, `name`, `enabled`, `organization`, `category`, `rating`, `config`, `profile_type`. A new profile needs `name` and `config`.
- `save_settings`: optional `reference_power_entity`, `reference_energy_entity`, `electrical_system`, `custom_voltages`, `tariff_reuse_thermalaccountant`, `tariff`.
- `reconcile_period`: `start`, `end` in ISO 8601, at most 366 days.
- `dismiss_automation`: `proposal_id`.
- `set_automation_enabled`: `automation_id`, `enabled`.
- `delete_automation`: `automation_id`.
- `get_history_suggestion`: `proposal_id`.
- `train_profile`: `profile_id`, `start`, `end` in ISO 8601 (at most 90 days), optional `window_seconds` (60 to 3600, default 300), `baseline_coordinate`, `seed`.
- `approve_history_suggestion`: `proposal_id`.
- `reject_history_suggestion`, `reject_setting_suggestion`: `proposal_id`, optional `note`.
- `get_setting_suggestion`: `proposal_id`.
- `propose_setting_changes`: `profile_id`.
- `approve_setting_suggestion`: `proposal_id`.
- `start_evaluation`: `profile_id`, optional `plan_id`, `duration_s` (0.1 to 86400).
- `apply_evaluation`: `profile_id`, optional `apply_cells` (default true), `apply_rating` (default false), `replace_cells` (default false).
- `apply_learning`: `profile_id`, optional `state_ids` list.

All write tools change configuration or future estimates. Approval tools never rewrite recorded energy. Saved suggestions create a new saved version. Energy resets start a new period and keep the old total in reset history. The full response reference and example workflows are in `docs/agent-access.md` in the repository.

Agents without MCP can use the authenticated Home Assistant WebSocket API. Connect to `ws://<host>:8123/api/websocket`, wait for `auth_required`, send `{"type": "auth", "access_token": "<long-lived token>"}`, then send commands as `{"id": 1, "type": "energyaccountant/list_profiles"}`. The command list is in the Storage section above.

Panel-only behavior: adding a suggested automation uses Home Assistant's HTTP automation config endpoint. Run that action from the panel or call `POST /api/config/automation/config/<automation_id>` with the approved config.

