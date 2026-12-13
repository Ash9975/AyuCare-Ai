"""Single source of truth for where the symptom data comes from.

Two representations exist on purpose:

``raw``
    ``Training.csv`` at the repository root.  Immutable, byte-for-byte the
    file that shipped with the project, with **no provenance and no
    licence**.  Audits and legacy tooling read this so the original state
    stays reproducible.

``processed``
    ``datasets/processed/profiles.csv`` -- the same information after the
    Phase 3 ingestion pass: exact duplicates collapsed, symptom and
    condition terminology reconciled through explicit mapping tables, every
    transformation logged in ``datasets/processed/manifest.json``.  Training
    and evaluation read this.

Nothing here invents a record.  The processed set can only ever be a
*reorganisation* of the raw set: same symptoms, same labels, fewer rows.

Run::

    python -m backend.ml.dataset          # print which source is active
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_TRAINING = ROOT / "Training.csv"
PROCESSED_DIR = ROOT / "datasets" / "processed"
PROFILES_PATH = PROCESSED_DIR / "profiles.csv"
MANIFEST_PATH = PROCESSED_DIR / "manifest.json"
SYMPTOM_MAPPING_PATH = PROCESSED_DIR / "symptom_mapping.json"
CONDITION_ALIASES_PATH = PROCESSED_DIR / "condition_aliases.json"

LABEL_COL = "prognosis"      # raw file
PROCESSED_LABEL_COL = "condition"
PROCESSED_META_COLS = (PROCESSED_LABEL_COL, "source_row_count", "profile_id")


class DatasetError(RuntimeError):
    """Raised when a dataset is missing or does not have the expected shape."""


def processed_exists() -> bool:
    return PROFILES_PATH.exists()


def active_source() -> str:
    return "processed" if processed_exists() else "raw"


def _feature_columns(columns) -> List[str]:
    """Feature columns of either representation, in file order."""
    return [c for c in columns if c not in PROCESSED_META_COLS and c != LABEL_COL]


def load_raw_training() -> Tuple[pd.DataFrame, pd.Series, List[str]]:
    """Return ``(X, y, feature_names)`` from the immutable raw matrix."""
    if not RAW_TRAINING.exists():
        raise DatasetError(f"{RAW_TRAINING} is missing")
    frame = pd.read_csv(RAW_TRAINING)
    features = _feature_columns(frame.columns)
    return frame[features], frame[LABEL_COL], features


def load_profiles(
    path: Optional[Path] = None,
) -> Tuple[pd.DataFrame, pd.Series, List[str], pd.DataFrame]:
    """Return ``(X, y, feature_names, meta)`` from the processed profiles.

    ``meta`` carries ``source_row_count`` and ``profile_id`` so a reviewer
    can always trace a training row back to how many raw rows it collapsed.
    Raises ``DatasetError`` when the processed set has not been built yet.
    """
    target = path or PROFILES_PATH
    if not target.exists():
        raise DatasetError(
            f"{target} does not exist. Run `python -m backend.ml.ingest` first."
        )
    frame = pd.read_csv(target)
    features = _feature_columns(frame.columns)
    missing = [c for c in (PROCESSED_LABEL_COL,) if c not in frame.columns]
    if missing:
        raise DatasetError(f"{target} is missing required column(s): {missing}")
    meta = frame[[c for c in PROCESSED_META_COLS if c in frame.columns]]
    return (frame[features], frame[PROCESSED_LABEL_COL], features, meta)


def source_for_derived_stats() -> Path:
    """Path association statistics (evidence, typical symptoms) should use.

    Derived counts must describe the same rows the model was trained on, so
    the processed set wins whenever it exists.
    """
    return PROFILES_PATH if processed_exists() else RAW_TRAINING


def read_json(path: Path) -> Optional[dict]:
    import json

    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summary() -> Dict[str, object]:
    out: Dict[str, object] = {
        "active_source": active_source(),
        "raw_training": str(RAW_TRAINING.relative_to(ROOT).as_posix()),
        "raw_sha256": sha256(RAW_TRAINING) if RAW_TRAINING.exists() else None,
        "processed_profiles": str(PROFILES_PATH.relative_to(ROOT).as_posix()),
        "processed_exists": processed_exists(),
    }
    if processed_exists():
        _, y, features, meta = load_profiles()
        out.update({
            "processed_rows": int(len(y)),
            "processed_classes": int(y.nunique()),
            "processed_features": len(features),
            "collapsed_raw_rows": int(meta["source_row_count"].sum()),
        })
    return out


if __name__ == "__main__":
    import json

    print(json.dumps(summary(), indent=2))
