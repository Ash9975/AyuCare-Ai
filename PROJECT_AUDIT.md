# AyuCare AI - Project Audit & Upgrade Plan

## Executive Summary

This document provides a comprehensive audit of the existing "AyurSutra" Ayurvedic Herbs Recommendation System and outlines a detailed upgrade plan to transform it into **AyuCare AI** - a polished AI-powered personal wellness platform as specified in the requirements.

---

## 1. CURRENT PROJECT STATE ANALYSIS

### 1.1 Technology Stack

| Layer | Current Technology | Version |
|-------|-------------------|---------|
| **Backend** | Flask | Latest |
| **Frontend** | React + TypeScript + Vite | React 19.3.1, TypeScript 7.0.2 |
| **Styling** | Tailwind CSS | 3.4.19 |
| **Animation** | Framer Motion | 14.14.0 |
| **UI Components** | Custom (Button, Card, Input, Badge) | - |
| **Icons** | Lucide React | 1.84.0 |
| **State Management** | React Hooks (useState, useCallback) | - |
| **ML Model** | Scikit-learn SVC (pickle) | 1.2.2 → 1.9.1 version mismatch |
| **Data Processing** | Pandas, NumPy | Latest |

### 1.2 Existing Project Structure

> **Post-rebuild note (2026-12-11).** The tree below is the state this
> audit was written against and is kept as a record of it. Since then the
> seven unattributed reference CSVs (`description.csv`,
> `precautions_df.csv`, `workout_df.csv`, `medications.csv`, `diets.csv`,
> `ayurvedic.csv`, `Symptom-severity.csv`) have been **retired** out of
> `datasets/` — they carried no licence, author or citation — and preserved
> byte-identically under
> `datasets/archive/v1_unattributed_originals/datasets/`. They are read
> only from there, by `backend/ml/ingest.py`, so condition-name
> reconciliation stays reproducible. The model now emits **25** conditions
> rather than 41, and the plain-English card text comes from
> `datasets/reference/conditions.csv` (quoted NHS wording, Open Government
> Licence v3.0). See `datasets/reference/SOURCES.md`.

```
Ayurvedic Medicine/
├── main.py                    # Flask backend (455 lines)
├── main-original.py           # Original backup
├── svc.pkl                    # ML model (root)
├── models/svc.pkl             # ML model (models folder)
├── datasets/                  # 8 CSV datasets
│   ├── symtoms_df.csv         # Training data (4920 rows, 6 cols)
│   ├── description.csv        # Disease descriptions (42 diseases)
│   ├── precautions_df.csv     # Precautions per disease
│   ├── workout_df.csv         # Exercise recommendations
│   ├── medications.csv        # Medication recommendations
│   ├── diets.csv              # Diet recommendations
│   ├── ayurvedic.csv          # Ayurvedic medicine recommendations
│   ├── Symptom-severity.csv   # Symptom severity data
│   └── Training.csv           # Additional training data
├── frontend/
│   ├── src/
│   │   ├── App.tsx            # Main app (732 lines) - 4-step flow
│   │   ├── main.tsx           # Entry point
│   │   ├── index.css          # Global styles + Tailwind
│   │   ├── App.css            # Component styles
│   │   ├── types/ayurveda.ts  # TypeScript types (297 lines)
│   │   ├── lib/
│   │   │   ├── ayurveda-engine.ts      # Core engine (1417 lines)
│   │   │   └── symptom-recognition.ts  # Symptom recognition (1548 lines)
│   │   ├── components/
│   │   │   ├── ui/            # Button, Input, Card, Badge
│   │   │   ├── SymptomInput.tsx        # Symptom entry with voice
│   │   │   ├── DoshaAssessment.tsx     # Prakriti/Vikriti questionnaire
│   │   │   └── ResultsDisplay.tsx      # Treatment plan display
│   │   └── data/
│   │       ├── doshaQuestions.ts   # 10 Prakriti questions
│   │       └── vikritiQuestions.ts # 30 Vikriti questions
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── dist/                    # Built output (served by Flask)
└── PROJECT_AUDIT.md             # This document
```

### 1.3 Current Functionality

**✅ Working Features:**
1. **Symptom Recognition** - Natural language input with fuzzy matching, synonyms, semantic similarity
2. **ML Disease Prediction** - SVC model predicts from 132 symptoms → 41 diseases *(now 25 — see the post-rebuild note in §1.2)*
3. **Dosha Assessment** - Prakriti (10 Q) + Vikriti (30 Q) questionnaire
4. **Treatment Plans** - Herbal formulations, diet (pathya/apathya), lifestyle (dinacharya)
5. **Safety Checks** - Herb-drug interactions, contraindications, red flags
6. **Export/Print** - Prescription export as text file
7. **React Frontend** - Modern UI with animations, responsive design
8. **API Endpoints** - Health check, symptom recognition, prediction, dosha questions, formulations

**⚠️ Limitations / Gaps:**
1. **No Authentication** - No login, registration, user profiles
2. **No Database** - No persistence for users, history, preferences
3. **No Chat Interface** - Single-shot symptom entry, no conversational AI
4. **No Multi-language** - English only
5. **No Daily Tracking** - No sleep, hydration, exercise, symptom tracking
6. **No Progress Dashboard** - No analytics or history
7. **Limited ML Model** - SVC with `probability=False`, version mismatch warning
8. **No Real LLM Integration** - Rule-based only
9. **Missing Pages** - Landing, Login, Onboarding, Dashboard, Profile, Progress

---

## 2. REQUIREMENTS GAP ANALYSIS

### Phase 1: Foundation & UI/UX Transformation

| Requirement | Current Status | Gap |
|-------------|---------------|-----|
| Landing Page | ❌ Missing | Full page needed |
| Login/Registration | ❌ Missing | Auth system + DB |
| User Onboarding | ❌ Missing | Multi-step flow |
| Main Dashboard | ❌ Missing | Central hub page |
| User Health Profile | ❌ Missing | Profile management |
| AI Assistant Interface | ❌ Missing | Chat UI + backend |
| Assessment Results | ✅ Partial | ResultsDisplay exists |
| Recommendations Interface | ✅ Partial | ResultsDisplay covers |
| Daily Routine Planner | ❌ Missing | New component |
| Progress Dashboard | ❌ Missing | New component |
| Authentication (JWT/Session) | ❌ Missing | New backend |
| Password Hashing | ❌ Missing | bcrypt/scrypt |
| User Preferences/Allergies | ❌ Missing | Profile schema |
| Medical History | ❌ Missing | Profile schema |
| Consent/Access Controls | ❌ Missing | New backend |
| Premium Wellness Aesthetic | ✅ Good base | Refine colors, spacing |
| Sage/Cream/White Theme | ✅ Partial | Tailwind config exists |
| Mobile-First Responsive | ✅ Good | Verify all new pages |
| Reusable UI Components | ✅ Partial | Extend library |
| Smooth Transitions | ✅ Framer Motion | Apply consistently |
| Consistent Typography | ✅ Partial | Define scale |
| Accessible Design | ⚠️ Basic | Audit & improve |
| Loading/Empty/Error States | ⚠️ Partial | Standardize |

### Phase 2: AI & Symptom Intelligence Engine

| Requirement | Current Status | Gap |
|-------------|---------------|-----|
| Configurable LLM Provider | ❌ Missing | New abstraction layer |
| Natural Language Understanding | ✅ Rule-based | Replace with LLM |
| Multi-turn Conversation | ❌ Missing | Chat history + context |
| Context Retention | ❌ Missing | Session management |
| Follow-up Question Generation | ❌ Missing | LLM-powered |
| Hindi/Marathi/English Support | ❌ Missing | i18n + multilingual prompts |
| Structured JSON Outputs | ❌ Missing | Function calling / schema |
| Symptom Extraction/Normalization | ✅ Partial | Enhance with LLM |
| Duration/Severity Extraction | ❌ Missing | New LLM capability |
| Misspelling/Synonym Recognition | ✅ Good | Enhance |
| Negation Detection | ❌ Missing | New LLM capability |
| Existing ML Model Evaluation | ⚠️ Needs review | Test accuracy, retrain if needed |
| Safety Engine | ✅ Partial | Expand significantly |
| Emergency Detection | ⚠️ Basic red flags | Comprehensive system |
| Red-flag Identification | ✅ Partial | Expand to all conditions |
| Allergy Checks | ✅ Partial | Integrate with user profile |
| Medication Interactions | ✅ Herb-drug only | Full drug-drug + herb-drug |
| Contraindication Checks | ✅ Partial | Expand with user profile |
| Medical Referral Guidance | ✅ Basic | Structured escalation |
| Safety Override AI | ❌ Missing | Architecture pattern |

### Phase 3: Personalized Wellness & Recommendation Engine

| Requirement | Current Status | Gap |
|-------------|---------------|-----|
| Curated Knowledge Base | ✅ Good base | Expand significantly |
| Evidence-aware Recommendations | ⚠️ Partial | Add citations/evidence grades |
| Personalized Nutrition | ✅ Diet engine | Enhance with user profile |
| Daily Lifestyle/Fitness | ✅ Lifestyle engine | Daily planner UI |
| Sleep/Hydration/Exercise Tracking | ❌ Missing | New tracking system |
| Symptom Tracking | ❌ Missing | New tracking system |
| Adaptive Recommendations | ❌ Missing | Feedback loop + ML |
| Progress Analytics | ❌ Missing | Dashboard + charts |

---

## 3. IMPLEMENTATION ROADMAP

### Phase 1: Foundation & UI/UX (Weeks 1-4)

#### Week 1: Backend Foundation & Authentication
- [ ] Set up PostgreSQL/SQLite database with SQLAlchemy
- [ ] Create User model (auth, profile, preferences, medical history)
- [ ] Implement JWT authentication (register, login, refresh, logout)
- [ ] Add password hashing (bcrypt)
- [ ] Create consent/privacy models
- [ ] Set up Alembic migrations
- [ ] Add API middleware for auth protection
- [ ] Create user profile CRUD endpoints

#### Week 2: Core Pages - Landing, Auth, Onboarding
- [ ] Landing Page (Hero, Features, Testimonials, CTA, Footer)
- [ ] Login Page (email/password, validation, error states)
- [ ] Registration Page (multi-step, consent, validation)
- [ ] User Onboarding Flow (5 steps: basics, health goals, conditions, preferences, complete)
- [ ] Protected Route wrapper
- [ ] Auth context/provider for React

#### Week 3: Dashboard & Profile Pages
- [ ] Main Dashboard (overview cards, quick actions, recent activity)
- [ ] User Health Profile (demographics, conditions, allergies, medications, preferences)
- [ ] Profile Edit Modal/Form
- [ ] Settings Page (notifications, privacy, language, theme)
- [ ] Navigation/Layout update (sidebar, header, user menu)

#### Week 4: AI Assistant & Assessment Integration
- [ ] AI Chat Interface (message list, input, typing indicator)
- [ ] WebSocket/SSE for streaming responses
- [ ] Integrate existing SymptomInput into chat flow
- [ ] Assessment Results Page (enhanced ResultsDisplay)
- [ ] Recommendations Page (formulations, diet, lifestyle tabs)
- [ ] Daily Routine Planner (drag-drop timeline, reminders)
- [ ] Progress Dashboard (charts: symptom trends, adherence, vitals)

### Phase 2: AI & Symptom Intelligence (Weeks 5-8)

#### Week 5: LLM Integration Layer
- [ ] Create LLM Provider abstraction (OpenAI, Anthropic, local)
- [ ] Configurable model selection (env-based)
- [ ] Structured output parsing (Zod schemas)
- [ ] Token counting & cost tracking
- [ ] Prompt template system
- [ ] Response caching layer

#### Week 6: Conversational AI System
- [ ] Multi-turn conversation management
- [ ] Context window management (sliding window + summarization)
- [ ] Follow-up question generation (LLM-powered)
- [ ] Symptom extraction + normalization (LLM + existing dictionary)
- [ ] Duration/severity extraction
- [ ] Negation detection
- [ ] Hindi/Marathi/English support (multilingual prompts + i18n)

#### Week 7: Safety Engine Enhancement
- [ ] Emergency symptom taxonomy (expand red flags)
- [ ] Real-time safety check middleware
- [ ] Allergy cross-reference (user profile ↔ recommendations)
- [ ] Medication interaction engine (drug-drug + herb-drug)
- [ ] Contraindication checker (conditions + pregnancy + age)
- [ ] Structured escalation protocol (emergency → urgent → routine)
- [ ] Safety override pattern (always execute before AI response)

#### Week 8: ML Model Evaluation & Integration
- [ ] Evaluate current SVC accuracy on test set
- [ ] Retrain with `probability=True` if needed
- [ ] Compare with LLM-based classification
- [ ] Ensemble approach (ML + LLM consensus)
- [ ] Model versioning & A/B testing framework
- [ ] Feature importance analysis
- [ ] Confidence calibration

### Phase 3: Personalized Wellness Engine (Weeks 9-12)

#### Week 9: Knowledge Base Expansion
- [ ] Curate herb database (500+ herbs with evidence grades)
- [ ] Formulation database (200+ classical + modern)
- [ ] Condition protocols (evidence-based pathways)
- [ ] Drug interaction database (FDA + Ayurvedic)
- [ ] Nutrition database (foods, nutrients, Ayurvedic properties)
- [ ] Citation/evidence grading system

#### Week 10: Personalization Engine
- [ ] User embedding (constitution + conditions + preferences)
- [ ] Recommendation scoring algorithm
- [ ] Dynamic dosage adjustment (age, weight, severity)
- [ ] Seasonal/ritucharya adjustments
- [ ] Conflict resolution (competing recommendations)
- [ ] Explanation generation for each recommendation

#### Week 11: Tracking & Analytics
- [ ] Daily logging (sleep, hydration, exercise, symptoms, mood)
- [ ] Adherence tracking (taken vs prescribed)
- [ ] Symptom trend analysis (time series)
- [ ] Correlation detection (lifestyle ↔ symptoms)
- [ ] Progress reports (weekly/monthly PDF)
- [ ] Data export (CSV, JSON)

#### Week 12: Adaptive Recommendations & Polish
- [ ] Feedback loop (thumbs up/down → reweight)
- [ ] Bandit algorithm for exploration/exploitation
- [ ] Notification system (reminders, alerts, insights)
- [ ] Performance optimization
- [ ] Accessibility audit (WCAG 2.1 AA)
- [ ] Cross-browser testing
- [ ] Load testing
- [ ] Documentation & deployment guide

---

## 4. TECHNICAL ARCHITECTURE DECISIONS

### 4.1 Database Schema (Phase 1)

```sql
-- Users & Authentication
users: id, email, password_hash, name, role, email_verified, created_at, updated_at
user_sessions: id, user_id, token_hash, expires_at, device_info

-- Health Profile
health_profiles: id, user_id, date_of_birth, gender, height_cm, weight_kg, 
                 prakriti_vata, prakriti_pitta, prakriti_kapha,
                 vikriti_vata, vikriti_pitta, vikriti_kapha,
                 agni_type, koshtha_type, satmya, sara_scores,
                 created_at, updated_at

conditions: id, user_id, name, icd10, diagnosed_date, status, severity, notes
allergies: id, user_id, allergen, reaction, severity
medications: id, user_id, name, dosage, frequency, route, prescribed_for, started_date
preferences: id, user_id, language, theme, notifications, diet_type, exercise_level

-- Consent & Privacy
consents: id, user_id, consent_type, granted, version, timestamp, ip_address

-- Tracking
daily_logs: id, user_id, date, sleep_hours, sleep_quality, hydration_ml,
            exercise_minutes, exercise_type, mood, energy_level, notes
symptom_logs: id, user_id, date, symptom_id, severity, duration, triggers, notes
adherence_logs: id, user_id, date, recommendation_id, taken, notes

-- AI Conversations
conversations: id, user_id, title, started_at, ended_at, summary
messages: id, conversation_id, role, content, structured_data, tokens_used, created_at

-- Recommendations
recommendations: id, user_id, type, content, evidence_grade, 
                 reasoning, status, created_at, expires_at
recommendation_feedback: id, recommendation_id, user_id, rating, comment, created_at
```

### 4.2 API Structure (Phase 1-2)

```
/api/v1/
├── auth/
│   ├── POST   /register
│   ├── POST   /login
│   ├── POST   /refresh
│   ├── POST   /logout
│   ├── POST   /forgot-password
│   └── POST   /reset-password
├── users/
│   ├── GET    /me
│   ├── PATCH  /me
│   ├── GET    /me/profile
│   ├── PATCH  /me/profile
│   ├── GET    /me/conditions
│   ├── POST   /me/conditions
│   ├── PATCH  /me/conditions/:id
│   ├── DELETE /me/conditions/:id
│   ├── GET    /me/allergies
│   ├── POST   /me/allergies
│   ├── GET    /me/medications
│   ├── POST   /me/medications
│   ├── GET    /me/preferences
│   ├── PATCH  /me/preferences
│   └── GET    /me/consents
├── conversations/
│   ├── GET    /
│   ├── POST   /
│   ├── GET    /:id
│   ├── POST   /:id/messages
│   └── DELETE /:id
├── ai/
│   ├── POST   /chat              # Main chat endpoint
│   ├── POST   /symptoms/extract  # Symptom extraction
│   ├── POST   /followup/generate # Follow-up questions
│   └── POST   /safety/check      # Safety validation
├── assessment/
│   ├── POST   /symptoms/recognize
│   ├── POST   /predict
│   ├── GET    /dosha/questions
│   └── POST   /dosha/submit
├── recommendations/
│   ├── GET    /
│   ├── GET    /:id
│   ├── POST   /:id/feedback
│   └── GET    /daily-plan
├── tracking/
│   ├── POST   /daily-log
│   ├── GET    /daily-log
│   ├── POST   /symptoms
│   ├── GET    /symptoms
│   ├── POST   /adherence
│   └── GET    /progress
└── wellness/
    ├── GET    /formulations
    ├── GET    /herbs
    ├── GET    /nutrition
    └── GET    /protocols
```

### 4.3 Frontend Architecture (Phase 1)

```
src/
├── app/                    # App router (React Router v6)
│   ├── layout.tsx          # Root layout with providers
│   ├── routes.tsx          # Route definitions
│   └── providers.tsx       # Auth, Theme, Query, i18n providers
├── pages/                  # Page components
│   ├── LandingPage.tsx
│   ├── LoginPage.tsx
│   ├── RegisterPage.tsx
│   ├── OnboardingFlow.tsx
│   ├── DashboardPage.tsx
│   ├── ProfilePage.tsx
│   ├── ChatPage.tsx
│   ├── AssessmentPage.tsx
│   ├── ResultsPage.tsx
│   ├── RecommendationsPage.tsx
│   ├── DailyPlannerPage.tsx
│   └── ProgressPage.tsx
├── components/
│   ├── ui/                 # Base components (Button, Card, Input, etc.)
│   ├── layout/             # Header, Sidebar, Footer, UserMenu
│   ├── forms/              # Form components with validation
│   ├── chat/               # MessageList, MessageInput, TypingIndicator
│   ├── assessment/         # SymptomInput, DoshaAssessment, ResultsDisplay
│   ├── wellness/           # FormulationCard, DietCard, LifestyleCard
│   ├── tracking/           # LogForm, TrendChart, ProgressRing
│   └── common/             # Loading, Empty, Error, Modal, Toast
├── hooks/                  # Custom hooks
│   ├── useAuth.ts
│   ├── useChat.ts
│   ├── useTracking.ts
│   └── useRecommendations.ts
├── lib/
│   ├── api.ts              # Axios instance + endpoints
│   ├── auth.ts             # Token management
│   ├── i18n.ts             # Translations (en, hi, mr)
│   ├── schemas.ts          # Zod validation schemas
│   └── utils.ts            # Helpers
├── store/                  # Zustand/Redux for global state
│   ├── authStore.ts
│   ├── chatStore.ts
│   └── trackingStore.ts
├── types/                  # TypeScript types
└── styles/
    ├── globals.css
    ├── tailwind.css
    └── theme.ts            # Design tokens
```

---

## 5. DESIGN SYSTEM SPECIFICATION

### 5.1 Color Palette (Sage/Green Wellness Theme)

```css
/* Primary - Sage Green */
--color-sage-50: #f6faf6;
--color-sage-100: #e8f5e8;
--color-sage-200: #d1ebd1;
--color-sage-300: #a3d9a3;
--color-sage-400: #74c474;
--color-sage-500: #4aad4a;  /* Primary */
--color-sage-600: #3d8b3d;  /* Hover */
--color-sage-700: #316b31;
--color-sage-800: #285428;
--color-sage-900: #1f421f;

/* Accent - Warm Terracotta/Ayurveda */
--color-ayurveda-50: #fef7f0;
--color-ayurveda-100: #fdecd9;
--color-ayurveda-200: #fad9b3;
--color-ayurveda-300: #f8c080;
--color-ayurveda-400: #f5a045;
--color-ayurveda-500: #f2851a;  /* Accent */
--color-ayurveda-600: #e06d15;  /* Hover */
--color-ayurveda-700: #c45412;
--color-ayurveda-800: #9d4313;
--color-ayurveda-900: #7d3611;

/* Neutral - Cream/White */
--color-cream-50: #fdfcf8;
--color-cream-100: #faf8f0;
--color-cream-200: #f5f2e6;
--color-cream-300: #ebe5d4;
--color-cream-400: #dcd4bf;

/* Semantic */
--color-success: #2e7d32;
--color-warning: #f57c00;
--color-error: #c62828;
--color-info: #1565c0;

/* Dosha Colors */
--color-dosha-vata: #6366f1;    /* Indigo */
--color-dosha-pitta: #ef4444;   /* Red */
--color-dosha-kapha: #14b8a6;   /* Teal */
```

### 5.2 Typography Scale

```css
/* Font Families */
--font-display: 'Plus Jakarta Sans', sans-serif;  /* Headings */
--font-body: 'Inter', sans-serif;                  /* Body text */
--font-devanagari: 'Noto Sans Devanagari', sans-serif; /* Hindi/Marathi */
--font-mono: 'JetBrains Mono', monospace;          /* Code */

/* Type Scale */
--text-xs: 0.75rem;    /* 12px */
--text-sm: 0.875rem;   /* 14px */
--text-base: 1rem;     /* 16px */
--text-lg: 1.125rem;   /* 18px */
--text-xl: 1.25rem;    /* 20px */
--text-2xl: 1.5rem;    /* 24px */
--text-3xl: 1.875rem;  /* 30px */
--text-4xl: 2.25rem;   /* 36px */
--text-5xl: 3rem;      /* 48px */
--text-6xl: 3.75rem;   /* 60px */

/* Weights */
--font-normal: 400;
--font-medium: 500;
--font-semibold: 600;
--font-bold: 700;
--font-extrabold: 800;
```

### 5.3 Spacing & Layout

```css
/* Spacing Scale (4px base) */
--space-1: 0.25rem;  /* 4px */
--space-2: 0.5rem;   /* 8px */
--space-3: 0.75rem;  /* 12px */
--space-4: 1rem;     /* 16px */
--space-5: 1.25rem;  /* 20px */
--space-6: 1.5rem;   /* 24px */
--space-8: 2rem;     /* 32px */
--space-10: 2.5rem;  /* 40px */
--space-12: 3rem;    /* 48px */
--space-16: 4rem;    /* 64px */
--space-20: 5rem;    /* 80px */
--space-24: 6rem;    /* 96px */

/* Border Radius */
--radius-sm: 0.25rem;
--radius-md: 0.375rem;
--radius-lg: 0.5rem;
--radius-xl: 0.75rem;
--radius-2xl: 1rem;
--radius-full: 9999px;

/* Container Widths */
--container-sm: 640px;
--container-md: 768px;
--container-lg: 1024px;
--container-xl: 1280px;
--container-2xl: 1536px;
--container-main: 1200px;
```

### 5.4 Component Standards

| Component | Variants | States |
|-----------|----------|--------|
| Button | primary, secondary, ghost, outline, destructive | default, hover, active, disabled, loading |
| Input | default, textarea, select | default, focus, error, disabled |
| Card | elevated, outlined, filled | default, hover |
| Badge | default, success, warning, error, outline | default |
| Avatar | sm, md, lg, xl | default, online, away |
| Modal | default, confirmation, form | open, closing |
| Toast | success, error, warning, info | entering, exiting |

---

## 6. RISK ASSESSMENT & MITIGATION

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| ML model version mismatch causes prediction errors | High | High | Retrain model with current scikit-learn, enable probability=True |
| LLM integration complexity & cost | Medium | High | Abstract provider, implement caching, use structured outputs |
| Multilingual quality (Hindi/Marathi) | Medium | Medium | Use professional translations for UI, few-shot prompts for AI |
| Safety override reliability | High | Critical | Hard-coded safety layer that executes BEFORE any AI response |
| Database migration complexity | Medium | Medium | Use Alembic, thorough testing, backup strategy |
| Performance with real-time chat | Medium | Medium | WebSocket + streaming, optimistic UI updates |
| Regulatory/compliance (health data) | Medium | High | HIPAA/GDPR patterns, encryption, audit logs, consent management |
| Scope creep | High | Medium | Strict phase gates, prioritize MVP features |

---

## 7. SUCCESS METRICS

### Phase 1 (Foundation)
- [ ] All 10 required pages implemented and responsive
- [ ] Authentication flow working (register → login → protected routes)
- [ ] User profiles persist across sessions
- [ ] Lighthouse score > 90 (Performance, Accessibility, Best Practices, SEO)
- [ ] Zero critical accessibility violations

### Phase 2 (AI Intelligence)
- [ ] Multi-turn conversation with context retention (>5 turns)
- [ ] Symptom extraction F1 > 0.85 on test set
- [ ] Safety engine catches 100% of known emergency patterns
- [ ] Hindi/Marathi UI complete, AI responses in all 3 languages
- [ ] Average response time < 3 seconds (streaming)

### Phase 3 (Wellness Engine)
- [ ] Daily tracking adherence > 60% (7-day retention)
- [ ] Recommendation relevance rating > 4/5
- [ ] Progress dashboard loads < 2 seconds
- [ ] Adaptive recommendations show measurable improvement in 30 days

---

## 8. IMMEDIATE NEXT STEPS

1. **Create database models & migrations** (Week 1, Day 1-2)
2. **Implement authentication system** (Week 1, Day 2-4)
3. **Build Landing Page** (Week 1, Day 4-5)
4. **Build Login/Register Pages** (Week 2, Day 1-2)
5. **Build Onboarding Flow** (Week 2, Day 2-4)
6. **Set up LLM provider abstraction** (Week 5, Day 1-2)

---

## 9. FILES TO CREATE/MODIFY (Phase 1 Priority)

### New Backend Files
```
backend/
├── models/
│   ├── __init__.py
│   ├── user.py
│   ├── health_profile.py
│   ├── condition.py
│   ├── allergy.py
│   ├── medication.py
│   ├── preference.py
│   ├── consent.py
│   ├── daily_log.py
│   ├── symptom_log.py
│   ├── conversation.py
│   ├── message.py
│   └── recommendation.py
├── schemas/
│   ├── __init__.py
│   ├── auth.py
│   ├── user.py
│   ├── health.py
│   ├── chat.py
│   └── tracking.py
├── services/
│   ├── __init__.py
│   ├── auth_service.py
│   ├── user_service.py
│   ├── llm_service.py
│   ├── safety_service.py
│   ├── recommendation_service.py
│   └── tracking_service.py
├── middleware/
│   ├── __init__.py
│   ├── auth_middleware.py
│   └── safety_middleware.py
├── database.py
├── config.py
└── main.py (refactored)
```

### New Frontend Files
```
frontend/src/
├── app/
│   ├── layout.tsx
│   ├── routes.tsx
│   └── providers.tsx
├── pages/
│   ├── LandingPage.tsx
│   ├── LoginPage.tsx
│   ├── RegisterPage.tsx
│   ├── OnboardingFlow.tsx
│   ├── DashboardPage.tsx
│   ├── ProfilePage.tsx
│   ├── ChatPage.tsx
│   ├── AssessmentPage.tsx
│   ├── ResultsPage.tsx
│   ├── RecommendationsPage.tsx
│   ├── DailyPlannerPage.tsx
│   └── ProgressPage.tsx
├── components/
│   ├── layout/
│   │   ├── Header.tsx
│   │   ├── Sidebar.tsx
│   │   ├── Footer.tsx
│   │   └── UserMenu.tsx
│   ├── forms/
│   │   ├── LoginForm.tsx
│   │   ├── RegisterForm.tsx
│   │   ├── ProfileForm.tsx
│   │   └── OnboardingForms.tsx
│   ├── chat/
│   │   ├── ChatContainer.tsx
│   │   ├── MessageList.tsx
│   │   ├── MessageBubble.tsx
│   │   ├── MessageInput.tsx
│   │   └── TypingIndicator.tsx
│   ├── wellness/
│   │   ├── FormulationCard.tsx
│   │   ├── DietRecommendationCard.tsx
│   │   ├── LifestyleRecommendationCard.tsx
│   │   └── DailyRoutineTimeline.tsx
│   ├── tracking/
│   │   ├── DailyLogForm.tsx
│   │   ├── SymptomLogForm.tsx
│   │   ├── TrendChart.tsx
│   │   ├── ProgressRing.tsx
│   │   └── AdherenceCalendar.tsx
│   └── common/
│       ├── LoadingSpinner.tsx
│       ├── EmptyState.tsx
│       ├── ErrorBoundary.tsx
│       ├── Modal.tsx
│       └── Toast.tsx
├── hooks/
│   ├── useAuth.ts
│   ├── useChat.ts
│   ├── useTracking.ts
│   └── useRecommendations.ts
├── lib/
│   ├── api.ts
│   ├── auth.ts
│   ├── i18n.ts
│   ├── schemas.ts
│   └── utils.ts
├── store/
│   ├── authStore.ts
│   ├── chatStore.ts
│   └── trackingStore.ts
├── types/
│   ├── api.ts
│   ├── user.ts
│   ├── chat.ts
│   └── wellness.ts
└── styles/
    ├── theme.ts
    └── globals.css
```

---

*Document Version: 1.0*
*Created: $(date)*
*Project: AyuCare AI - Ayurvedic Wellness Platform Upgrade*