# `datasets/` — what is here, and what each file is allowed to claim

Nothing in this directory is patient data. There are no records, no
outcomes, no demographics and no clinician anywhere in this repository's
training path. Every file below is one of three things: a **curated
association** (symptom ↔ condition), a **quoted reference text**, or a
**frozen original** kept only so a claim can be checked later.

```
datasets/
├── symtoms_df.csv          legacy long-form view of the training matrix (live)
├── Training.csv            legacy binary matrix, byte-identical to the root copy (live, provenance only)
│
├── reference/              ← the only source of text shown on a result card
│   ├── conditions.csv        24 of 25 conditions, verbatim NHS wording + per-row URL/licence
│   ├── guidance.json         the five condition-specific sections (precautions, diet,
│   │                         ayurvedic, medications, lifestyle) + per-section provenance
│   ├── source_extracts.json      raw NHS harvest for conditions.csv (fetched 2026-12-11)
│   ├── source_extracts_diet.json     raw NHS diet harvest (fetched 2026-12-12)
│   ├── source_extracts_medicines.json raw NHS treatment-page harvest (fetched 2026-12-12)
│   ├── source_extracts_herbs.json     raw NCCIH fact-sheet harvest (fetched 2026-12-12)
│   └── SOURCES.md            licences, coverage gaps, and what the text is not
│
├── processed/              ← what the model is actually built from
│   ├── training.csv          195 unique profiles × 132 features × 25 classes
│   ├── profiles.csv          304 collapsed profiles from the legacy matrix
│   ├── class_provenance.json per-class tier (11 citable / 14 uncited) + label corrections
│   ├── dropped_classes.json  the 16 classes removed, with the rule that removed each
│   ├── symptom_mapping.json  synonym mapping with confidence grades (string-level only)
│   ├── condition_aliases.json condition-name reconciliation across sources
│   └── manifest.json         SHA-256 of every input read, so a run is reproducible
│
├── external/               ← downloaded sources, never edited
│   ├── ddxplus/               CC BY 4.0 figshare release + FETCH_MANIFEST.json
│   └── hpo/                   HPO (CC BY 4.0) + FETCH_MANIFEST.json
│
│   Only the FETCH_MANIFEST.json files are committed: the dumps themselves
│   (hp.obo 11 MB, phenotype.hpoa 36 MB, release_*.json) are 47 MB of raw
│   third-party data that no runtime code and no test reads -- only the
│   offline build scripts do. A clone restores them with
│   `python -m backend.ml.fetch_hpo` / `python -m backend.ml.fetch_ddxplus`.
│
└── archive/
    └── v1_unattributed_originals/
        ├── MANIFEST.json      SHA-256 of every original
        ├── Training.csv, svc.pkl
        └── datasets/          all 9 originals, byte-identical (the 7 retired
                               CSVs plus copies of Training.csv and
                               symtoms_df.csv)
```

## The rule

| Directory | May be shown to a user? | Why |
|---|---|---|
| `reference/` | **Yes** — quoted, with URL and licence on every row or section | Open Government Licence v3.0, Crown copyright NHS (NHS text); public domain, NCCIH website policy (herb fact sheets) |
| `processed/` | As *counts* and *associations* only, never as clinical fact | No author, no citation, no patient provenance |
| `external/` | As corroboration, never as display text | Openly licensed, but fetched for mapping, not transcribed |
| `archive/` | **No** — read only by `backend/ml/ingest.py` for name reconciliation | Unattributed and unlicensed; preserved so claims stay checkable |

## Retired files

`description.csv`, `precautions_df.csv`, `diets.csv`, `workout_df.csv`,
`ayurvedic.csv`, `medications.csv`, `Symptom-severity.csv` were removed from
`datasets/` because none carried a licence, an author, a citation or a
version — no sentence in them could be checked by a reader. They survive,
unaltered and checksummed, in `archive/v1_unattributed_originals/datasets/`.

Two of them had known defects, recorded in
`backend/ml/ingest.py::SOURCE_NOTES`: `Symptom-severity.csv` row 13 is
literally `prognosis`, and `fluid_overload` appears twice with conflicting
weights (6 and 4).

## Reproducing the pipeline

```powershell
python -m backend.ml.backup_originals     # one-shot; refuses to overwrite the archive
python -m backend.ml.ingest               # -> processed/profiles.csv + mappings + manifest
python -m backend.ml.build_dataset        # -> processed/training.csv + class_provenance.json
python -m backend.ml.build_reference      # -> reference/conditions.csv (from source_extracts.json)
python -m backend.ml.build_guidance       # -> reference/guidance.json (from the four extracts)
python -m backend.ml.validate_guidance    # structure + verbatim + no-dose check on guidance.json
python -m backend.ml.map_symptoms         # -> reports/unmapped_symptoms.{json,md}
python -m backend.ml.train                # -> models/svc.pkl + reports/model_evaluation.{json,md}
python -m backend.ml.build_assets         # -> models/{class_labels,symptom_catalog,condition_provenance}.json
python -m backend.ml.evidence --build     # -> models/evidence_stats.json
python -m backend.ml.validate_model       # -> models/validation_report.json
```

What the resulting model does and does not establish is recorded in
[`models/validation_report.json`](../models/validation_report.json): the
near-perfect score it reports is a consequence of how separable the data is,
not evidence of skill. It has not been clinically validated, and this
repository does not claim otherwise.

`reports/` is regenerated locally by the two commands above and is kept out
of version control, so the model artefacts that survive in the repository are
the ones under `models/`.
