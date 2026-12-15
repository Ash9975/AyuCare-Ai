# AyuCare AI 🌿
### AI-Powered Symptom Assessment & Personalized Health Guidance

AyuCare AI is a full-stack healthcare assistance platform that helps users explore possible health conditions based on their reported symptoms, understand assessment results, and access personalized general health guidance.

The project combines Machine Learning, AI-powered explanations, symptom assessment, and safety-focused health information in a single web application.

> **Medical Disclaimer:** AyuCare AI is an experimental health assistance platform, not a medical diagnostic tool. Its ML model has not been clinically validated. It cannot replace professional medical advice, diagnosis, or treatment.

---

## 🌐 Live Deployment

| Service | URL |
|---|---|
| Frontend (Vercel) | https://ayu-care-ai-navy.vercel.app |
| Backend API (Render) | https://ayucare-ai.onrender.com |
| Health check | https://ayucare-ai.onrender.com/api/health |

The frontend is a static build served by Vercel, and it proxies `/api/*`
requests to the Render service through `frontend/vercel.json`. The browser
therefore talks to a single origin and needs no CORS configuration.

> Render's free tier puts the service to sleep after a period of inactivity.
> The first request after that takes roughly **30–50 seconds** while it wakes
> up; requests after that are answered normally.

---

## 🚀 Key Features

### 🩺 Symptom Assessment
- Searchable symptom catalog containing 132 symptom features.
- Guided symptom selection and assessment workflow.
- Symptom-specific questions about duration, severity, and progression.
- Structured symptom review before assessment submission.

### 🧠 Machine Learning Prediction
- ML-based exploration of possible conditions (25 conditions, 132 symptom features).
- Evidence-gated candidate ranking.
- Symptom relevance analysis.
- Identification of matching and missing information.
- Abstention when evidence is insufficient.
- Avoids forcing a condition prediction for every assessment.
- Per-condition provenance tiers on `/api/symptoms`: 11 conditions rest on a citable association, 14 are uncited legacy and are labelled as such (`models/condition_provenance.json`).

### 🛡️ Safety Screening
- Early screening for emergency symptoms and red flags.
- Urgent-care escalation when concerning symptoms are reported.
- Separation of safety screening from ordinary ML predictions.
- Restrictions against presenting predictions as confirmed diagnoses.

### 🤖 AI Health Assistant
- AI-generated explanations using OpenRouter.
- Simplified explanations of assessment results.
- Context-aware follow-up conversations.
- Medical safety restrictions to reduce unsupported claims.

### 🌱 Personalized Health Guidance
- General lifestyle and wellness suggestions.
- Sleep, activity, and symptom monitoring guidance.
- Guidance on when to seek professional medical evaluation.
- Plain-English condition descriptions and next steps quoted verbatim from NHS pages, each row carrying its own source URL and licence (`datasets/reference/SOURCES.md`).
- Five condition-specific sections — **precautions, diet, ayurvedic herbs, medicines and lifestyle** — served from `datasets/reference/guidance.json` (built by `backend/ml/build_guidance.py` from verbatim NHS.uk extracts under the Open Government Licence v3.0 and NCCIH herb fact sheets in the public domain). Every section names its source; a condition no open-licensed source covers gets an explicit "unavailable" state instead of borrowed text. The medicine section quotes what a source page says (names, purposes, warnings) and carries no dose and no instruction to start, stop or change anything.

### 📊 Assessment History
- User assessment records.
- Previous assessment results.
- Symptom outcome follow-ups.
- Assessment tracking and progress information.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[Flask REST API]
    B --> C[Symptom Assessment Service]
    C --> D[Safety Screening]
    D --> E[Symptom Feature Mapping]
    E --> F[Machine Learning Predictor]
    F --> G[Evidence-Gated Ranking]
    G --> H{Sufficient evidence?}
    H -->|Yes| I[Ranked Possible Conditions]
    H -->|No| J[Abstain and Request More Symptoms]
```

