"""Phase 3 — reproducible ingestion for the symptom/condition dataset.

What this does
--------------

Reads the **raw, unattributed** files that shipped with the project, and
writes a *reorganised* copy under ``datasets/processed/`` together with the
mapping tables and a manifest.  Every step is deterministic and logged.

1. **Preserve** -- raw files are never modified.  Each source is recorded
   with its SHA-256, byte size, row count, provenance status and licence
   status (which, for every file here, is *none stated*).
2. **Normalise symptom terminology** -- an explicit mapping from each raw
   feature name to a canonical concept, with a confidence grade:
   ``exact`` / ``normalized`` (differs only by case, space or underscore) /
   ``manual_alias`` (a hand-written bridge that string normalisation cannot
   make) / ``unmapped`` (a term in a side file that corresponds to nothing).
3. **Reconcile condition labels** -- the reference CSVs spell several
   conditions differently from the training matrix, which silently drops
   their reference text.  Detected automatically, bridged through an
   explicit alias table, and reported.
4. **Detect duplicates and contradictions** -- exact duplicate rows are
   collapsed (with the collapse count kept); identical profiles carrying
   different labels are *quarantined*, never averaged or majority-voted.
5. **Handle imbalance transparently** -- both the raw-row class balance and
   the unique-profile class balance are written out.  No oversampling, no
   synthetic rows, no SMOTE.
6. **Separate sources** -- only the symptom matrix becomes training data.
   The reference CSVs stay reference CSVs; they are documented, not merged.

What this does **not** do
------------------------

No record is invented, no label is guessed, no LLM-generated row is added,
and no synthetic patient is created.  If a value is missing it stays
missing.  The processed set is a *reorganisation* of the raw set and claims
nothing more.

Run from the project root::

    python -m backend.ml.ingest
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from backend.ml.dataset import (
    CONDITION_ALIASES_PATH,
    LABEL_COL,
    MANIFEST_PATH,
    PROCESSED_DIR,
    PROCESSED_LABEL_COL,
    PROCESSED_META_COLS,
    PROFILES_PATH,
    RAW_TRAINING,
    ROOT,
    SYMPTOM_MAPPING_PATH,
    sha256,
)

# --------------------------------------------------------------------------- #
# Explicit, hand-reviewed bridges.
#
# These are STRING reconciliations only.  They assert that two spellings in
# two files denote the same token -- they make no clinical claim whatsoever.
# Each entry records why it exists so a reviewer can re-check it.
# --------------------------------------------------------------------------- #

# Side-file spellings that string normalisation alone cannot reach.
SYMPTOM_ALIASES: Dict[str, Tuple[str, str]] = {
    # severity CSV drops the space: "foul_smell_ofurine"
    "foul_smell_ofurine": ("foul_smell_of urine",
                           "severity CSV omits the space in 'of urine'"),
}

# Model label -> the spelling used by one or more reference CSVs.
# Verified by inspection against the files listed in ``seen_in``.
CONDITION_ALIAS_RULES: List[Dict[str, str]] = [
    {"canonical": "Peptic ulcer diseae",
     "alias": "Peptic ulcer disease",
     "reason": "training matrix misspells 'disease' as 'diseae'; "
               "description/diets/medications/workout/ayurvedic use the "
               "correct spelling"},
    {"canonical": "Osteoarthristis",
     "alias": "Osteoarthritis",
     "reason": "training matrix misspells 'Osteoarthritis'; ayurvedic.csv "
               "uses the correct spelling"},
    {"canonical": "Dimorphic hemmorhoids(piles)",
     "alias": "Dimorphic hemorrhoids (piles)",
     "reason": "training matrix misspells 'hemorrhoids' and omits the space "
               "before the parenthesis; ayurvedic.csv uses the correct "
               "spelling"},
    {"canonical": "Paralysis (brain hemorrhage)",
     "alias": "Paralysis (brain hemorrhage",
     "reason": "ayurvedic.csv is missing the closing parenthesis"},
]

# The unattributed reference CSVs were retired from ``datasets/`` to the
# versioned archive (they carry no licence, author or citation).  Ingest
# still reads them -- from the archive -- because the point of this file is
# to reconcile *spellings* across the originals so reference text is never
# silently dropped on a re-run.  Nothing in the product serves their content.
ARCHIVE_REFERENCE_DIR = "datasets/archive/v1_unattributed_originals/datasets"

REFERENCE_FILES = [
    (f"{ARCHIVE_REFERENCE_DIR}/description.csv", "Disease",
     "condition descriptions"),
    (f"{ARCHIVE_REFERENCE_DIR}/precautions_df.csv", "Disease",
     "precaution lists"),
    (f"{ARCHIVE_REFERENCE_DIR}/diets.csv", "Disease", "diet guidance"),
    (f"{ARCHIVE_REFERENCE_DIR}/medications.csv", "Disease",
     "medication text (not used by the product)"),
    (f"{ARCHIVE_REFERENCE_DIR}/ayurvedic.csv", "Disease",
     "ayurvedic formulation text"),
    (f"{ARCHIVE_REFERENCE_DIR}/workout_df.csv", "disease",
     "workout guidance"),
]

SOURCE_NOTES = {
    "Training.csv": {
        "role": "authoritative symptom x condition binary matrix",
        "provenance": "undocumented — no author, citation, date or version",
        "licence": "none stated",
        "limitations": [
            "no patient identifiers, demographics, outcomes or dates",
            "93.8% of rows are exact duplicates of another row",
            "only 304 distinct symptom profiles behind 4,920 rows",
            "classes are perfectly balanced at 120 rows each, which does "
            "not occur by chance in observed cohorts",
            "structurally consistent with synthetic or association-derived "
            "construction; it is NOT observed patient data",
        ],
    },
    "datasets/symtoms_df.csv": {
        "role": "long-form view of the same matrix",
        "provenance": "undocumented",
        "licence": "none stated",
        "limitations": [
            "truncated to 4 symptom columns; 3714 rows of Training.csv have "
            "more than 4 symptoms",
            "348 rows have an empty symptom slot, which means 'fewer than "
            "4 symptoms', not 'unknown'",
            "must not be used to reconstruct the matrix",
        ],
    },
    "datasets/archive/v1_unattributed_originals/datasets/Symptom-severity"
    ".csv": {
        "role": "hand-assigned symptom severity weights",
        "provenance": "undocumented; weights have no stated rationale",
        "licence": "none stated",
        "limitations": [
            "RETIRED from datasets/: the product no longer shows a numeric "
            "symptom weight at all",
            "contains a row 'prognosis' — the label column leaked into the "
            "symptom list",
            "'fluid_overload' appears twice with conflicting weights (6 and 4)",
            "four spellings do not match the training matrix features",
        ],
    },
    "datasets/archive/v1_unattributed_originals/datasets/description.csv": {
        "role": "reference prose per condition",
        "provenance": "unattributed short summaries",
        "licence": "none stated",
        "limitations": [
            "RETIRED: replaced by datasets/reference/conditions.csv",
            "no citation, no author, no clinical review",
        ],
    },
    "datasets/archive/v1_unattributed_originals/datasets/precautions_df.csv": {
        "role": "precaution bullets per condition",
        "provenance": "unattributed",
        "licence": "none stated",
        "limitations": [
            "RETIRED: replaced by datasets/reference/conditions.csv",
            "no citation, no author, no clinical review",
        ],
    },
    "datasets/archive/v1_unattributed_originals/datasets/diets.csv": {
        "role": "diet bullets per condition",
        "provenance": "unattributed",
        "licence": "none stated",
        "limitations": [
            "RETIRED: no open-licensed replacement was transcribed, so the "
            "product now serves generic diet wording",
            "no citation, no author, no clinical review",
        ],
    },
    "datasets/archive/v1_unattributed_originals/datasets/medications.csv": {
        "role": "medication text per condition",
        "provenance": "unattributed",
        "licence": "none stated",
        "limitations": [
            "RETIRED and deliberately EXCLUDED from the product: surfacing "
            "it would amount to prescribing",
        ],
    },
    "datasets/archive/v1_unattributed_originals/datasets/ayurvedic.csv": {
        "role": "ayurvedic formulation text per condition",
        "provenance": "unattributed",
        "licence": "none stated",
        "limitations": [
            "RETIRED: the ayurvedic section is now always empty",
            "no citation, no author, no clinical review",
        ],
    },
    "datasets/archive/v1_unattributed_originals/datasets/workout_df.csv": {
        "role": "workout bullets per condition",
        "provenance": "unattributed",
        "licence": "none stated",
        "limitations": [
            "RETIRED: replaced by generic lifestyle wording",
            "no citation, no author, no clinical review",
            "the file is misnamed — its 'workout' column holds diet and "
            "lifestyle lines",
        ],
    },
}

CONFIDENCE_ORDER = {"exact": 0, "normalized": 1, "manual_alias": 2,
                    "unmapped": 3}


# --------------------------------------------------------------------------- #
# terminology helpers
# --------------------------------------------------------------------------- #
def normalize_term(term: object) -> str:
    """Canonical string form used only for *matching*, never for display."""
    text = str(term).strip().lower()
    text = text.replace(".1", "") if text.endswith(".1") else text
    text = re.sub(r"[\s_]+", "_", text)
    text = re.sub(r"_{2,}", "_", text)
    text = text.strip("_")
    return text


def grade_match(raw: str, other: str) -> Optional[str]:
    """How confidently ``other`` (side file) refers to feature ``raw``."""
    if raw == other:
        return "exact"
    if normalize_term(raw) == normalize_term(other):
        return "normalized"
    if normalize_term(raw) in {normalize_term(k) for k in SYMPTOM_ALIASES}:
        return "manual_alias"
    return None


# --------------------------------------------------------------------------- #
# step 1 — source registry
# --------------------------------------------------------------------------- #
def source_registry() -> List[Dict[str, object]]:
    paths = [RAW_TRAINING,
             ROOT / "datasets" / "symtoms_df.csv",
             ROOT / ARCHIVE_REFERENCE_DIR / "Symptom-severity.csv",
             *[ROOT / rel for rel, _, _ in REFERENCE_FILES]]
    registry: List[Dict[str, object]] = []
    for path in paths:
        if not path.exists():
            continue
        rel = path.relative_to(ROOT).as_posix()
        note = SOURCE_NOTES.get(rel) or SOURCE_NOTES.get(path.name) or {
            "role": "unclassified", "provenance": "undocumented",
            "licence": "none stated", "limitations": []}
        entry: Dict[str, object] = {
            "path": rel,
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
            **note,
        }
        if path.suffix == ".csv":
            try:
                entry["rows"] = int(len(pd.read_csv(path)))
            except Exception as exc:  # pragma: no cover
                entry["rows"] = f"unreadable: {exc}"
        registry.append(entry)
    return registry


# --------------------------------------------------------------------------- #
# step 2 — symptom terminology mapping
# --------------------------------------------------------------------------- #
def build_symptom_mapping(features: List[str]) -> Dict[str, object]:
    severity_path = ROOT / ARCHIVE_REFERENCE_DIR / "Symptom-severity.csv"
    severity_terms: List[str] = []
    if severity_path.exists():
        severity_terms = [str(v) for v in
                          pd.read_csv(severity_path)["Symptom"].tolist()]

    longform_path = ROOT / "datasets" / "symtoms_df.csv"
    longform_terms: List[str] = []
    if longform_path.exists():
        lf = pd.read_csv(longform_path)
        for col in [c for c in lf.columns if c.startswith("Symptom_")]:
            longform_terms.extend(str(v) for v in lf[col].dropna().unique())

    canonical_by_norm = {normalize_term(f): f for f in features}
    concepts: List[Dict[str, object]] = []
    unmatched: List[Dict[str, str]] = []

    for feature in features:
        synonyms: List[Dict[str, str]] = []
        for source, terms in (
                (f"{ARCHIVE_REFERENCE_DIR}/Symptom-severity.csv",
                 severity_terms),
                ("datasets/symtoms_df.csv", longform_terms)):
            seen = set()
            for term in terms:
                if term in seen:
                    continue
                seen.add(term)
                grade = grade_match(feature, term)
                if grade is None and normalize_term(term) in canonical_by_norm:
                    grade = "normalized"
                if grade:
                    synonyms.append({"term": term, "source": source,
                                     "confidence": grade})
        concepts.append({
            "canonical_key": feature,
            "normalized_key": normalize_term(feature),
            "defects": _feature_defects(feature),
            "synonyms": synonyms,
            "max_confidence": _best_confidence(synonyms, feature),
        })

    # Side-file terms that correspond to no feature at all.
    all_side_terms = set(severity_terms) | set(longform_terms)
    for term in sorted(all_side_terms):
        if term in features:
            continue
        if normalize_term(term) in canonical_by_norm:
            continue
        if normalize_term(term) in {normalize_term(k) for k in SYMPTOM_ALIASES}:
            continue
        unmatched.append({
            "term": term,
            "reason": "no feature in Training.csv normalises to this string",
        })

    # Conflicting severity weights for the same symptom.
    conflicts: List[Dict[str, object]] = []
    if severity_path.exists():
        sev = pd.read_csv(severity_path)
        for name, group in sev.groupby(sev["Symptom"].map(normalize_term)):
            weights = sorted(set(int(w) for w in group["weight"]))
            if len(weights) > 1:
                conflicts.append({
                    "normalized_term": name,
                    "spellings": sorted(set(str(s) for s in group["Symptom"])),
                    "weights": weights,
                })

    return {
        "generated_by": "backend/ml/ingest.py",
        "purpose": "explicit symptom terminology mapping with confidence "
                   "grades; string reconciliation only, no clinical claim",
        "confidence_levels": {
            "exact": "identical spelling in both files",
            "normalized": "differs only by case, whitespace or underscore",
            "manual_alias": "hand-written bridge that normalisation cannot "
                            "make; reason recorded per entry",
            "unmapped": "no corresponding feature; reported, never guessed",
        },
        "n_features": len(features),
        "concepts": concepts,
        "unmatched_side_terms": unmatched,
        "manual_symptom_aliases": [
            {"alias": k, "canonical": v[0], "reason": v[1]}
            for k, v in SYMPTOM_ALIASES.items()
        ],
        "conflicting_severity_weights": conflicts,
        "raw_feature_names_unchanged": True,
        "note": (
            "The 132 feature keys are kept byte-identical to Training.csv "
            "because the trained model, the symptom catalogue and the API "
            "all address features by those keys. This table records how "
            "each key relates to the spellings used in the side files."
        ),
    }


def _feature_defects(feature: str) -> List[str]:
    defects = []
    if re.search(r"\s", feature):
        defects.append("contains whitespace")
    if feature.endswith(".1"):
        defects.append("duplicate column name disambiguated by pandas "
                       "(.1 suffix)")
    if feature != feature.strip():
        defects.append("leading/trailing whitespace")
    if re.search(r"_{2,}", feature):
        defects.append("repeated underscore")
    return defects


def _best_confidence(synonyms: List[Dict[str, str]], feature: str) -> str:
    if not synonyms:
        return "exact" if not _feature_defects(feature) else "normalized"
    best = min(synonyms, key=lambda s: CONFIDENCE_ORDER[s["confidence"]])
    return str(best["confidence"])


# --------------------------------------------------------------------------- #
# step 3 — condition label reconciliation
# --------------------------------------------------------------------------- #
def build_condition_aliases(labels: List[str]) -> Dict[str, object]:
    canonical_by_norm = {normalize_term(l): l for l in labels}
    resolved: List[Dict[str, object]] = []
    unresolved: List[Dict[str, str]] = []

    for rel, col, purpose in REFERENCE_FILES:
        path = ROOT / rel
        if not path.exists():
            continue
        df = pd.read_csv(path)
        if col not in df.columns:
            continue
        for term in sorted(set(df[col].astype(str))):
            if term in labels:
                continue
            norm = normalize_term(term)
            if norm in canonical_by_norm:
                canonical = canonical_by_norm[norm]
                resolved.append({
                    "canonical": canonical, "alias": term, "file": rel,
                    "confidence": "normalized",
                    "reason": "differs only by case or whitespace",
                })
                continue
            rule = next((r for r in CONDITION_ALIAS_RULES
                         if r["alias"] == term), None)
            if rule and rule["canonical"] in labels:
                resolved.append({
                    "canonical": rule["canonical"], "alias": term,
                    "file": rel, "confidence": "manual_alias",
                    "reason": rule["reason"],
                })
                continue
            unresolved.append({"alias": term, "file": rel,
                               "purpose": purpose})

    # Also register the canonical -> canonical spellings of the manual rules
    # so a correct-spelling lookup resolves even when the alias was absent.
    for rule in CONDITION_ALIAS_RULES:
        if rule["canonical"] in labels:
            resolved.append({
                "canonical": rule["canonical"], "alias": rule["canonical"],
                "file": "(self)", "confidence": "exact",
                "reason": "model label",
            })

    return {
        "generated_by": "backend/ml/ingest.py",
        "purpose": "reconcile condition spellings between the training "
                   "matrix and the reference CSVs so reference text is not "
                   "silently dropped. String reconciliation only.",
        "confidence_levels": {
            "exact": "identical spelling",
            "normalized": "differs only by case or whitespace",
            "manual_alias": "hand-reviewed bridge; reason recorded",
        },
        "model_labels": labels,
        "aliases": sorted(resolved, key=lambda a: (a["canonical"], a["file"])),
        "unresolved_reference_terms": unresolved,
        "defects_detected": [
            "training matrix misspells 'Peptic ulcer disease' as "
            "'Peptic ulcer diseae'",
            "training matrix misspells 'Osteoarthritis' as 'Osteoarthristis'",
            "training matrix misspells 'Dimorphic hemorrhoids (piles)' as "
            "'Dimorphic hemmorhoids(piles)'",
            "ayurvedic.csv is missing the closing parenthesis on "
            "'Paralysis (brain hemorrhage'",
            "training matrix carries trailing whitespace on 'Diabetes ' and "
            "'Hypertension '",
        ],
        "applied_by": "backend/ml/knowledge.py (reference-text lookup only; "
                      "model class labels are unchanged)",
    }


# --------------------------------------------------------------------------- #
# steps 4-5 — deduplicate, check contradictions, report balance
# --------------------------------------------------------------------------- #
def build_profiles(
    X: pd.DataFrame, y: pd.Series, features: List[str]
) -> Tuple[pd.DataFrame, Dict[str, object]]:
    """Collapse exact duplicate rows; quarantine contradictory profiles."""
    labels = y.astype(str)
    buckets: Dict[Tuple[int, ...], Dict[str, object]] = {}
    for idx, (vec, lab) in enumerate(zip(X.to_numpy(), labels.tolist())):
        key = tuple(int(v) for v in vec)
        bucket = buckets.setdefault(key, {"labels": Counter(), "rows": 0,
                                          "first_index": idx})
        bucket["labels"][lab] += 1
        bucket["rows"] += 1

    contradictions: List[Dict[str, object]] = []
    rows: List[Dict[str, object]] = []
    for key, bucket in buckets.items():
        if len(bucket["labels"]) > 1:
            symptoms = [features[i] for i, v in enumerate(key) if v]
            contradictions.append({
                "symptoms": symptoms,
                "labels": dict(bucket["labels"]),
                "source_rows": bucket["rows"],
            })
            continue  # quarantined, never emitted
        label = next(iter(bucket["labels"]))
        rows.append({
            **{features[i]: key[i] for i in range(len(features))},
            PROCESSED_LABEL_COL: label,
            "source_row_count": bucket["rows"],
            "profile_id": _profile_id(key),
        })

    profile_frame = pd.DataFrame(rows, columns=[
        *features, *PROCESSED_META_COLS])

    raw_counts = Counter(labels.tolist())
    dedup_counts = Counter(profile_frame[PROCESSED_LABEL_COL].tolist())
    balance = {
        "raw_rows_per_class": dict(sorted(raw_counts.items())),
        "unique_profiles_per_class": dict(sorted(dedup_counts.items())),
        "raw_min": min(raw_counts.values()),
        "raw_max": max(raw_counts.values()),
        "dedup_min": min(dedup_counts.values()),
        "dedup_max": max(dedup_counts.values()),
        "imbalance_raw_ratio": round(max(raw_counts.values())
                                     / min(raw_counts.values()), 3),
        "imbalance_dedup_ratio": round(max(dedup_counts.values())
                                       / min(dedup_counts.values()), 3),
        "policy": (
            "No oversampling, undersampling or synthetic augmentation is "
            "applied. Deduplication alone changes the class balance because "
            "classes were padded to 120 rows by repeating a handful of "
            "profiles. Training compensates with class_weight='balanced', "
            "which is recorded in the training manifest."
        ),
    }

    report = {
        "input_rows": int(len(X)),
        "unique_profiles": int(len(buckets)),
        "collapsed_duplicate_rows": int(len(X) - len(buckets)),
        "contradictory_profiles": len(contradictions),
        "contradictions": contradictions,
        "emitted_rows": int(len(profile_frame)),
        "rows_dropped_as_contradictory": int(
            sum(c["source_rows"] for c in contradictions)),
        "symptoms_per_profile": {
            "min": int(profile_frame[features].sum(axis=1).min()),
            "median": float(profile_frame[features].sum(axis=1).median()),
            "max": int(profile_frame[features].sum(axis=1).max()),
            "profiles_with_2_or_fewer": int(
                (profile_frame[features].sum(axis=1) <= 2).sum()),
        },
        "class_balance": balance,
    }
    return profile_frame, report


def _profile_id(key: Tuple[int, ...]) -> str:
    import hashlib

    payload = ",".join(str(v) for v in key).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


# --------------------------------------------------------------------------- #
# driver
# --------------------------------------------------------------------------- #
def run() -> Dict[str, object]:
    from backend.ml.dataset import load_raw_training

    X, y, features = load_raw_training()

    # Value-domain check.  Missing values are *preserved*, never filled.
    values = set(pd.unique(X.to_numpy().ravel()).tolist())
    non_binary = sorted(v for v in values if not (v in (0, 1)
                                                  or (isinstance(v, float)
                                                      and pd.isna(v))))
    if non_binary:
        raise SystemExit(
            f"Refusing to ingest: non-binary values {non_binary} in the "
            "symptom matrix. Fix the source rather than coercing it."
        )
    missing_cells = int(X.isna().sum().sum())

    profile_frame, dedup_report = build_profiles(X, y, features)
    symptom_mapping = build_symptom_mapping(features)
    condition_aliases = build_condition_aliases(
        sorted(set(y.astype(str))))

    # ---- write ------------------------------------------------------------
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    profile_frame.to_csv(PROFILES_PATH, index=False)
    SYMPTOM_MAPPING_PATH.write_text(
        json.dumps(symptom_mapping, indent=2), encoding="utf-8")
    CONDITION_ALIASES_PATH.write_text(
        json.dumps(condition_aliases, indent=2), encoding="utf-8")

    transformations = [
        "raw files read in place and left byte-identical (SHA-256 recorded)",
        "value domain validated: only 0/1 permitted; missing cells preserved "
        f"as missing ({missing_cells} found)",
        "symptom terminology mapped with confidence grades "
        f"({symptom_mapping['n_features']} features)",
        "condition spellings reconciled against six reference CSVs "
        f"({len(condition_aliases['aliases'])} alias entries, "
        f"{len(condition_aliases['unresolved_reference_terms'])} reference "
        "terms still unresolved)",
        f"exact duplicate rows collapsed: {dedup_report['input_rows']} -> "
        f"{dedup_report['unique_profiles']} unique profiles",
        f"contradictory profiles quarantined: "
        f"{dedup_report['contradictory_profiles']}",
        "class balance recorded for both representations; no resampling "
        "performed",
        "reference CSVs kept separate — not merged into the training matrix",
    ]

    manifest = {
        "generated_by": "backend/ml/ingest.py",
        "pipeline_version": 1,
        "raw_untouched": True,
        "synthetic_rows_added": 0,
        "records_invented": 0,
        "sources": source_registry(),
        "outputs": {
            "profiles": {
                "path": PROFILES_PATH.relative_to(ROOT).as_posix(),
                "rows": int(len(profile_frame)),
                "columns": list(profile_frame.columns),
                "sha256": sha256(PROFILES_PATH),
            },
            "symptom_mapping": SYMPTOM_MAPPING_PATH.relative_to(ROOT).as_posix(),
            "condition_aliases": CONDITION_ALIASES_PATH.relative_to(ROOT).as_posix(),
        },
        "deduplication": dedup_report,
        "transformations": transformations,
        "compatibility": {
            "feature_keys_unchanged": True,
            "class_labels_unchanged": True,
            "n_features": len(features),
            "n_classes": int(profile_frame[PROCESSED_LABEL_COL].nunique()),
            "note": (
                "Feature keys and class labels are deliberately kept "
                "byte-identical to the raw file so the trained model, the "
                "symptom catalogue, the API contract and the existing test "
                "suite stay valid. Terminology problems are recorded in the "
                "mapping tables instead of being silently rewritten."
            ),
        },
        "limitations": [
            "Every source in this manifest is unattributed and unlicensed. "
            "Provenance cannot be recovered from the files themselves.",
            "The processed set contains no patient-level information: no "
            "identifiers, demographics, durations, severities or outcomes.",
            "Deduplication removes repetition; it does not add information. "
            "304 distinct profiles across 41 classes is a very small "
            "learning problem.",
            "No external dataset was merged in, because none was verified "
            "as both licence-compatible and task-appropriate at ingest "
            "time. See reports/phase2_data_sources.md.",
            "Nothing produced here is clinical evidence, and no accuracy "
            "measured on it may be presented as clinical performance.",
        ],
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"wrote {PROFILES_PATH.relative_to(ROOT).as_posix()} "
          f"({len(profile_frame)} profiles, {len(features)} features)")
    print(f"wrote {SYMPTOM_MAPPING_PATH.relative_to(ROOT).as_posix()}")
    print(f"wrote {CONDITION_ALIASES_PATH.relative_to(ROOT).as_posix()}")
    print(f"wrote {MANIFEST_PATH.relative_to(ROOT).as_posix()}")
    print(f"collapsed {dedup_report['collapsed_duplicate_rows']} duplicate "
          f"rows; quarantined {dedup_report['contradictory_profiles']} "
          "contradictory profiles")
    return manifest


def main() -> None:
    run()


if __name__ == "__main__":
    main()
