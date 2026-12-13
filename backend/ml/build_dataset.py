"""Build the provenance-tiered training set from the audited profiles.

Why this exists
---------------

The original matrix cannot be used as medical evidence: its symptom lists
are uncited.  But no open-licensed source documents those lists either —
DDXPlus covers only 3 of the 41 conditions and HPO corroborates 9 exactly
(and 2 only as *susceptibility loci*).  So the dataset is rebuilt as a
**provenance-tiered** set: every class that survives carries an explicit
tier saying how well its associations are sourced, and every class that is
removed records the measured rule it failed.

Retention rules (any single failure removes the class)
-----------------------------------------------------

R1 ``insufficient_symptom_pool``
    ``pool_size < 5``.  A class defined by four symptoms, none of them
    present in every row, carries too little information to be a
    differential target.

R2 ``no_distinguishing_feature``
    ``core_symptoms == 0`` *and* ``n_signature_symptoms == 0``.  The data
    contains no feature by which this class could be told apart from
    anything else.

R3 ``liver_cluster_no_lab_separation``
    The eight-condition liver cluster.  In practice these are separated by
    blood tests, which this dataset does not contain, so treating them as
    independent classes asserts something the data cannot support.

``max_pool_jaccard >= 0.45`` is recorded as ``high_confusability`` — a
warning carried in the provenance — but is **not** a removal rule, because
applying it would delete Malaria, Typhoid, Pneumonia and Tuberculosis,
which are clinically important here and do carry distinct core symptoms.

Label defects are corrected on the way through (typos, trailing
whitespace), each recorded against the original string.

Run from the project root::

    python -m backend.ml.build_dataset
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import pandas as pd

from backend.ml.dataset import (
    PROCESSED_DIR,
    PROCESSED_LABEL_COL,
    ROOT,
    sha256,
)

STRUCTURAL = ROOT / "reports" / "condition_structural_evidence.json"
CORROBORATION = ROOT / "reports" / "condition_corroboration.json"
PROFILES = PROCESSED_DIR / "profiles.csv"

TRAINING_OUT = PROCESSED_DIR / "training.csv"
PROVENANCE_OUT = PROCESSED_DIR / "class_provenance.json"
DROPPED_OUT = PROCESSED_DIR / "dropped_classes.json"

LABEL_COL = PROCESSED_LABEL_COL   # processed files use "condition"

# The eight conditions separated in practice only by laboratory tests that
# this dataset does not contain.
LIVER_CLUSTER = {
    "hepatitis A", "Hepatitis B", "Hepatitis C", "Hepatitis D",
    "Hepatitis E", "Alcoholic hepatitis", "Chronic cholestasis", "Jaundice",
}

MIN_POOL = 5
CONFUSABILITY_WARN = 0.45

# Label defects -> corrected display label.  Only string-level corrections
# (typo, spacing, casing); no clinical reclassification is made here.
LABEL_FIXES: Dict[str, str] = {
    "Peptic ulcer diseae": "Peptic ulcer disease",
    "Osteoarthristis": "Osteoarthritis",
    "Dimorphic hemmorhoids(piles)": "Hemorrhoids",
    "(vertigo) Paroymsal  Positional Vertigo":
        "Benign paroxysmal positional vertigo (BPPV)",
    "Diabetes": "Diabetes",
    "Hypertension": "Hypertension",
}


def canonical(label: str) -> str:
    """Strip whitespace defects, then apply the documented label fixes."""
    stripped = str(label).strip()
    return LABEL_FIXES.get(stripped, stripped)


def load_measurements() -> tuple[dict, dict]:
    structural = {e["condition"]: e
                  for e in json.loads(STRUCTURAL.read_text(encoding="utf-8"))}
    corr = json.loads(CORROBORATION.read_text(encoding="utf-8"))
    corroboration = {r["label"]: r for r in corr["per_condition"]}
    return structural, corroboration


def evaluate(label: str, m: dict) -> dict:
    """Apply R1-R3 to one class and return its verdict."""
    fails: List[dict] = []

    if m["pool_size"] < MIN_POOL:
        fails.append({
            "rule": "R1_insufficient_symptom_pool",
            "detail": f"symptom pool {m['pool_size']} < {MIN_POOL}; "
                      f"{m['unique_profiles']} distinct profiles, "
                      f"{m['core_symptoms']} core symptoms",
        })
    if m["core_symptoms"] == 0 and m["n_signature_symptoms"] == 0:
        fails.append({
            "rule": "R2_no_distinguishing_feature",
            "detail": "no symptom appears in every row and no symptom is "
                      "unique to this class",
        })
    if label in LIVER_CLUSTER:
        fails.append({
            "rule": "R3_liver_cluster_no_lab_separation",
            "detail": "member of the liver cluster, which is separated in "
                      "practice by blood tests absent from this dataset",
        })

    return {
        "retained": not fails,
        "failed_rules": fails,
        "high_confusability": m["max_pool_jaccard"] >= CONFUSABILITY_WARN,
        "measurements": m,
    }


def main() -> Dict[str, object]:
    structural, corroboration = load_measurements()
    profiles = pd.read_csv(PROFILES)

    raw_labels = sorted(profiles[LABEL_COL].astype(str).unique())
    features = [c for c in profiles.columns
                if c not in (LABEL_COL, "source_row_count", "profile_id")]

    kept, dropped = {}, {}
    for raw in raw_labels:
        if raw not in structural:
            raise SystemExit(f"no structural measurements for {raw!r}")
        m = structural[raw]
        verdict = evaluate(str(raw).strip(), m)

        corr = corroboration.get(raw) or corroboration.get(str(raw).strip())
        if corr is None:
            raise SystemExit(f"no corroboration record for {raw!r}")

        record = {
            "original_label": raw,
            "label": canonical(raw),
            "label_corrected": canonical(raw) != raw,
            "s4_corroboration": corr["s4_verdict"],
            "hpo": corr["hpo"],
            "ddxplus": corr["ddxplus"],
            **verdict,
        }
        if verdict["retained"]:
            kept[canonical(raw)] = record
        else:
            dropped[canonical(raw)] = record

    # ---- assign provenance tiers ----------------------------------------
    # Tier 1: an independent citable source documents the condition.
    # Tier 2: associations come only from the unattributed legacy matrix.
    for rec in kept.values():
        if rec["s4_corroboration"] == "corroborated":
            rec["provenance_tier"] = "tier_1_citable"
        elif rec["s4_corroboration"] == "partial":
            rec["provenance_tier"] = "tier_1_citable"
            rec["tier_caveat"] = (
                "HPO documents this only as a susceptibility locus or a "
                "narrower subtype, not as the condition itself")
        else:
            rec["provenance_tier"] = "tier_2_uncited_legacy"

    # ---- filter and relabel --------------------------------------------
    keep_raw = {r["original_label"] for r in kept.values()}
    out = profiles[profiles[LABEL_COL].isin(keep_raw)].copy()
    out[LABEL_COL] = out[LABEL_COL].map(canonical)
    out = out.reset_index(drop=True)

    # ---- write ----------------------------------------------------------
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(TRAINING_OUT, index=False)

    tier_counts: Dict[str, int] = {}
    for r in kept.values():
        tier_counts[r["provenance_tier"]] = \
            tier_counts.get(r["provenance_tier"], 0) + 1

    provenance_doc = {
        "generated_by": "backend/ml/build_dataset.py",
        "purpose": "per-class provenance for the retained classes; records "
                   "how well each class's symptom associations are sourced",
        "tiers": {
            "tier_1_citable": "an independent citable source (HPO or "
                              "DDXPlus) documents this condition",
            "tier_2_uncited_legacy": "symptom associations come only from "
                                     "the unattributed legacy matrix; no "
                                     "citable source covers it",
        },
        "n_classes": len(kept),
        "tier_counts": tier_counts,
        "retention_rules": {
            "R1_insufficient_symptom_pool": f"pool_size < {MIN_POOL}",
            "R2_no_distinguishing_feature":
                "core_symptoms == 0 and n_signature_symptoms == 0",
            "R3_liver_cluster_no_lab_separation":
                "member of the 8-condition liver cluster",
            "high_confusability":
                f"max_pool_jaccard >= {CONFUSABILITY_WARN}; recorded as a "
                "warning only, NOT a removal rule",
        },
        "label_corrections": [
            {"from": r["original_label"], "to": r["label"]}
            for r in kept.values() if r["label_corrected"]
        ],
        "classes": {k: kept[k] for k in sorted(kept)},
    }
    PROVENANCE_OUT.write_text(json.dumps(provenance_doc, indent=2),
                              encoding="utf-8")

    dropped_doc = {
        "generated_by": "backend/ml/build_dataset.py",
        "purpose": "every removed class, with the measured rule it failed; "
                   "removed from ranked output, never deleted from the "
                   "archive",
        "n_dropped": len(dropped),
        "classes": {k: dropped[k] for k in sorted(dropped)},
        "safety_note": (
            "Removing a class from ranked output does NOT remove emergency "
            "detection. backend/ml/safety_screen.py maps emergency "
            "presentations (chest_pain, breathlessness, coma, "
            "altered_sensorium, weakness_of_one_body_side, slurred_speech, "
            "acute_liver_failure) to an emergency decision that "
            "short-circuits before any prediction, and "
            "backend/services/safety_service.py holds independent "
            "red-flag keyword lists. 'Heart attack' and 'Paralysis (brain "
            "hemorrhage)' are dropped here for data insufficiency, not "
            "because their presentations are no longer screened."
        ),
    }
    DROPPED_OUT.write_text(json.dumps(dropped_doc, indent=2),
                           encoding="utf-8")

    # ---- report ---------------------------------------------------------
    print(f"classes: {len(raw_labels)} -> {len(kept)} retained, "
          f"{len(dropped)} removed")
    print(f"rows:    {len(profiles)} -> {len(out)}")
    print(f"features unchanged: {len(features)}")
    print("\ntier counts:", json.dumps(tier_counts))
    print("\nRETAINED")
    for name in sorted(kept):
        r = kept[name]
        flag = " [confusable]" if r["high_confusability"] else ""
        corr = r["s4_corroboration"]
        print(f"  {r['provenance_tier']:20s} {corr:18s} {name}{flag}")
    print("\nREMOVED")
    for name in sorted(dropped):
        rules = "+".join(f["rule"].split("_")[0]
                         for f in dropped[name]["failed_rules"])
        print(f"  {rules:12s} {name}")

    print(f"\nwrote {TRAINING_OUT.relative_to(ROOT).as_posix()}")
    print(f"wrote {PROVENANCE_OUT.relative_to(ROOT).as_posix()}")
    print(f"wrote {DROPPED_OUT.relative_to(ROOT).as_posix()}")
    return provenance_doc


if __name__ == "__main__":
    main()
