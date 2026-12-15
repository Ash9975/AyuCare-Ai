# Reference text: sources and licences

This directory is the **only** source of the plain-English text shown on a
condition card: the description, the "next steps" escalation wording, and the
self-care bullets. It is also the only source of the five condition-specific
guidance sections (precautions, diet, ayurvedic herbs, medicines, lifestyle).

```
source_extracts.json --(verbatim NHS.uk harvest)--> build_reference.py --> conditions.csv

source_extracts.json
source_extracts_diet.json        --(verbatim, per-section provenance)-->
source_extracts_medicines.json        build_guidance.py       --> guidance.json
source_extracts_herbs.json
```

Reproduce it with:

```powershell
python -m backend.ml.build_reference
python -m backend.ml.build_guidance
```

`build_reference.py` and `build_guidance.py` never paraphrase, never merge two
sources into one sentence and never invent a bullet. They copy quotations,
drop empties, de-duplicate, and truncate over-long lists to a stated length.
Anything they cannot source, they leave out — as an explicit "unavailable"
state rather than a placeholder.

---

## 1. `conditions.csv` — what the product serves

| | |
|---|---|
| Rows | 24 of the 25 conditions the model can emit |
| Built from | `source_extracts.json`, fetched **2026-12-11** |
| Licence | **Open Government Licence v3.0** — <https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/> |
| Attribution | © Crown copyright, NHS (recorded on every row) |
| Publisher review date | recorded per row in `source_reviewed` |

### Columns

| Column | Meaning |
|---|---|
| `condition` | Canonical model label. Must match `models/class_labels.json`. |
| `description` | Verbatim from the source page. |
| `precautions` | Verbatim "see a doctor if" / urgent / 999 wording. This is what becomes *Next steps* on a card. |
| `lifestyle` | Verbatim "Do / Don't" self-care wording. This is what becomes *Safe lifestyle steps*. |
| `source_name`, `source_url`, `source_section` | The exact page and section each row's text was taken from. |
| `source_license`, `source_attribution`, `source_reviewed` | Licence, copyright line, and the publisher's own last-reviewed date. |

Any sentence on a result card can be traced to a page a reader can open.

### Truncation

A result card is a scan, not a wall of text:

* `precautions` — first **6** escalation items, in the source's own order
  (routine "see a GP if" before urgent and 999 wording).
* `lifestyle` — first **5** self-care items.

**11 of 24** rows had their escalation list truncated. The untruncated
criteria remain on the row's `source_url`. This is a presentation limit, not
an editorial one: nothing is reordered, softened or rewritten to fit.

---

## 2. Coverage gap — `Drug Reaction`

`Drug Reaction` has **no row** and therefore no reference text. The product
shows its built-in fallback — *"No reference description is available for
this condition."* — and reports `reference_data_available: false`.

NHS.uk publishes no page describing an adverse drug reaction as such. The
nearest candidates were rejected rather than borrowed:

| Candidate | Why not used |
|---|---|
| `/conditions/allergies/` | Describes allergy generally; "certain medicines" is one allergen among many. |
| `/conditions/medicine-side-effects/` | Does not exist (404). |
| `/conditions/allergic-reactions/`, `/conditions/drug-allergy/`, `/conditions/drug-reaction/` | Do not exist (404). |
| MedlinePlus Medical Encyclopedia | Content is © A.D.A.M. with "any duplication or distribution … strictly prohibited" — **not** open-licensed. |
| MedlinePlus `drugreactions.html` | US NLM topic page, but no condition-level self-care or escalation wording to quote. |

Attaching an allergy page to this label would misattribute it. The gap is
recorded here and in `backend/ml/build_reference.py::UNSUPPLIED` so it stays
a decision rather than an accident.

---

## 3. `guidance.json` — the five condition-specific sections

`build_guidance.py` assembles the care-guidance sections the result page
shows. Every record has the same shape:

```json
"Arthritis": {
  "precautions": {"available": true,  "items": [...], "source": {...}, "note": null},
  "diet":        {"available": true,  "items": [...], "source": {...}, "note": null},
  "ayurvedic":   {"available": true,  "items": [...], "source": {...}, "note": null},
  "medications": {"available": true,  "items": [],    "source": {...}, "note": "…"},
  "lifestyle":   {"available": true,  "items": [...], "source": {...}, "note": null}
}
```

* `available: false` — **no open-licensed source covering that condition was
  found.** `items` is empty, `source` is empty, and `note` says why. This is
  the honest empty state; nothing is borrowed from a page about something
  else.
* `available: true` with empty `items` — the source **was** consulted and
  names nothing. A different claim, so it carries its own `note`.
* `source` — publisher, exact URL, section, licence, attribution and the
  page's own last-reviewed date (NHS) or the retrieval date (NCCIH).

### Inputs

| File | Publisher | Licence / reuse basis | Fetched | Used for |
|---|---|---|---|---|
| `source_extracts.json` | NHS.uk | Open Government Licence v3.0 (© Crown copyright, NHS) | 2026-12-11 | `precautions`, `lifestyle` |
| `source_extracts_diet.json` | NHS.uk | Open Government Licence v3.0 (© Crown copyright, NHS) | 2026-12-12 | `diet` |
| `source_extracts_medicines.json` | NHS.uk | Open Government Licence v3.0 (© Crown copyright, NHS) | 2026-12-12 | `medications` |
| `source_extracts_herbs.json` | NCCIH (NIH) | **Public domain** — "Text on the NCCIH website is not copyrighted and is in the public domain" ([NCCIH Website Information and Policies](https://nccih.nih.gov/tools/privacy), verified 2026-12-13); US Government work, 17 U.S.C. §105 | 2026-12-12 | `ayurvedic` |

Attribution lines: *"NHS website, quoted verbatim under the Open Government
Licence v3.0"* and *"NCCIH (National Institutes of Health), quoted verbatim"*.

### Coverage (25 conditions)

| Section | With items | Source names none | Unavailable | Items |
|---|---|---|---|---|
| `precautions` | 24 | 0 | 1 | 109 |
| `diet` | 16 | 0 | 9 | 105 |
| `ayurvedic` | 15 | 0 | 10 | 37 herb entries |
| `medications` | 20 | 4 | 1 | 52 medicine entries |
| `lifestyle` | 21 | 3 | 1 | 98 |

Unavailable, by section:

* `precautions`, `lifestyle`, `medications` — **Drug Reaction** (no NHS page
  describes an adverse drug reaction as such; see §2).
* `diet` — BPPV, Bronchial Asthma, Cervical spondylosis, Drug Reaction,
  Hyperthyroidism, Hypothyroidism, Malaria, Tuberculosis, Varicose veins.
* `ayurvedic` — Cervical spondylosis, Chicken pox, Dengue, Drug Reaction,
  Hemorrhoids, Hypoglycemia, Impetigo, Tuberculosis, Typhoid, Varicose
  veins.

Source names nothing (a consulted page with no entry, not a gap):

* `medications` — Arthritis, Hypertension, Hypoglycemia, Varicose veins.
* `lifestyle` — Hyperthyroidism, Hypothyroidism, Tuberculosis.

### Exclusion rules applied to quotes

Documented in each extract's `_meta.methodology` and re-applied by
`build_guidance.py`:

* **No dose, no frequency, no treatment duration** — no mg/ml/tablet counts,
  no "twice a day", no "for 7 days".
* **No positive direction to start, continue, finish or adjust a product.**
  Negative restrictions the source states ("Do not take anti-inflammatory
  painkillers…", "do not stop taking any prescribed medicine without speaking
  to a doctor first") are kept — they are warnings, not instructions.
* **Course statements are excluded** ("finish all the antibiotics", "start
  taking it a few days or weeks before you go"). The same rule is applied to
  precautions and lifestyle wording; 2 items were dropped this way
  (`_meta.course_rule_items_dropped`).
* **Herb↔condition linking rule:** a NCCIH fact sheet may be attached to a
  condition only if that page itself discusses it (keyword search, then hand
  review). Hypoglycemia stays unavailable even though garlic and ashwagandha
  affect blood sugar — linking them would be an inference, not a quotation.
* **Evidence classes** for herbs are a controlled vocabulary
  (`traditional_use_only`, `insufficient_evidence`, `promising_preliminary`,
  `mixed_or_inconclusive`, `no_benefit_found`,
  `not_studied_for_this_condition`). Observed: insufficient_evidence 13,
  promising_preliminary 10, not_studied 6, mixed 4, traditional 3,
  no_benefit 1. The label describes what the source says about the evidence —
  it is never a claim of effectiveness for the reader.

### Authored fields

The only strings in `guidance.json` that are not quotations are listed in
`_meta.authored_fields`: the `_meta` block itself, coverage `note` text (why
a section is unavailable, or that the source names nothing), and
`authored_note` carried over from the extracts' `not_found` records. Every
other string is a verbatim quotation checked mechanically against the fetched
page text before the file was built.

---

## 4. Known limitations of this text

* **It is quoted, not written.** The wording is the publisher's, in the
  publisher's voice, aimed at a UK reader using NHS services. It has not been
  reviewed by a clinician for this product.
* **It is not individualised.** It takes no account of the reader's history,
  medicines, allergies or pregnancy status.
* **It is not a diagnosis, and not a treatment plan.** Nothing in this file
  names a medicine to take.
* **`Benign paroxysmal positional vertigo (BPPV)` is a partial row.** NHS
  publishes no BPPV page; the row quotes the single BPPV bullet on
  `/conditions/vertigo/` (initial letter capitalised, wording unchanged) and
  deliberately attaches **no** self-care or escalation text, because the rest
  of that page is about vertigo generally.
* **`Common Cold` has no definitional sentence on its source page.** The row
  uses the page's opening line, which is a prognosis statement rather than a
  definition.
* **`Diabetes` and `Arthritis` are hub pages.** They link to type 1 / type 2,
  osteoarthritis / gout / rheumatoid arthritis pages rather than describing
  one condition in detail.
* **`diet`, `medications` and `ayurvedic` are quotes, not advice.** They are
  what an NHS treatment page or an NCCIH fact sheet says, with the page named
  on every section. No dose, frequency, duration or instruction to start,
  stop or change anything appears in them, and the medicine section carries
  its own "not a recommendation" statement. Coverage is partial — see the
  tables in §3 — and the gaps are shown as unavailable rather than filled.
* **Where a section is unavailable, nothing is shown but the reason.** The
  product does not substitute generic wording under a condition-specific
  heading.

---

## 5. What was retired, and where it is

The following files were removed from `datasets/` because **none of them
carried a licence, an author, a citation or a version**, so no sentence in
them could be checked by a reader:

`description.csv`, `precautions_df.csv`, `diets.csv`, `workout_df.csv`,
`ayurvedic.csv`, `medications.csv`, `Symptom-severity.csv`

They are preserved unaltered as versioned originals in
[`datasets/archive/v1_unattributed_originals/datasets/`](../archive/v1_unattributed_originals/datasets/)
with a SHA-256 manifest in `MANIFEST.json`. They are still read by
`backend/ml/ingest.py` — **from the archive** — so that condition-name
reconciliation stays reproducible on a re-run; nothing in the product serves
their content.

Two known defects in `Symptom-severity.csv` are recorded in
`backend/ml/ingest.py::SOURCE_NOTES`: row 13 is literally `prognosis` (the
label column leaked into the symptom list), and `fluid_overload` appears
twice with conflicting weights (6 and 4).

---

## 6. What this file is *not*

* Not a clinical dataset. No patient data, no clinical labels, no outcomes.
* Not clinically validated. No clinician has reviewed these rows for this
  product.
* Not evidence that the model is accurate. The model's own evidence is in
  [`models/validation_report.json`](../../models/validation_report.json),
  which states plainly that its headline accuracy is guaranteed by the shape
  of the training data rather than by any demonstrated skill.
