# AyuCare AI 🌿
### AI-Powered Symptom Assessment & Personalized Health Guidance

AyuCare AI is a full-stack healthcare assistance platform that helps users explore possible health conditions based on their reported symptoms, understand assessment results, and access personalized general health guidance.

The project combines Machine Learning, AI-powered explanations, symptom assessment, and safety-focused health information in a single web application.

> **Medical Disclaimer:** AyuCare AI is an experimental health assistance platform, not a medical diagnostic tool. Its ML model has not been clinically validated. It cannot replace professional medical advice, diagnosis, or treatment.

---

## 🚀 Key Features

### 🩺 Symptom Assessment
- Searchable symptom catalog containing 132 symptom features.
- Guided symptom selection and assessment workflow.
- Symptom-specific questions about duration, severity, and progression.
- Structured symptom review before assessment submission.

### 🧠 Machine Learning Prediction
- ML-based exploration of possible conditions.
- Evidence-gated candidate ranking.
- Symptom relevance analysis.
- Identification of matching and missing information.
- Abstention when evidence is insufficient.
- Avoids forcing a condition prediction for every assessment.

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
- Diet, sleep, activity, and symptom monitoring guidance.
- Guidance on when to seek professional medical evaluation.
- Optional Ayurveda-inspired wellness information.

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

