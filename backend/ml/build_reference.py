"""Build ``datasets/reference/conditions.csv`` from verbatim source extracts.

Why this exists
---------------

Every sentence the product shows on a condition card used to come from an
unattributed CSV with no author, no licence and no way to check a single
line.  This script replaces that with text that *can* be checked: each row of
the output carries the exact page it came from, the licence that permits
reproducing it, and the date that page was last reviewed by its publisher.

Inputs
------

``datasets/reference/source_extracts.json``
    A verbatim harvest of NHS.uk condition pages (Open Government Licence
    v3.0, Crown copyright).  Quotations are copied word for word -- this
    script never paraphrases, never combines two sources into one sentence
    and never invents a bullet.  Its own ``_meta`` records when it was
    fetched.

Output
------

``datasets/reference/conditions.csv``
    One row per condition, with ``description``, ``precautions`` (the
    source's own "see a doctor if" escalation wording) and ``lifestyle``
    (the source's own self-care wording), plus per-row provenance.

Deliberate gaps
---------------

A condition the sources do not cover gets **no row at all**.  The product
then shows its honest fallback ("No reference description is available for
this condition.") instead of text borrowed from a page about something else.
Two of the 25 retained conditions are in that state -- see
``datasets/reference/SOURCES.md``.

Run from the project root::

    python -m backend.ml.build_reference
"""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DIR = ROOT / "datasets" / "reference"
EXTRACTS_PATH = REFERENCE_DIR / "source_extracts.json"
OUTPUT_PATH = REFERENCE_DIR / "conditions.csv"
LABELS_PATH = ROOT / "models" / "class_labels.json"

# A result card is a scan, not a wall of text.  The source pages list every
# criterion they have; we keep the first N in the source's own order.  What
# is cut stays available at the row's source_url, which is recorded rather
# than paraphrased away.
PRECAUTIONS_MAX = 6
LIFESTYLE_MAX = 5

COLUMNS = [
    "condition",
    "description",
    "precautions",
    "lifestyle",
    "source_name",
    "source_url",
    "source_section",
    "source_license",
    "source_attribution",
    "source_reviewed",
]

# Conditions whose only available wording came from a page about a *different*
# condition.  Quoting that page under this label would misattribute it, so no
# row is emitted and the product falls back to its "no reference description"
# text.  Recorded here so the gap is a decision, not an accident.
UNSUPPLIED = {
    "Drug Reaction": (
        "No NHS page describes an adverse drug reaction as such; the nearest "
        "pages (/conditions/allergies/, /conditions/medicine-side-effects/) "
        "cover allergy or a specific medicine, not this label."
    ),
}

# Extra verbatim quotes that the harvest did not capture as a definition.
# Each entry names its own source so it is exactly as auditable as the
# harvested rows.
EXTRA_SOURCES: Dict[str, Dict[str, Any]] = {
    "Benign paroxysmal positional vertigo (BPPV)": {
        # NHS has no dedicated BPPV page; it names BPPV on the vertigo page
        # under "What causes vertigo".  Quoted from that bullet only --
        # the rest of the page is about vertigo generally, so it is not
        # attached to this row.
        "description": (
            "Benign paroxysmal positional vertigo (BPPV) - where specific "
            "head movements cause vertigo"
        ),
        "url": "https://www.nhs.uk/conditions/vertigo/",
        "section": "What causes vertigo (BPPV bullet)",
        "page_last_reviewed": "02 May 2023",
        "note": (
            "Initial letter capitalised for display; wording otherwise "
            "unchanged. NHS publishes no BPPV-specific page, so only this "
            "bullet is used and no self-care or escalation text is attached."
        ),
    },
}


def _iso_date(raw: Any) -> str:
    """'07 April 2025' -> '2025-04-07'; anything else passes through."""
    text = str(raw or "").strip()
    if not text:
        return ""
    for fmt in ("%d %B %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return text


def _clean(items: Optional[List[str]], cap: int) -> List[str]:
    """Drop empties, collapse whitespace, de-duplicate, keep source order."""
    seen = set()
    out: List[str] = []
    for item in items or []:
        text = " ".join(str(item).split()).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= cap:
            break
    return out


def build() -> Path:
    extracts = json.loads(EXTRACTS_PATH.read_text(encoding="utf-8"))
    labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    # class_labels.json is index -> name; accept either shape.
    known = set(labels if isinstance(labels, list) else labels.values())

    rows: List[Dict[str, str]] = []
    skipped: List[str] = []
    truncated = 0

    for condition in sorted(known):
        extra = EXTRA_SOURCES.get(condition)
        if condition in UNSUPPLIED:
            skipped.append(f"{condition}: {UNSUPPLIED[condition]}")
            continue

        if extra is not None:
            row = {
                "condition": condition,
                "description": " ".join(str(extra["description"]).split()),
                "precautions": "[]",
                "lifestyle": "[]",
                "source_name": "NHS",
                "source_url": extra["url"],
                "source_section": extra["section"],
                "source_license": "Open Government Licence v3.0",
                "source_attribution": "\u00a9 Crown copyright, NHS",
                "source_reviewed": _iso_date(extra["page_last_reviewed"]),
            }
            rows.append(row)
            continue

        entry = extracts.get(condition)
        if not entry or entry.get("status") != "ok":
            skipped.append(f"{condition}: no usable source extract")
            continue

        description = " ".join(str(entry.get("definition_verbatim") or "").split())
        if not description:
            skipped.append(f"{condition}: source page gave no definition")
            continue

        precautions = _clean(entry.get("see_a_doctor_verbatim"),
                             PRECAUTIONS_MAX)
        urgent = _clean(entry.get("urgent_verbatim"),
                        max(0, PRECAUTIONS_MAX - len(precautions)))
        lifestyle = _clean(entry.get("self_care_verbatim"), LIFESTYLE_MAX)
        if (len(entry.get("see_a_doctor_verbatim") or [])
                + len(entry.get("urgent_verbatim") or []) > len(precautions)
                + len(urgent)):
            truncated += 1

        rows.append({
            "condition": condition,
            "description": description,
            "precautions": json.dumps(precautions, ensure_ascii=False),
            "lifestyle": json.dumps(lifestyle, ensure_ascii=False),
            "source_name": "NHS",
            "source_url": str(entry.get("url") or ""),
            "source_section": str(entry.get("definition_url_section") or ""),
            "source_license": str(entry.get("license")
                                  or "Open Government Licence v3.0"),
            "source_attribution": str(entry.get("attribution")
                                      or "\u00a9 Crown copyright, NHS"),
            "source_reviewed": _iso_date(entry.get("page_last_reviewed")),
        })

    if not rows:
        raise SystemExit("no reference rows produced")

    REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    without_text = sorted(known - {r["condition"] for r in rows})
    print(f"wrote {OUTPUT_PATH.relative_to(ROOT).as_posix()} "
          f"({len(rows)} of {len(known)} conditions)")
    print(f"  no reference text: {without_text or 'none'}")
    print(f"  escalation lists truncated to {PRECAUTIONS_MAX}: {truncated}")
    for note in skipped:
        print(f"  skipped - {note}")
    print(f"  source: {EXTRACTS_PATH.relative_to(ROOT).as_posix()} "
          f"(fetched {extracts.get('_meta', {}).get('fetched_on', '?')})")
    return OUTPUT_PATH


if __name__ == "__main__":
    build()
