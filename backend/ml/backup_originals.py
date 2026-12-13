"""Item 7 — freeze the original data as a versioned, checksummed backup.

The originals are never modified by any other step in this pipeline.  This
script copies them into ``datasets/archive/<version>/`` **once**, records a
SHA-256 manifest, and refuses to run again over an existing archive so a
later pipeline can never silently refresh it.

Run from the project root::

    python -m backend.ml.backup_originals
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_ROOT = ROOT / "datasets" / "archive"
VERSION = "v1_unattributed_originals"

# Everything that must survive, byte-identical, forever.
SOURCES = [
    "Training.csv",
    "svc.pkl",
    "datasets/Training.csv",
    "datasets/symtoms_df.csv",
    "datasets/Symptom-severity.csv",
    "datasets/description.csv",
    "datasets/precautions_df.csv",
    "datasets/diets.csv",
    "datasets/workout_df.csv",
    "datasets/medications.csv",
    "datasets/ayurvedic.csv",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run() -> Path:
    dest = ARCHIVE_ROOT / VERSION
    if dest.exists():
        raise SystemExit(
            f"Archive already exists at {dest.relative_to(ROOT).as_posix()} — "
            "refusing to overwrite an archive. Originals are frozen."
        )

    entries = []
    for rel in SOURCES:
        src = ROOT / rel
        if not src.exists():
            entries.append({"path": rel, "status": "missing"})
            continue
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out)
        digest = sha256(src)
        assert sha256(out) == digest, f"copy mismatch for {rel}"
        entries.append({
            "path": rel,
            "status": "archived",
            "bytes": src.stat().st_size,
            "sha256": digest,
        })

    manifest = {
        "archive_version": VERSION,
        "created_on": date.today().isoformat(),
        "purpose": (
            "Byte-identical frozen copy of every original data file, taken "
            "before any reconstruction. Nothing in this archive may be "
            "edited; it exists so the pre-rebuild state stays reproducible."
        ),
        "provenance_of_archived_files": (
            "All files are unattributed and unlicensed as received. The "
            "training matrix is plausibly a copy of the Kaggle dataset "
            "kaushil268/disease-prediction-using-machine-learning "
            "(ODbL 1.0); byte-level identity is unverified."
        ),
        "clinical_status": (
            "NOT clinical data. No file here contains patient records."
        ),
        "files": entries,
    }
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")

    ok = sum(1 for e in entries if e["status"] == "archived")
    print(f"archived {ok}/{len(SOURCES)} files -> "
          f"{dest.relative_to(ROOT).as_posix()}")
    for e in entries:
        if e["status"] != "archived":
            print(f"  MISSING: {e['path']}")
    return dest


if __name__ == "__main__":
    run()
