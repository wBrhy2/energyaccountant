"""Constants for EnergyAccountant.

This module must stay free of Home Assistant imports so the core modules can
be imported and tested without Home Assistant installed.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

DOMAIN = "energyaccountant"
NAME = "EnergyAccountant"
# manifest.json is the single source of truth: Home Assistant reads it before
# any integration code loads, so VERSION is derived from it rather than kept
# as a second literal that could drift during a release.
VERSION: str = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))["version"]


def asset_version(js_path: Path) -> str:
    """The version query for a bundled JS asset: version plus a content stamp.

    The stamp makes every rebuild bust the browser module cache, even when the
    integration version itself did not change (a redeployed build of the same
    version otherwise keeps serving the previously cached bundle).
    """
    try:
        stamp: str = hashlib.md5(js_path.read_bytes(), usedforsecurity=False).hexdigest()[:8]
    except OSError:
        return VERSION
    return f"{VERSION}-{stamp}"


STORAGE_KEY = f"{DOMAIN}.data"
CURRENT_SCHEMA_VERSION = 3

# Table profile limits.
MAX_AXES = 4
MAX_LEVELS_PER_AXIS = 32
MAX_CELLS = 1024
WARN_CELLS = 256

# Runtime cadence.
TICK_INTERVAL_SECONDS = 60
PROVIDER_POLL_INTERVAL_SECONDS = 10
SAVE_DELAY_SECONDS = 60

# Calibration evidence cadence and retention.
CALIBRATION_EVIDENCE_INTERVAL_SECONDS = 300
CALIBRATION_EVIDENCE_MAX_SAMPLES = 1000

# Profile types. Only table is implemented in this release phase.
PROFILE_TYPE_TABLE = "table"
PROFILE_TYPE_EXTERNAL_ENERGY = "external_energy"
PROFILE_TYPE_ESTIMATOR = "estimator"

AXIS_KIND_NUMERIC = "numeric"
AXIS_KIND_CATEGORICAL = "categorical"

PANEL_URL_PATH = "energyaccountant"
PANEL_NAME = "energyaccountant-panel"
