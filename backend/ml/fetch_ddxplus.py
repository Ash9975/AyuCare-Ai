"""Download DDXPlus source files with checksum verification.

Only fetches what the ingest step actually needs.  Every file is verified
against the MD5 that figshare publishes for it, and the result is recorded
in the provenance manifest, so a corrupt or silently-replaced download can
never enter the dataset unnoticed.

Run from the project root::

    python -m backend.ml.fetch_ddxplus            # metadata only (small)
    python -m backend.ml.fetch_ddxplus --patients # + patient zips (~179 MB)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "datasets" / "external" / "ddxplus"

ARTICLE_API = "https://api.figshare.com/v2/articles/22687585"

# Files needed for the association layer.  The patient archives are only
# needed when building symptom profiles from records.
METADATA_FILES = {"release_evidences.json", "release_conditions.json"}
PATIENT_FILES = {"release_train_patients.zip",
                 "release_validate_patients.zip",
                 "release_test_patients.zip"}


def _md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "AyuCare-audit/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            out.write(chunk)


def run(with_patients: bool = False) -> dict:
    with urllib.request.urlopen(ARTICLE_API, timeout=60) as resp:
        article = json.loads(resp.read().decode("utf-8"))

    wanted = set(METADATA_FILES) | (PATIENT_FILES if with_patients else set())
    results = []
    for meta in article["files"]:
        name = meta["name"]
        if name not in wanted:
            continue
        dest = DEST / name
        if dest.exists() and _md5(dest) == meta["computed_md5"]:
            status = "already present, checksum ok"
        else:
            print(f"downloading {name} ({meta['size']:,} bytes) ...")
            fetch(meta["download_url"], dest)
            status = "downloaded"
        actual = _md5(dest)
        ok = actual == meta["computed_md5"]
        results.append({
            "name": name,
            "bytes": dest.stat().st_size,
            "expected_md5": meta["computed_md5"],
            "actual_md5": actual,
            "checksum_ok": ok,
            "status": status,
        })
        print(f"  {name}: {'OK' if ok else 'CHECKSUM MISMATCH'} ({status})")
        if not ok:
            raise SystemExit(f"Checksum failed for {name}; aborting.")

    manifest = {
        "source": {
            "name": "DDXPlus Dataset (English)",
            "doi": article["doi"],
            "figshare_url": article["figshare_url"],
            "publisher": "figshare / Mila (Universite de Montreal)",
            "citation": article["citation"],
            "license_as_stated_by_source": (
                "CC-BY (stated verbatim in the figshare dataset description "
                "'We are releasing under the CC-BY licence' and in the "
                "project README). NOTE: the figshare API 'license' field is "
                "null for this record — recorded honestly rather than "
                "assumed."
            ),
            "data_type": "SYNTHETIC patients generated from a proprietary "
                         "medical knowledge base and a rule-based diagnosis "
                         "system — NOT real patient records",
            "fetched_on": date.today().isoformat(),
        },
        "files": results,
        "note": (
            "Fetched automatically because the source publishes direct "
            "download URLs and MD5 checksums. No file was modified after "
            "download."
        ),
    }
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "FETCH_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"wrote { (DEST / 'FETCH_MANIFEST.json').relative_to(ROOT).as_posix() }")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--patients", action="store_true",
                        help="also fetch the ~179 MB patient archives")
    args = parser.parse_args()
    run(with_patients=args.patients)
