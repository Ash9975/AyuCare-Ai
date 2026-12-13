"""Fetch the HPO disease-phenotype annotation file (item 2 / criterion S4).

HPO is published under a permissive custom licence: free to use with
attribution, version display, and no alteration of content.  We download it
unmodified, record the version, and use it read-only as an *external
corroboration* source — never as training rows.

Run from the project root::

    python -m backend.ml.fetch_hpo
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "datasets" / "external" / "hpo"

SOURCES = {
    "phenotype.hpoa": "http://purl.obolibrary.org/obo/hp/phenotype.hpoa",
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run() -> dict:
    DEST.mkdir(parents=True, exist_ok=True)
    results = []
    for name, url in SOURCES.items():
        dest = DEST / name
        if not dest.exists():
            print(f"downloading {name} from {url} ...")
            req = urllib.request.Request(
                url, headers={"User-Agent": "AyuCare-audit/1.0"})
            with urllib.request.urlopen(req, timeout=180) as resp, \
                    open(dest, "wb") as out:
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
        else:
            print(f"{name} already present")
        results.append({"name": name, "source_url": url,
                        "bytes": dest.stat().st_size,
                        "sha256": _sha256(dest)})

    # Version is declared inside the file's own header comments.
    version = None
    with open(DEST / "phenotype.hpoa", encoding="utf-8", errors="replace") as fh:
        for _ in range(40):
            line = fh.readline()
            if not line:
                break
            if line.startswith("!version:"):
                version = line.split(":", 1)[1].strip()
                break

    manifest = {
        "source": {
            "name": "Human Phenotype Ontology — disease to phenotype "
                    "annotations (phenotype.hpoa)",
            "publisher": "HPO Consortium / Jackson Laboratory & Monarch "
                         "Initiative",
            "url": "https://hpo.jax.org/annotations",
            "license": "HPO custom permissive licence — free to use with "
                       "attribution, version display, and no alteration of "
                       "content (not Creative Commons)",
            "data_type": "CURATED ASSOCIATIONS from the medical literature — "
                         "no patient records",
            "version": version,
            "fetched_on": date.today().isoformat(),
        },
        "files": results,
        "usage": (
            "Read-only external corroboration (criterion S4). Used to ask "
            "'does an independent, citable source document this condition "
            "and these phenotypes?'. Never used to generate training rows."
        ),
        "limitations": [
            "Skews towards rare and genetic conditions; coverage of common "
            "infectious and lifestyle conditions is expected to be partial.",
            "Annotations carry frequency and evidence codes; we do not "
            "modify the file.",
        ],
    }
    (DEST / "FETCH_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"HPO version: {version}")
    print(f"wrote {(DEST / 'FETCH_MANIFEST.json').relative_to(ROOT).as_posix()}")
    return manifest


if __name__ == "__main__":
    run()
