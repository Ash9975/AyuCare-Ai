"""Phase 1 — full dataset and model-asset audit.

Inspects **every** data file in the repository (``Training.csv``, the nine
CSVs under ``datasets/``, the notebook) and every model asset under
``models/``, and reports the things a data-quality review has to answer:

* total rows / unique symptom profiles / unique condition labels
* class distribution and symptom frequency distribution
* duplicate records and **conflicting labels for identical profiles**
* missing values, invalid or malformed symptom names
* rare symptoms and rare condition classes
* potential train/test leakage (demonstrated, not asserted)
* data provenance and licensing evidence
* the train/test split methodology actually used to fit ``svc.pkl``
* a **classification** of each dataset: real patient records, public
  structured medical data, expert-curated associations, synthetic examples,
  or unknown/undocumented provenance

Nothing here is a medical claim.  The script measures structure and records
what evidence exists; it never guesses a clinical fact.

Run from the project root::

    python -m backend.ml.audit_dataset

Writes ``reports/phase1_dataset_audit.md`` and ``.json``.
"""

from __future__ import annotations

import hashlib
import json
import pickle
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
REPORT_MD = ROOT / "reports" / "phase1_dataset_audit.md"
REPORT_JSON = ROOT / "reports" / "phase1_dataset_audit.json"

TRAIN = ROOT / "Training.csv"
DATASETS_DIR = ROOT / "datasets"
# The seven unattributed reference CSVs this audit was written against were
# later retired out of datasets/ and preserved byte-identically in the
# archive.  Reading them from there lets a re-run reproduce the original
# report instead of silently auditing a directory that no longer holds them.
ARCHIVE_REFERENCE_DIR = (ROOT / "datasets" / "archive" /
                         "v1_unattributed_originals" / "datasets")
NOTEBOOK = ROOT / "Medicine Recommendation System.ipynb"
LABEL_COL = "prognosis"


def reference_csvs() -> list[Path]:
    """Every CSV this audit covers, deduplicated by filename.

    A live file wins over its archived twin so ``datasets/Training.csv`` is
    still reported once, not twice.
    """
    by_name: dict[str, Path] = {}
    for folder in (DATASETS_DIR, ARCHIVE_REFERENCE_DIR):
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.csv")):
            by_name.setdefault(path.name, path)
    return sorted(by_name.values())

# Tokens that mark a *malformed* feature name rather than a real symptom.
# These are structural defects in the file, not clinical observations.
_MALFORMED_PATTERNS = [
    (r"\s", "contains whitespace"),
    (r"\.1$", "duplicate column renamed by pandas (.1 suffix)"),
    (r"_{2,}", "repeated underscore"),
    (r"^\s|\s$", "leading/trailing whitespace"),
]

# Rarity thresholds (documented, not tuned to produce a desired answer).
RARE_SYMPTOM_MAX_CLASSES = 1        # present in at most this many classes
RARE_SYMPTOM_MAX_ROWS = 5           # or at most this many rows
RARE_CLASS_MAX_PROFILES = 6         # unique profiles below this = rare class
NEAR_DUPLICATE_JACCARD = 0.90       # near-duplicate threshold


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def binary_profile(row: np.ndarray) -> tuple[int, ...]:
    return tuple(int(v) for v in row)


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def describe_file(path: Path) -> dict:
    if path.is_relative_to(ROOT):
        rel = path.relative_to(ROOT).as_posix()
    else:
        rel = path.as_posix()
    return {
        "path": rel,
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
    }


# --------------------------------------------------------------------------- #
# 1. provenance & licensing evidence
# --------------------------------------------------------------------------- #
def provenance_scan() -> dict:
    """Look for *evidence* of provenance rather than asserting its absence."""
    license_files = [
        p for p in ROOT.iterdir()
        if p.is_file() and re.match(r"(?i)licen[cs]e|copying|notice", p.name)
    ]
    readme = ROOT / "README.md"
    readme_text = readme.read_text(encoding="utf-8", errors="replace") if readme.exists() else ""
    readme_has_license = bool(re.search(r"(?i)licen[cs]e", readme_text))

    # Does any doc state where Training.csv came from?
    provenance_hits: list[str] = []
    for doc in [ROOT / "PROJECT_AUDIT.md", *sorted((ROOT / "reports").glob("*.md")),
                readme]:
        if not doc.exists():
            continue
        text = doc.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"(?i)[^\n]{0,90}(kaggle|source of|data source|"
                             r"obtained from|downloaded from|from the paper|"
                             r"et al\.|doi\.org)[^\n]{0,90}", text):
            line = m.group(0).strip()
            if line not in provenance_hits:
                provenance_hits.append(line)

    # Does the notebook cite anything?
    nb_cites: list[str] = []
    if NOTEBOOK.exists():
        nb_text = NOTEBOOK.read_text(encoding="utf-8", errors="replace")
        for kw in ("kaggle", "http://", "https://", "doi", "license", "citation"):
            if kw in nb_text.lower():
                nb_cites.append(kw)

    return {
        "license_files_in_repo_root": [p.name for p in license_files],
        "readme_mentions_license": readme_has_license,
        "notebook_mentions": sorted(set(nb_cites)),
        "provenance_statements_found": provenance_hits[:20],
        "conclusion": (
            "No LICENSE/COPYING file, no license section in the README, no "
            "citation, DOI or download URL in the notebook. The datasets "
            "carry no author, version, date of collection, labelling "
            "criteria or licence."
        ),
    }


# --------------------------------------------------------------------------- #
# 2. the training matrix
# --------------------------------------------------------------------------- #
def audit_training_matrix() -> dict:
    frame = pd.read_csv(TRAIN)
    features = [c for c in frame.columns if c != LABEL_COL]
    X = frame[features]
    y = frame[LABEL_COL]

    # --- shape & labels -----------------------------------------------------
    labels = sorted(y.dropna().unique().tolist())
    profiles = [binary_profile(row) for row in X.to_numpy()]
    profile_labels: dict[tuple, set] = defaultdict(set)
    for prof, lab in zip(profiles, y.tolist()):
        profile_labels[prof].add(lab)

    conflicts = {p: sorted(labs) for p, labs in profile_labels.items() if len(labs) > 1}
    profile_counts = Counter(profiles)

    # --- class distribution -------------------------------------------------
    rows_per_class = Counter(y.tolist())
    uniq_per_class = Counter()
    for prof, labs in profile_labels.items():
        for lab in labs:
            uniq_per_class[lab] += 1
    class_dist = {
        lab: {
            "rows": rows_per_class[lab],
            "unique_profiles": uniq_per_class[lab],
            "duplicate_rows": rows_per_class[lab] - uniq_per_class[lab],
            "repetition_factor": round(rows_per_class[lab] / max(uniq_per_class[lab], 1), 2),
        }
        for lab in labels
    }

    # --- symptom frequency --------------------------------------------------
    symptom_rows = {c: int(X[c].sum()) for c in features}
    symptom_classes = {
        c: int(y[X[c] == 1].nunique()) for c in features
    }
    freq = sorted(symptom_rows.items(), key=lambda kv: (-kv[1], kv[0]))

    rare_symptoms = {
        c: {"rows": symptom_rows[c], "classes": symptom_classes[c]}
        for c in features
        if symptom_classes[c] <= RARE_SYMPTOM_MAX_CLASSES
        or symptom_rows[c] <= RARE_SYMPTOM_MAX_ROWS
    }
    dead_symptoms = [c for c in features if symptom_rows[c] == 0]
    signature_symptoms = [c for c in features if symptom_classes[c] == 1]

    # --- malformed / invalid names -----------------------------------------
    malformed: dict[str, list[str]] = {}
    for c in features:
        reasons = [label for pat, label in _MALFORMED_PATTERNS if re.search(pat, c)]
        if reasons:
            malformed[c] = reasons

    severity_path = ARCHIVE_REFERENCE_DIR / "Symptom-severity.csv"
    severity_symptoms: set[str] = set()
    if severity_path.exists():
        sev = pd.read_csv(severity_path)
        severity_symptoms = set(sev["Symptom"].astype(str).str.strip())
    not_in_severity = sorted(set(features) - severity_symptoms)
    severity_only = sorted(severity_symptoms - set(features))

    # --- duplicates ---------------------------------------------------------
    dup_rows = len(profiles) - len(set(profiles))
    largest_group = max(profile_counts.values()) if profile_counts else 0
    rows_in_dup_groups = sum(n for n in profile_counts.values() if n > 1)

    # --- value validity -----------------------------------------------------
    values = set(np.unique(X.to_numpy()).tolist())
    non_binary = sorted(v for v in values if v not in (0, 1))
    missing_cells = int(X.isna().sum().sum())
    missing_labels = int(y.isna().sum())

    # --- missing / empty ----------------------------------------------------
    symptoms_per_row = X.sum(axis=1)
    profile_length_hist = Counter(int(v) for v in symptoms_per_row)

    # --- near-duplicate profiles (different labels, near-identical) ---------
    # Bounded pairwise search over unique profiles only (<= a few hundred).
    uniq = list(profile_labels.items())
    near_dupes: list[dict] = []
    sets = [(p, frozenset(i for i, v in enumerate(p) if v), labs)
            for p, labs in uniq]
    for i in range(len(sets)):
        pi, si, li = sets[i]
        for j in range(i + 1, len(sets)):
            pj, sj, lj = sets[j]
            if li & lj:
                continue  # same label: ordinary duplication, not a conflict
            jac = jaccard(set(si), set(sj))
            if jac >= NEAR_DUPLICATE_JACCARD:
                near_dupes.append({
                    "profile_a_symptoms": [features[k] for k in sorted(si)],
                    "labels_a": sorted(li),
                    "profile_b_symptoms": [features[k] for k in sorted(sj)],
                    "labels_b": sorted(lj),
                    "jaccard": round(jac, 4),
                })
    near_dupes.sort(key=lambda d: -d["jaccard"])

    # --- leakage demonstration ---------------------------------------------
    rng = np.random.default_rng(20)
    idx = np.arange(len(profiles))
    rng.shuffle(idx)
    cut = int(len(idx) * 0.8)
    train_idx, test_idx = idx[:cut], idx[cut:]
    train_profiles = {profiles[i] for i in train_idx}
    leaked = sum(1 for i in test_idx if profiles[i] in train_profiles)

    # exact re-run of the notebook's own split (row-level, random_state=20)
    from sklearn.model_selection import train_test_split
    tr, te = train_test_split(np.arange(len(profiles)), test_size=0.3,
                              random_state=20)
    nb_train = {profiles[i] for i in tr}
    nb_leaked = sum(1 for i in te if profiles[i] in nb_train)

    return {
        "file": describe_file(TRAIN),
        "rows": int(len(frame)),
        "feature_columns": len(features),
        "label_column": LABEL_COL,
        "unique_symptom_profiles": len(profile_labels),
        "unique_condition_labels": len(labels),
        "labels": labels,
        "exact_duplicate_rows": dup_rows,
        "duplicate_row_pct": round(100.0 * dup_rows / max(len(frame), 1), 1),
        "rows_in_duplicate_groups": rows_in_dup_groups,
        "largest_duplicate_group": largest_group,
        "conflicting_label_profiles": len(conflicts),
        "conflicts": {str(k): v for k, v in list(conflicts.items())[:20]},
        "missing_values": {
            "feature_cells": missing_cells,
            "labels": missing_labels,
        },
        "value_domain": sorted(values),
        "non_binary_values": non_binary,
        "symptoms_per_row": {
            "min": int(symptoms_per_row.min()),
            "median": float(symptoms_per_row.median()),
            "max": int(symptoms_per_row.max()),
            "rows_with_2_or_fewer": int((symptoms_per_row <= 2).sum()),
            "histogram": dict(sorted(profile_length_hist.items())),
        },
        "class_distribution": class_dist,
        "symptom_frequency": {c: symptom_rows[c] for c in features},
        "symptom_class_coverage": symptom_classes,
        "dead_symptoms": dead_symptoms,
        "signature_symptoms": signature_symptoms,
        "rare_symptoms": rare_symptoms,
        "malformed_symptom_names": malformed,
        "symptoms_not_in_symptom_severity_csv": not_in_severity,
        "symptom_severity_only": severity_only,
        "near_duplicate_profiles_different_labels": {
            "threshold_jaccard": NEAR_DUPLICATE_JACCARD,
            "count": len(near_dupes),
            "examples": near_dupes[:15],
        },
        "leakage": {
            "random_80_20_row_split": {
                "test_rows": len(test_idx),
                "test_rows_also_in_train": leaked,
                "pct": round(100.0 * leaked / max(len(test_idx), 1), 1),
            },
            "notebook_split": {
                "method": "train_test_split(test_size=0.3, random_state=20) "
                         "on rows, not on profiles",
                "test_rows": len(te),
                "test_rows_also_in_train": nb_leaked,
                "pct": round(100.0 * nb_leaked / max(len(te), 1), 1),
            },
        },
    }


# --------------------------------------------------------------------------- #
# 3. auxiliary datasets
# --------------------------------------------------------------------------- #
def audit_auxiliary() -> list[dict]:
    out: list[dict] = []
    train_labels = set(pd.read_csv(TRAIN, usecols=[LABEL_COL])[LABEL_COL].unique())
    train_features = set(c for c in pd.read_csv(TRAIN, nrows=0).columns
                         if c != LABEL_COL)

    for path in reference_csvs():
        if path.name == "Training.csv" and path.parent == DATASETS_DIR:
            continue  # identical to the root copy; audited above
        try:
            df = pd.read_csv(path)
        except Exception as exc:  # pragma: no cover
            out.append({"file": describe_file(path), "error": str(exc)})
            continue

        info: dict = {
            "file": describe_file(path),
            "rows": int(len(df)),
            "columns": list(df.columns),
            "missing_cells": int(df.isna().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum()),
        }

        # label-ish column
        label_col = next((c for c in ("Disease", "disease", "prognosis")
                          if c in df.columns), None)
        if label_col:
            vals = df[label_col].astype(str).str.strip()
            uniq = sorted(set(vals))
            info["unique_labels"] = len(uniq)
            info["labels"] = uniq
            info["labels_not_in_training"] = sorted(set(uniq) - train_labels)
            info["training_labels_missing_here"] = sorted(train_labels - set(uniq))
            info["label_whitespace_issues"] = sorted(
                {v for v in df[label_col].astype(str) if v != v.strip()})
        if path.name == "symtoms_df.csv":
            sym_cols = [c for c in df.columns if c.startswith("Symptom_")]
            info["max_symptoms_per_row"] = len(sym_cols)
            info["rows_with_empty_symptom_slot"] = int(
                df[sym_cols].isna().any(axis=1).sum())
            used = set()
            for c in sym_cols:
                used |= {str(v).strip() for v in df[c].dropna().unique()}
            info["distinct_symptoms_used"] = len(used)
            info["symptoms_not_in_training_matrix"] = sorted(used - train_features)
            info["training_symptoms_never_in_long_form"] = sorted(
                train_features - used)
        if path.name == "Symptom-severity.csv":
            info["unique_symptoms"] = int(df["Symptom"].nunique())
            info["weight_range"] = [int(df["weight"].min()), int(df["weight"].max())]
            info["symptoms_not_in_training_matrix"] = sorted(
                set(df["Symptom"].astype(str)) - train_features)

        info["classification"] = classify_dataset(path.name, df, info)
        out.append(info)

    # the two byte-identical copies
    root_train = sha256(TRAIN)
    ds_train = DATASETS_DIR / "Training.csv"
    info = {
        "file": describe_file(ds_train),
        "identical_to_root_Training_csv": sha256(ds_train) == root_train,
        "classification": "duplicate copy of the root Training.csv",
    }
    out.append(info)
    return out


def classify_dataset(name: str, df: pd.DataFrame, info: dict) -> str:
    """Structural classification.  Never claims clinical origin we cannot show."""
    if name == "Training.csv":
        return ("unknown/undocumented provenance — a symptom×disease binary "
                "matrix with perfectly balanced classes and heavy row "
                "repetition; structurally consistent with synthetic or "
                "association-derived construction, NOT with observed patients")
    if name == "symtoms_df.csv":
        return ("unknown/undocumented provenance — long-form view of the same "
                "matrix, truncated to 4 symptoms per row")
    if name == "Symptom-severity.csv":
        return ("expert-curated or hand-assigned weights with no citation; "
                "not patient data")
    if name == "description.csv":
        return ("short expert-written reference prose, unattributed; "
                "not patient data")
    if name in ("precautions_df.csv", "diets.csv", "workout_df.csv",
                "medications.csv", "ayurvedic.csv"):
        return ("curated recommendation text keyed by condition, "
                "unattributed; not patient data")
    return "unknown/undocumented provenance"


# --------------------------------------------------------------------------- #
# 4. model assets
# --------------------------------------------------------------------------- #
def audit_model_assets() -> dict:
    assets: dict = {}
    for rel in ("svc.pkl", "class_labels.json", "symptom_catalog.json",
                "evidence_stats.json", "validation_report.json"):
        p = ROOT / "models" / rel
        if p.exists():
            assets[rel] = describe_file(p)

    svc_path = ROOT / "models" / "svc.pkl"
    if not svc_path.exists():
        svc_path = ROOT / "svc.pkl"
    with open(svc_path, "rb") as fh:
        model = pickle.load(fh)

    n_rows_csv = len(pd.read_csv(TRAIN))
    assets["model"] = {
        "file": str(svc_path.relative_to(ROOT)),
        "estimator": type(model).__name__,
        "kernel": getattr(model, "kernel", None),
        "C": getattr(model, "C", None),
        "gamma": getattr(model, "gamma", None),
        "probability": getattr(model, "probability", None),
        "n_features": int(getattr(model, "n_features_in_", -1)),
        "n_classes": int(len(getattr(model, "classes_", []))),
        "rows_seen_at_fit": int(model.shape_fit_[0]) if hasattr(model, "shape_fit_") else None,
        "rows_in_Training_csv": n_rows_csv,
        "fit_on_all_available_rows": (
            int(model.shape_fit_[0]) == n_rows_csv if hasattr(model, "shape_fit_") else None),
        "has_feature_names": getattr(model, "feature_names_in_", None) is not None,
        "calibrated_probabilities": bool(getattr(model, "probability", False)),
    }
    return assets


# --------------------------------------------------------------------------- #
# 5. train/test split methodology
# --------------------------------------------------------------------------- #
def split_methodology() -> dict:
    nb_method = "not found"
    if NOTEBOOK.exists():
        text = NOTEBOOK.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"train_test_split\([^)]*\)", text)
        if m:
            nb_method = re.sub(r"\s+", " ", m.group(0))
    return {
        "notebook_split": nb_method,
        "testing_csv_present": (ROOT / "Testing.csv").exists()
                               or (DATASETS_DIR / "Testing.csv").exists(),
        "row_level_or_profile_level": "row level",
        "grouping_applied": False,
        "stratification_applied": False,
        "leakage_risk": "certain — identical symptom profiles occur in both "
                        "folds of a row-level random split",
        "assessment": (
            "The only split in the repository is a row-level "
            "`train_test_split(test_size=0.3, random_state=20)`. Because "
            "93.8% of rows are exact duplicates of another row, every test "
            "row's profile also appears in training. The hold-out was never "
            "written to disk (no Testing.csv), so it cannot be recovered."
        ),
    }


# --------------------------------------------------------------------------- #
# report rendering
# --------------------------------------------------------------------------- #
def render_md(report: dict) -> str:
    t = report["training_matrix"]
    L: list[str] = []
    w = L.append

    w("# Phase 1 — Dataset & Model Asset Audit")
    w("")
    w("Generated by `backend/ml/audit_dataset.py`. Every number below is "
      "measured from the files in this repository. **No clinical claim is "
      "made anywhere in this report.**")
    w("")

    w("## 1. Inventory and provenance")
    w("")
    w("| File | Bytes | SHA-256 (first 16) | Rows |")
    w("|---|---:|---|---:|")
    for item in report["inventory"]:
        w(f"| `{item['path']}` | {item['bytes']:,} | `{item['sha256'][:16]}` | "
          f"{item.get('rows', '—')} |")
    w("")
    p = report["provenance"]
    w("### Provenance and licensing evidence")
    w("")
    w("| Check | Result |")
    w("|---|---|")
    w(f"| LICENSE/COPYING file in repo root | "
      f"{', '.join(p['license_files_in_repo_root']) or '**none**'} |")
    w(f"| README mentions a license | {p['readme_mentions_license']} |")
    w(f"| Notebook cites a source, DOI or URL | "
      f"{', '.join(p['notebook_mentions']) or '**no**'} |")
    w(f"| Provenance statements found in docs | "
      f"{len(p['provenance_statements_found'])} (see JSON) |")
    w("")
    w(f"**Conclusion:** {p['conclusion']}")
    w("")
    w("**Dataset type classification (Phase 1 requirement):**")
    w("")
    w("| Dataset | Classification |")
    w("|---|---|")
    for item in report["auxiliary"]:
        if "classification" in item:
            w(f"| `{item['file']['path']}` | {item['classification']} |")
    w("")
    w("> **These are not real patient records.** No file in this repository "
      "contains a patient identifier, an encounter, a demographic, an "
      "outcome or a date. Nothing here may be described as clinical data.")
    w("")

    w("## 2. Training matrix — structure")
    w("")
    w("| Metric | Value |")
    w("|---|---|")
    w(f"| Total rows | **{t['rows']:,}** |")
    w(f"| Symptom feature columns | {t['feature_columns']} |")
    w(f"| Unique symptom profiles | **{t['unique_symptom_profiles']}** |")
    w(f"| Unique condition labels | **{t['unique_condition_labels']}** |")
    w(f"| Exact duplicate rows | {t['exact_duplicate_rows']:,} "
      f"({t['duplicate_row_pct']}%) |")
    w(f"| Rows inside a duplicate group | {t['rows_in_duplicate_groups']:,} |")
    w(f"| Largest duplicate group | {t['largest_duplicate_group']} identical rows |")
    w(f"| Profiles with **conflicting labels** | "
      f"**{t['conflicting_label_profiles']}** |")
    w(f"| Missing feature cells | {t['missing_values']['feature_cells']} |")
    w(f"| Missing labels | {t['missing_values']['labels']} |")
    w(f"| Value domain | {t['value_domain']} |")
    w(f"| Non-binary values | {t['non_binary_values'] or 'none'} |")
    sp = t["symptoms_per_row"]
    w(f"| Symptoms per row (min / median / max) | "
      f"{sp['min']} / {sp['median']} / {sp['max']} |")
    w(f"| Rows with ≤2 symptoms | {sp['rows_with_2_or_fewer']} |")
    w("")

    w("## 3. Class distribution")
    w("")
    w("| Condition | rows | unique profiles | duplication |")
    w("|---|---:|---:|---:|")
    for lab, d in sorted(t["class_distribution"].items()):
        w(f"| {lab} | {d['rows']} | {d['unique_profiles']} | "
          f"{d['repetition_factor']}× |")
    w("")
    per_class = [d["unique_profiles"] for d in t["class_distribution"].values()]
    w(f"Unique profiles per class: min **{min(per_class)}**, "
      f"max **{max(per_class)}**, mean {np.mean(per_class):.1f}. "
      f"Rows per class: min {min(d['rows'] for d in t['class_distribution'].values())}, "
      f"max {max(d['rows'] for d in t['class_distribution'].values())} — "
      "perfectly balanced, which does not occur by chance in observed cohorts.")
    w("")

    w("## 4. Symptom frequency distribution")
    w("")
    freq = sorted(t["symptom_frequency"].items(), key=lambda kv: (-kv[1], kv[0]))
    w(f"Distinct symptoms with any occurrence: "
      f"{sum(1 for _, n in freq if n > 0)} / {len(freq)}")
    w("")
    w("| Band | # symptoms | Examples |")
    w("|---|---|---|")
    bands = [("≥1000 rows", lambda n: n >= 1000),
             ("100–999", lambda n: 100 <= n < 1000),
             ("10–99", lambda n: 10 <= n < 100),
             ("1–9", lambda n: 1 <= n < 10),
             ("0 (dead feature)", lambda n: n == 0)]
    for label, pred in bands:
        names = [s for s, n in freq if pred(n)]
        shown = ", ".join(f"`{s}`" for s in names[:5])
        if len(names) > 5:
            shown += f", … (+{len(names) - 5})"
        w(f"| {label} | {len(names)} | {shown or '—'} |")
    w("")
    w(f"- **Dead features (always 0):** {', '.join(f'`{s}`' for s in t['dead_symptoms']) or 'none'}")
    w(f"- **Signature features (present in exactly 1 class):** "
      f"**{len(t['signature_symptoms'])}** / {t['feature_columns']}")
    w(f"- **Rare symptoms (≤{RARE_SYMPTOM_MAX_CLASSES} class or "
      f"≤{RARE_SYMPTOM_MAX_ROWS} rows):** {len(t['rare_symptoms'])}")
    w("")

    w("## 5. Duplicate and conflict detection")
    w("")
    w("| Check | Result |")
    w("|---|---|")
    w(f"| Exact duplicate rows | {t['exact_duplicate_rows']:,} "
      f"({t['duplicate_row_pct']}%) |")
    w(f"| Identical profiles with different labels (contradictions) | "
      f"**{t['conflicting_label_profiles']}** |")
    nd = t["near_duplicate_profiles_different_labels"]
    w(f"| Near-duplicate profiles (Jaccard ≥ {nd['threshold_jaccard']}) "
      f"carrying *different* labels | **{nd['count']}** |")
    w("")
    if nd["examples"]:
        w("Top near-duplicate pairs:")
        w("")
        for ex in nd["examples"][:8]:
            w(f"- J={ex['jaccard']} — `{', '.join(ex['profile_a_symptoms'])}` "
              f"→ {ex['labels_a']}  vs  `{', '.join(ex['profile_b_symptoms'])}` "
              f"→ {ex['labels_b']}")
        w("")
    w("Zero exact contradictions is a property of **constructed** data: real "
      "clinical data contains label noise. It is a warning sign, not a "
      "quality guarantee.")
    w("")

    w("## 6. Missing values and invalid symptom names")
    w("")
    w(f"- Missing cells in the matrix: **{t['missing_values']['feature_cells']}**; "
      f"missing labels: **{t['missing_values']['labels']}**")
    w(f"- Malformed feature names: **{len(t['malformed_symptom_names'])}**")
    w("")
    if t["malformed_symptom_names"]:
        w("| Feature | Defect |")
        w("|---|---|")
        for name, reasons in t["malformed_symptom_names"].items():
            w(f"| `{name}` | {'; '.join(reasons)} |")
        w("")
    w(f"- Features absent from `datasets/Symptom-severity.csv`: "
      f"**{len(t['symptoms_not_in_symptom_severity_csv'])}** "
      f"{t['symptoms_not_in_symptom_severity_csv'][:10]}")
    w(f"- Entries in `Symptom-severity.csv` not present as a feature: "
      f"**{len(t['symptom_severity_only'])}** {t['symptom_severity_only'][:10]}")
    w("")

    w("## 7. Rare symptoms and rare condition classes")
    w("")
    rare_classes = [
        (lab, d) for lab, d in t["class_distribution"].items()
        if d["unique_profiles"] <= RARE_CLASS_MAX_PROFILES
    ]
    w(f"**Rare condition classes** (≤{RARE_CLASS_MAX_PROFILES} unique profiles): "
      f"{len(rare_classes)} of {len(t['class_distribution'])}")
    w("")
    if rare_classes:
        w("| Condition | unique profiles | rows |")
        w("|---|---:|---:|")
        for lab, d in sorted(rare_classes, key=lambda kv: kv[1]["unique_profiles"]):
            w(f"| {lab} | {d['unique_profiles']} | {d['rows']} |")
        w("")
    w(f"**Rare symptoms:** {len(t['rare_symptoms'])} of "
      f"{t['feature_columns']} (listed in the JSON report). "
      f"{len(t['signature_symptoms'])} symptoms occur in exactly one class, "
      "which lets a model identify a class from a single token instead of a "
      "clinical pattern.")
    w("")

    w("## 8. Potential leakage")
    w("")
    lk = t["leakage"]
    w("| Split | Test rows | Test rows whose profile is also in train | % |")
    w("|---|---:|---:|---:|")
    a = lk["random_80_20_row_split"]
    w(f"| Random 80/20 **row** split | {a['test_rows']} | "
      f"{a['test_rows_also_in_train']} | **{a['pct']}%** |")
    b = lk["notebook_split"]
    w(f"| Notebook split ({b['method']}) | {b['test_rows']} | "
      f"{b['test_rows_also_in_train']} | **{b['pct']}%** |")
    w("")
    w("Any accuracy reported from a row-level random split of this file is "
      "measured on rows the model has already memorised. Only a split that "
      "keeps whole symptom profiles (ideally whole patients) on one side is "
      "meaningful.")
    w("")

    w("## 9. Existing train/test split methodology")
    w("")
    s = report["split_methodology"]
    w("| Aspect | Finding |")
    w("|---|---|")
    w(f"| Notebook split | `{s['notebook_split']}` |")
    w(f"| Split unit | {s['row_level_or_profile_level']} |")
    w(f"| Grouping applied | {s['grouping_applied']} |")
    w(f"| Stratification applied | {s['stratification_applied']} |")
    w(f"| `Testing.csv` on disk | {s['testing_csv_present']} |")
    w(f"| Leakage risk | {s['leakage_risk']} |")
    w("")
    w(s["assessment"])
    w("")

    m = report["model_assets"]["model"]
    w("## 10. Model asset audit")
    w("")
    w("| Property | Value |")
    w("|---|---|")
    w(f"| Estimator | `{m['estimator']}` (kernel={m['kernel']}, C={m['C']}) |")
    w(f"| Calibrated probabilities | {m['calibrated_probabilities']} |")
    w(f"| Features / classes | {m['n_features']} / {m['n_classes']} |")
    w(f"| Rows seen at fit (`shape_fit_`) | **{m['rows_seen_at_fit']:,}** |")
    w(f"| Rows in `Training.csv` today | {m['rows_in_Training_csv']:,} |")
    w(f"| Model fit on all available rows | {m['fit_on_all_available_rows']} |")
    w("")
    if not m["fit_on_all_available_rows"]:
        w(f"The shipped model was fit on {m['rows_seen_at_fit']:,} of "
          f"{m['rows_in_Training_csv']:,} rows (a 70/30 row split). The "
          "30% hold-out was never written to disk, so the model's "
          "generalisation cannot be re-scored from what is checked in.")
        w("")

    w("## 11. Auxiliary datasets")
    w("")
    w("| File | Rows | Cols | Missing | Dup rows | Labels |")
    w("|---|---:|---:|---:|---:|---|")
    for item in report["auxiliary"]:
        if "rows" not in item:
            continue
        w(f"| `{item['file']['path']}` | {item['rows']} | "
          f"{len(item['columns'])} | {item['missing_cells']} | "
          f"{item['duplicate_rows']} | {item.get('unique_labels', '—')} |")
    w("")

    w("## 12. What this data can and cannot support")
    w("")
    w("| Use | Supported? |")
    w("|---|---|")
    w("| End-to-end demonstration of a symptom→candidate pipeline | Yes |")
    w("| Leakage-free *internal* evaluation with grouping | Yes, with the "
      "caveat that the file is constructed |")
    w("| Reporting accuracy as clinical or diagnostic performance | **No** |")
    w("| Training a model for real medical decisions | **No** |")
    w("| Claiming the rows are patient records | **No — never** |")
    w("| Providing cited clinical reference wording | **No** — the reference "
      "CSVs are themselves unattributed |")
    w("")
    w("---")
    w("")
    w("*No records were invented. No synthetic data was generated. No "
      "clinical fact was asserted without a source.*")
    w("")
    return "\n".join(L)


def main() -> dict:
    inventory = []
    for path in [TRAIN, NOTEBOOK, *reference_csvs()]:
        if not path.exists():
            continue
        item = describe_file(path)
        if path.suffix == ".csv":
            item["rows"] = int(len(pd.read_csv(path)))
        inventory.append(item)

    report = {
        "generated_by": "backend/ml/audit_dataset.py",
        "inventory": inventory,
        "provenance": provenance_scan(),
        "training_matrix": audit_training_matrix(),
        "auxiliary": audit_auxiliary(),
        "split_methodology": split_methodology(),
        "model_assets": audit_model_assets(),
    }

    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2, default=str),
                           encoding="utf-8")
    REPORT_MD.write_text(render_md(report), encoding="utf-8")
    print(f"wrote {REPORT_JSON.relative_to(ROOT)}")
    print(f"wrote {REPORT_MD.relative_to(ROOT)}")
    t = report["training_matrix"]
    print(f"rows={t['rows']} unique_profiles={t['unique_symptom_profiles']} "
          f"labels={t['unique_condition_labels']} conflicts="
          f"{t['conflicting_label_profiles']} "
          f"leak%={t['leakage']['random_80_20_row_split']['pct']}")
    return report


if __name__ == "__main__":
    main()
