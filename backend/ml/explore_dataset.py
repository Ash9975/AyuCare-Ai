"""Exploratory analysis to design the evidence-based ranking layer.

Answers, from Training.csv only:
  1. Is the data constructed (fixed symptom signatures) rather than observed?
  2. For the reported bug case (cough + throat_irritation) what does a
     transparent symptom-association ranking produce?
  3. How discriminative is each symptom (so generic symptoms cannot drive rank)?
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
df = pd.read_csv(ROOT / "Training.csv")
feats = [c for c in df.columns if c != "prognosis"]
X = df[feats]
y = df["prognosis"]
classes = sorted(y.unique())

print("=" * 70)
print("1. CONSTRUCTED vs OBSERVED DATA")
print("=" * 70)

# Does each class have a fixed "core" symptom set that all its rows share?
rows = []
for c in classes:
    sub = X[y == c]
    always = [f for f in feats if (sub[f] == 1).all()]
    ever = [f for f in feats if (sub[f] == 1).any()]
    rows.append((c, len(sub), len(sub.drop_duplicates()), len(always), len(ever)))

core = pd.DataFrame(rows, columns=["class", "rows", "uniq", "always_on", "ever_on"])
print(core.to_string(index=False))
print()
print("classes where EVERY row shares >=8 'always on' symptoms:",
      int((core["always_on"] >= 8).sum()), "/", len(core))
print("median always-on symptoms per class:", float(core["always_on"].median()))

# Are rows of a class nested subsets of one prototype?
print()
print("--- are class rows random subsets of a prototype? ---")
for c in ["Common Cold", "AIDS", "Migraine"]:
    sub = X[y == c]
    proto = [f for f in feats if (sub[f] == 1).mean() >= 0.99]
    # every row should be a subset of (frequent symptoms union)
    freq = [f for f in feats if (sub[f] == 1).mean() >= 0.5]
    covered = sub[freq].sum(axis=1)
    print(f"  {c:16s} rows={len(sub):4d} proto(>=99%)={len(proto):3d} "
          f"freq(>=50%)={len(freq):3d} min freq-symptoms/row={int(covered.min())}")

print()
print("=" * 70)
print("2. COUGH + THROAT_IRRITATION — what the data actually supports")
print("=" * 70)

reported = ["cough", "throat_irritation"]
# P(s|c) and support counts
tab = []
for c in classes:
    sub = X[y == c]
    n = len(sub)
    pc = sum(1 for _, r in sub.iterrows() if all(r[s] == 1 for s in reported)) / n
    marg = {s: float(sub[s].mean()) for s in reported}
    tab.append((c, n, pc, marg["cough"], marg["throat_irritation"]))

t = pd.DataFrame(tab, columns=["class", "rows", "P(both|c)",
                               "P(cough|c)", "P(throat|c)"])
t = t.sort_values("P(both|c)", ascending=False)
print(t.head(12).to_string(index=False))
print()
print("conditions with ZERO cough rows:",
      int((t["P(cough|c)"] == 0).sum()))
print("conditions with ZERO throat_irritation rows:",
      int((t["P(throat|c)"] == 0).sum()))
print("conditions supporting BOTH:",
      int((t["P(both|c)"] > 0).sum()))

print()
print("=" * 70)
print("3. SYMPTOM DISCRIMINATIVENESS (how much a symptom narrows things down)")
print("=" * 70)
prev = X.mean(axis=0)
info = []
for f in feats:
    n_c = int((X[y == classes[0]][f] == 1).sum())  # placeholder
    # how many classes contain this symptom at all?
    k = sum(1 for c in classes if X[y == c][f].any())
    info.append((f, float(prev[f]), k))

info_df = pd.DataFrame(info, columns=["symptom", "prevalence", "n_classes"])
info_df = info_df.sort_values("n_classes")
print("MOST discriminative (appear in fewest classes):")
print(info_df.head(15).to_string(index=False))
print()
print("LEAST discriminative (appear in most classes):")
print(info_df.tail(15).to_string(index=False))
print()
print("symptoms appearing in >=30 of 41 classes (near-useless alone):",
      int((info_df["n_classes"] >= 30).sum()))
print("symptoms appearing in exactly 1 class:",
      int((info_df["n_classes"] == 1).sum()))

print()
print("=" * 70)
print("4. PAIRWISE CLASS SYMPTOM OVERLAP (confusability)")
print("=" * 70)
# Jaccard of each class's 'ever_on' symptom sets
ever = {c: set(f for f in feats if X[y == c][f].any()) for c in classes}
pairs = []
for i, a in enumerate(classes):
    for b in classes[i + 1:]:
        j = len(ever[a] & ever[b]) / len(ever[a] | ever[b])
        pairs.append((a, b, j))
pairs.sort(key=lambda t: -t[2])
print("most overlapping condition pairs (symptom-set Jaccard):")
for a, b, j in pairs[:12]:
    print(f"  {j:.3f}  {a}  <->  {b}")
print()
print("median pairwise Jaccard: %.3f" % np.median([p[2] for p in pairs]))
