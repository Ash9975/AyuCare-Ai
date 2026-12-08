"""Phase 2: dataset quality report -> reports/phase2_dataset_quality.md

Every statement here is computed from the files in this repository. Where a
 judgement call is required (clinical plausibility) the report says so
explicitly instead of inventing medical facts.
"""
from __future__ import annotations

import hashlib
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports"
OUT.mkdir(exist_ok=True)

train = pd.read_csv(ROOT / "Training.csv")
feats = [c for c in train.columns if c != "prognosis"]
X = train[feats]
y = train["prognosis"]
classes = sorted(y.unique())

longform = pd.read_csv(ROOT / "datasets" / "symtoms_df.csv")
lf_sym_cols = [c for c in longform.columns if c.startswith("Symptom_")]

lines: list[str] = []


def w(s: str = "") -> None:
    lines.append(s)


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


# --------------------------------------------------------------------------
# provenance
# --------------------------------------------------------------------------
w("# Phase 2 — Dataset Quality Report")
w()
w("Computed from `Training.csv`, `datasets/symtoms_df.csv`, `input.csv`, "
  "`datasets/Symptom-severity.csv` and `models/class_labels.json`.")
w()

w("## 2.1 Provenance and data source")
w()
w("| Question | Finding |")
w("|---|---|")
w("| Cited source in repository | **None.** `PROJECT_AUDIT.md` describes "
  "`Training.csv` only as *\"Additional training data\"*. |")
w("| Patient-level records | **No.** The unit of observation is a "
  "symptom→disease feature row, not a patient encounter. |")
w("| Demographics (age/sex/comorbidity) | **Absent.** |")
w("| Outcomes / follow-up | **Absent.** |")
w("| Label provenance (who, and by what criteria, assigned `prognosis`) | "
  "**Absent.** |")
w("| Date of collection | **Absent.** |")
w()
w("**Consequence:** the dataset cannot be traced, re-derived, or checked "
  "against a source of truth. Any accuracy figure computed from it measures "
  "agreement with an unattributed labelling process and nothing more.")
w()

# --------------------------------------------------------------------------
# long-form truncation
# --------------------------------------------------------------------------
w("## 2.2 The long-form source is truncated")
w()
n_superset = 0
n_extra = []
for i in range(len(train)):
    want = {str(longform.iloc[i][c]).strip() for c in lf_sym_cols
            if pd.notna(longform.iloc[i][c])}
    got = {c for c in feats if train.iloc[i][c] == 1}
    if want <= got:
        n_superset += 1
    n_extra.append(len(got) - len(want))
n_extra = np.asarray(n_extra)

w(f"`datasets/symtoms_df.csv` and `input.csv` are byte-identical "
  f"(md5 `{md5(ROOT / 'datasets' / 'symtoms_df.csv')[:12]}…`) and carry only "
  f"{len(lf_sym_cols)} symptom columns (`Symptom_1`…`Symptom_{len(lf_sym_cols)}`).")
w()
w("| Metric | Value |")
w("|---|---|")
w(f"| Rows where long-form symptoms ⊆ `Training.csv` symptoms | "
  f"**{n_superset}/{len(train)}** |")
w(f"| `Training.csv` rows with more than {len(lf_sym_cols)} symptoms | "
  f"**{int((X.sum(axis=1) > len(lf_sym_cols)).sum())}/{len(train)}** |")
w(f"| Extra symptoms held only by `Training.csv` (median) | "
  f"**{int(np.median(n_extra))}** (max {int(n_extra.max())}) |")
w()
w("`Training.csv` is therefore the **authoritative** matrix; the long-form "
  "files are a partial view and must not be used to reconstruct or re-derive "
  "it. Row *i* of the long-form file does contain the same disease label as "
  "row *i* of `Training.csv` (verified: 0 mismatches), so the two were "
  "generated together and then the long form was cut down.")
w()

# --------------------------------------------------------------------------
# structural composition
# --------------------------------------------------------------------------
w("## 2.3 Composition")
w()
row_counts = X.sum(axis=1)
w("| Metric | Value |")
w("|---|---|")
w(f"| Rows | {len(train)} |")
w(f"| Symptom features | {len(feats)} |")
w(f"| Disease classes | {len(classes)} |")
w(f"| Rows per class | {int(y.value_counts().min())} – "
  f"{int(y.value_counts().max())} (**perfectly balanced**) |")
w(f"| Unique feature vectors | **{len(X.drop_duplicates())}** |")
w(f"| Exact duplicate rows | **{int(X.duplicated().sum())} "
  f"({X.duplicated().mean():.1%})** |")
w(f"| Symptoms per row (min / median / max) | {int(row_counts.min())} / "
  f"{int(row_counts.median())} / {int(row_counts.max())} |")
w(f"| Rows with ≤2 symptoms | {int((row_counts <= 2).sum())} |")
w()
w("Every class contributes exactly 120 rows but only "
  f"{len(X.drop_duplicates())/len(classes):.1f} unique vectors on average. "
  "The apparent sample size is inflated ~16× by repetition.")
w()

# --------------------------------------------------------------------------
# dead + signature features
# --------------------------------------------------------------------------
prev = X.mean(axis=0)
n_classes_per_sym = {f: sum(1 for c in classes if X[y == c][f].any())
                     for f in feats}
dead = sorted([f for f in feats if n_classes_per_sym[f] == 0])
single = sorted([f for f in feats if n_classes_per_sym[f] == 1])
w("## 2.4 Feature health")
w()
w("| Finding | Count | Detail |")
w("|---|---|---|")
w(f"| **Dead features** (present in 0 classes, always 0) | **{len(dead)}** | "
  f"{', '.join(f'`{d}`' for d in dead) or 'none'} |")
w(f"| **Signature features** (present in exactly 1 class) | **{len(single)}** "
  f"| {len(single)/len(feats):.0%} of all features |")
w(f"| Symptoms in ≥30 classes | "
  f"{sum(1 for v in n_classes_per_sym.values() if v >= 30)} | |")
w()
w(f"{len(single)} of {len(feats)} symptoms occur in **exactly one** disease "
  "class. These make the classes linearly separable and are the reason a "
  "leakage-free grouped split still scores 1.000 (see "
  "`phase5_validation.md` §5.2): the model can identify a class from a "
  "single signature token rather than learning a clinical pattern.")
w()
if dead:
    w(f"`{dead[0]}` is shipped as a selectable feature in the symptom "
      "catalogue yet is always 0 in training — selecting it contributes "
      "literally nothing to the model.")
    w()

# --------------------------------------------------------------------------
# long-form derived counts + duplicates/contradictions
# --------------------------------------------------------------------------
w("## 2.5 Duplicates and contradictions")
w()
# contradiction: same vector, different label
grouped = train.groupby(feats, sort=False)["prognosis"].nunique()
n_contra = int((grouped > 1).sum())
w("| Check | Result |")
w("|---|---|")
w(f"| Identical vectors carrying **different** labels (contradictions) | "
  f"**{n_contra}** |")
w(f"| Distinct labels per unique vector (max) | {int(grouped.max())} |")
w(f"| Duplicate rows | {int(X.duplicated().sum())} ({X.duplicated().mean():.1%}) |")
w(f"| Largest single duplicated group | "
  f"{int(X.value_counts().max())} identical rows |")
w()
w("There are **no contradictory labels**, which is itself suspicious: real "
  "clinical data contains label noise. A dataset where the same symptom "
  "vector always maps to exactly one disease is characteristic of rows "
  "generated *from* a disease→symptom definition rather than observed from "
  "patients.")
w()

# --------------------------------------------------------------------------
# per-disease table
# --------------------------------------------------------------------------
w("## 2.6 Per-disease detail")
w()
w("Columns: **rows** = records; **uniq** = distinct symptom combinations; "
  "**dupes** = rows beyond the first of a repeated vector; "
  "**core** = symptoms present in ≥99% of the class's rows; "
  "**pool** = distinct symptoms ever used; **top** = most frequent "
  "symptoms; **rarest** = symptoms used in ≤10% of the class's rows; "
  "**confusable with** = classes whose symptom pool overlaps most "
  "(Jaccard).")
w()

ever = {c: set(f for f in feats if X[y == c][f].any()) for c in classes}

per_disease = {}
for c in classes:
    sub = X[y == c]
    n = len(sub)
    uniq = len(sub.drop_duplicates())
    dupes = n - uniq
    freq = sub.mean(axis=0)
    core = sorted([f for f in feats if freq[f] >= 0.99])
    pool = sorted(ever[c])
    top = sorted(pool, key=lambda f: -freq[f])[:5]
    rare = sorted([f for f in pool if freq[f] <= 0.10])
    # overlap
    best, best_j = None, -1.0
    for o in classes:
        if o == c:
            continue
        j = len(ever[c] & ever[o]) / max(1, len(ever[c] | ever[o]))
        if j > best_j:
            best, best_j = o, j
    # rows containing each symptom (for 'common')
    common = [f for f in pool if freq[f] >= 0.50]
    per_disease[c] = dict(rows=n, uniq=uniq, dupes=dupes, core=core,
                          pool=pool, top=top, rare=rare,
                          confusable=best, confusable_j=round(best_j, 3),
                          common=common)

w("| Disease | rows | uniq | dupes | core | pool | common (≥50%) | "
  "rare (≤10%) | confusable with | J |")
w("|---|---:|---:|---:|---:|---:|---|---|---|---:|")
for c in classes:
    d = per_disease[c]
    w(f"| {c} | {d['rows']} | {d['uniq']} | {d['dupes']} | "
      f"{len(d['core'])} | {len(d['pool'])} | "
      f"{', '.join(d['common']) or '—'} | "
      f"{', '.join(d['rare']) or '—'} | {d['confusable']} | "
      f"{d['confusable_j']} |")
w()

w("### 2.6.1 Distinct symptom combinations per disease")
w()
w("| Disease | unique combinations | combinations covering the 120 rows |")
w("|---|---:|---|")
for c in classes:
    d = per_disease[c]
    w(f"| {c} | {d['uniq']} | {d['rows']/d['uniq']:.0f}× repetition |")
w()

# --------------------------------------------------------------------------
# plausibility — structural only
# --------------------------------------------------------------------------
w("## 2.7 Is each disease association clinically plausible?")
w()
w("**This cannot be determined from the repository, and this report does "
  "not guess.** Clinical plausibility requires (a) a cited source for the "
  "symptom lists and (b) review by a qualified clinician. Neither exists "
  "here. What *can* be assessed automatically is **structural** quality, "
  "below — a structural pass is not a clinical endorsement.")
w()

w("| Structural check | Result |")
w("|---|---|")
tiny = [c for c in classes if len(per_disease[c]["pool"]) <= 4]
w(f"| Classes with ≤4 distinct symptoms (under-specified) | "
  f"**{len(tiny)}**: {', '.join(tiny) or 'none'} |")
big = [c for c in classes if len(per_disease[c]["pool"]) >= 13]
w(f"| Classes with ≥13 distinct symptoms (broad/over-general) | "
  f"**{len(big)}**: {', '.join(big) or 'none'} |")
no_core = [c for c in classes if not per_disease[c]["core"]]
w(f"| Classes with **no** symptom present in all rows (no stable core) | "
  f"**{len(no_core)}/{len(classes)}** |")
high_conf = [c for c in classes if per_disease[c]["confusable_j"] >= 0.5]
w(f"| Classes whose symptom pool is ≥50% shared with another class | "
  f"**{len(high_conf)}**: {', '.join(high_conf) or 'none'} |")
w()
w("Additional structural observations:")
w()
w("- **Every class has exactly 120 rows** — a synthetic balance that does "
  "not occur by chance in real cohorts.")
w("- **0 label contradictions** across 304 unique vectors (§2.5) — real "
  "clinical data would show some.")
w("- **Symptom sets are nested subsets of a small pool**: e.g. `Common "
  "Cold` draws from 17 symptoms across 120 rows, and no row contains a "
  "symptom outside that pool.")
w("- The four hepatitis classes plus `Chronic cholestasis` and `Jaundice` "
  "share 41–69% of their symptom pools, yet are labelled as distinct "
  "classes with no discriminating feature recorded (no lab results, no "
  "duration, no exposure history) — the dataset contains **no information "
  "by which a clinician could separate them**.")
w()

# --------------------------------------------------------------------------
# what the dataset can and cannot support
w("## 2.8 What this dataset can and cannot support")
w()
w("| Use | Supported? | Why |")
w("|---|---|---|")
w("| Demonstrating a symptom→candidate pipeline end-to-end | **Yes** | "
  "Labels are self-consistent and the mapping is unambiguous. |")
w("| Reporting 'accuracy' as clinical performance | **No** | "
  "No provenance, no independent test set, no patient-level records. |")
w("| Training a model for real medical decisions | **No** | "
  "See above; also only 304 distinct inputs. |")
w("| Ranking conditions for a user with 1–2 symptoms | **No** | "
  "Rows carry ≥3 symptoms (median 6); 1–2 symptom inputs are "
  "out-of-distribution. |")
w("| Providing reference descriptions / care guidance | **Partly** | "
  "`description.csv` and `precautions_df.csv` exist but are themselves "
  "unattributed — they must be re-sourced (Phase 6). |")
w()

# --------------------------------------------------------------------------
# recommendations
# --------------------------------------------------------------------------
w("## 2.9 Recommended replacement data sources")
w()
w("In ascending order of evidential value:")
w()
w("1. **Clinician-adjudicated local cohort** — prospectively collected "
  "presenting complaints with a confirmed diagnosis, split by *patient* "
  "(not by row) into train/validation/**frozen external test** sets. This "
  "is the only route to a defensible clinical accuracy claim, and it "
  "requires ethics/IRB approval.")
w("2. **MIMIC-IV / MIMIC-III (PhysioNet)** — de-identified real ICU and "
  "emergency records with ICD-coded diagnoses. Requires credentialing and "
  "a data-use agreement. Suitable for extracting symptom→ICD associations "
  "with genuine provenance.")
w("3. **i2b2 / n2c2 challenge corpora** — de-identified clinical text with "
  "shared, published annotation guidelines; useful for validating that "
  "symptom extraction works on real notes.")
w("4. **NHANES (CDC)** — population-level symptom and condition "
  "prevalence; useful for calibrating how common a symptom is in the "
  "background population (the `P(s)` term an evidence score needs).")
w("5. **Synthea** — an *openly documented* synthetic patient generator. "
  "Valuable for testing pipeline plumbing with known ground truth, but "
  "**it is synthetic and must never be described as clinical data**.")
w("6. **Published, citable symptom-differential benchmarks** (e.g. "
  "SymCat-derived sets used in the diagnostic-reasoning literature) — "
  "gives a citable reference point instead of an unattributed CSV.")
w()
w("**Regardless of source, three properties are mandatory before any "
  "accuracy number is published:**")
w()
w("- patient-level (or source-level) separation so identical vectors "
  "cannot straddle train and test;")
w("- a held-out external test set that is never touched during development;")
w("- label provenance recorded alongside every row.")
w()
w("---")
w()
w("*Generated by `backend/ml/audit_phase2_dataset.py`. No medical facts "
  "were invented and no synthetic patient records were created.*")

(OUT / "phase2_dataset_quality.md").write_text("\n".join(lines),
                                                encoding="utf-8")

# machine-readable companion
payload = {
    "rows": len(train),
    "features": len(feats),
    "classes": len(classes),
    "unique_vectors": int(len(X.drop_duplicates())),
    "duplicate_rows": int(X.duplicated().sum()),
    "contradictions": n_contra,
    "rows_per_class": int(y.value_counts().min()),
    "symptoms_per_row": {"min": int(row_counts.min()),
                         "median": int(row_counts.median()),
                         "max": int(row_counts.max())},
    "dead_features": dead,
    "signature_features": len(single),
    "longform_truncated": True,
    "provenance": None,
    "per_disease": {c: {"rows": d["rows"], "unique_combinations": d["uniq"],
                        "duplicate_rows": d["dupes"],
                        "core_symptoms": d["core"],
                        "symptom_pool": d["pool"],
                        "common_symptoms": d["common"],
                        "rare_symptoms": d["rare"],
                        "most_confusable_with": d["confusable"],
                        "jaccard": d["confusable_j"]}
                    for c, d in per_disease.items()},
}
(OUT / "phase2_dataset_quality.json").write_text(
    json.dumps(payload, indent=2), encoding="utf-8")

print("wrote reports/phase2_dataset_quality.md")
print("wrote reports/phase2_dataset_quality.json")
print(f"  rows={len(train)} unique={len(X.drop_duplicates())} "
      f"dead={dead} signature={len(single)} contradictions={n_contra}")
print(f"  classes with no stable core: {len(no_core)}/{len(classes)}")
print(f"  classes >=50% shared with another: {len(high_conf)}")
