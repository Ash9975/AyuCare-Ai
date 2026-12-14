"""AyuCare AI - Main Flask Application."""
import asyncio
import json
import logging
import os
import threading
from datetime import datetime
from typing import List, Optional

# Load environment variables from .env BEFORE any module reads them
# (backend.database and services read env vars at import time).
try:
    from dotenv import load_dotenv
    _base_dir = os.path.dirname(os.path.abspath(__file__))
    load_dotenv(os.path.join(_base_dir, ".env"))          # backend/.env
    load_dotenv(os.path.join(os.path.dirname(_base_dir), ".env"))  # project root .env
except ImportError:  # pragma: no cover - python-dotenv optional
    pass

from flask import Flask, request, jsonify, send_from_directory, g
from werkzeug.security import safe_join
from flask_cors import CORS
from pathlib import Path

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Synchronous bridge to the async LLM client.
#
# The LLM SDKs (openai / anthropic) are async, but every Flask route here is
# synchronous and the auth + safety decorators are synchronous wrappers, so
# Flask never sees a coroutine function it could drive itself (and the
# `async` extra / asgiref is not installed).  Converting the whole application
# to async would be a large, risky change for three routes, so instead the
# async LLM calls are executed on one long-lived background event loop.  A
# single shared loop matters: the pooled httpx client inside AsyncOpenAI must
# stay bound to the same loop for the lifetime of the process.
# ---------------------------------------------------------------------------
_llm_loop: Optional[asyncio.AbstractEventLoop] = None
_llm_loop_lock = threading.Lock()


def _get_llm_loop() -> asyncio.AbstractEventLoop:
    """Return the shared background event loop, starting it on first use."""
    global _llm_loop
    with _llm_loop_lock:
        if _llm_loop is None or _llm_loop.is_closed():
            _llm_loop = asyncio.new_event_loop()
            threading.Thread(
                target=_llm_loop.run_forever,
                name="llm-event-loop",
                daemon=True,
            ).start()
        return _llm_loop


def run_async(coro, timeout: float = None):
    """Run an async coroutine from a synchronous Flask route and return its result."""
    if timeout is None:
        timeout = float(os.getenv("LLM_TIMEOUT", "60")) + 30
    future = asyncio.run_coroutine_threadsafe(coro, _get_llm_loop())
    return future.result(timeout=timeout)


class LLMUnavailable(Exception):
    """The configured LLM provider could not be reached or refused the call.

    Raised only at the LLM boundary so routes can answer 502 with an explicit
    error instead of a 500 crash -- and never with a fabricated reply.
    """


def llm_call(coro, timeout: float = None):
    """Run an LLM coroutine, translating any provider failure into LLMUnavailable.

    Transport errors (provider down), auth errors (bad key), rate limits and
    timeouts all surface here; the raw exception is logged server-side but
    never returned to the client, since provider errors can echo credential
    fragments.
    """
    try:
        return run_async(coro, timeout=timeout)
    except Exception as exc:
        logger.error(f"LLM provider call failed: {type(exc).__name__}: {exc}")
        raise LLMUnavailable(f"{type(exc).__name__}") from exc


def llm_unavailable_response(exc: LLMUnavailable):
    """Graceful 502 for a provider outage. Safety guidance stays available."""
    return jsonify({
        'error': 'llm_unavailable',
        'message': ('The AI service is temporarily unavailable, so no answer was '
                    'generated. Nothing was sent to the model.'),
        'safety': {
            'alerts': [],
            'note': ('If this is a medical emergency or you have severe symptoms, '
                     'call emergency services (911/112) immediately or go to the '
                     'nearest emergency department.'),
        },
    }), 502

# Import database and models
from backend.database import init_db, get_db
from sqlalchemy.exc import IntegrityError
from backend.models import (
    User, HealthProfile, Condition, Allergy, Medication,
    Preference, Consent, DailyLog, SymptomLog, AdherenceLog,
    Conversation, Message, Recommendation, RecommendationFeedback,
    RecommendationType, RecommendationStatus, RecommendationPriority,
    EvidenceGrade,
    Assessment, AssessmentStatus
)
from backend.models.conversation import ConversationStatus

# Import services
from backend.services.auth_service import get_auth_service, AuthService
from backend.services.user_service import UserService
from backend.services.llm_service import get_llm_service
from backend.services.safety_service import get_safety_engine
from backend.services.assessment_service import (
    get_question_bank, score_assessment, generate_plan,
    DISCLAIMER as ASSESSMENT_DISCLAIMER,
)

# Import middleware
from backend.middleware.auth_middleware import require_auth, optional_auth, require_role, get_current_user
from backend.middleware.safety_middleware import safety_check_required, validate_ai_response

# Import schemas
from backend.schemas.auth import (
    UserRegister, UserLogin, TokenRefresh, PasswordResetRequest,
    PasswordResetConfirm, EmailVerification
)
from backend.schemas.user import (
    UserUpdate, HealthProfileCreate, HealthProfileUpdate,
    HealthAssessmentSubmit, HealthProfileBase, PrakritiInput, VikritiInput
)
from backend.schemas.condition import ConditionCreate, ConditionUpdate
from backend.schemas.allergy import AllergyCreate, AllergyUpdate
from backend.schemas.medication import MedicationCreate, MedicationUpdate
from backend.schemas.preference import PreferenceUpdate
from backend.schemas.consent import ConsentCreate, ConsentUpdate
from backend.schemas.tracking import (
    DailyLogCreate, DailyLogUpdate, SymptomLogCreate,
    SymptomLogUpdate, AdherenceLogCreate, AdherenceLogUpdate
)
from backend.schemas.chat import (
    ConversationCreate, ConversationUpdate, ChatRequest,
    SymptomExtractionRequest, FollowupGenerationRequest
)
from backend.schemas.recommendation import RecommendationFeedbackCreate
from backend.schemas.assessment import AssessmentSaveRequest, AssessmentScoreRequest


# Absolute path to the built frontend.
#
# A relative '../frontend/dist' is resolved against the *process CWD*, so
# starting the server from the project root made every /assets/*.js and CSS
# request miss and fall through to index.html -- the browser then received
# HTML where it expected JavaScript and rendered a blank page.
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"

# A skipped frontend build is the most common "the site is blank" failure on a
# fresh deploy: every non-API route would fall through to a missing index.html
# and answer 404. Say so at startup instead of letting it surface later.
if not (FRONTEND_DIST / "index.html").is_file():
    logger.warning(
        "frontend/dist/index.html is missing (looked in %s). The React build "
        "has not been produced, so / will answer 404 until `npm run build` "
        "runs in frontend/.",
        FRONTEND_DIST,
    )

# Initialize Flask app
app = Flask(__name__,
            static_folder=str(FRONTEND_DIST),
            template_folder=str(FRONTEND_DIST))

# Enable CORS
#
# In production the SPA is served by this same process (frontend/dist), so
# every request is same-origin and CORS never comes into play. The list below
# only matters when the frontend is hosted somewhere else -- override it with
# a comma-separated CORS_ORIGINS (e.g. https://myapp.onrender.com).
_cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
] or [
    "http://localhost:3000",
    "http://localhost:5000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5000",
]
CORS(app, supports_credentials=True, origins=_cors_origins)

# Initialize database on startup
with app.app_context():
    init_db()
    logger.info("Database initialized")


@app.teardown_appcontext
def _close_auth_session(exception=None):
    """Release the request-scoped session created by ``get_current_user``.

    Keeping that session open for the whole request is what lets the returned
    ``User`` instance stay attached (so relationship attributes such as
    ``user.conditions`` can be lazy-loaded); it must still be closed once the
    request finishes.
    """
    db = g.pop("auth_session", None)
    if db is not None:
        try:
            db.close()
        except Exception:  # pragma: no cover - never fail a response here
            logger.warning("Failed to close auth session", exc_info=True)


# ============================================================
# HEALTH CHECK
# ============================================================
@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'ok',
        'service': 'AyuCare AI',
        'version': '2.0.0',
        'features': {
            'auth': True,
            'ai_chat': True,
            'safety_engine': True,
            'tracking': True,
            'recommendations': True,
        }
    })


# ============================================================
# AUTHENTICATION ROUTES
# ============================================================
@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register new user.

    Every exit path (success, validation error, conflict, unexpected
    failure) returns a JSON body with an accurate HTTP status — never an
    empty or HTML response, which would crash the frontend's JSON parser.
    """
    raw = request.get_json(silent=True)
    if not isinstance(raw, dict):
        return jsonify({
            'error': 'validation_error',
            'message': 'Request body must be a JSON object with name, email, password and password_confirm fields',
        }), 400

    try:
        data = UserRegister(**raw)
    except Exception as e:
        return jsonify({
            'error': 'validation_error',
            'message': str(e),
        }), 400

    db = None
    try:
        db = next(get_db())
        auth_service = AuthService(db)
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')

        user, tokens = auth_service.register(data, ip_address, user_agent)

        return jsonify({
            'success': True,
            'user': user.to_dict(),
            'tokens': tokens.dict(),
        }), 201
    except ValueError as e:
        message = str(e)
        # "Email already registered" is a conflict, not a malformed request.
        if 'already registered' in message.lower():
            return jsonify({
                'error': 'registration_conflict',
                'message': message,
            }), 409
        return jsonify({
            'error': 'registration_failed',
            'message': message,
        }), 400
    except IntegrityError:
        if db is not None:
            db.rollback()
        return jsonify({
            'error': 'registration_conflict',
            'message': 'Email already registered',
        }), 409
    except Exception:
        # e.g. SQLite "database is locked" — must still be JSON, not an HTML debugger page.
        logger.exception('Unexpected error during registration')
        if db is not None:
            db.rollback()
        return jsonify({
            'error': 'internal_error',
            'message': 'Registration failed due to an unexpected server error. Please try again.',
        }), 500
    finally:
        if db is not None:
            db.close()


@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login."""
    try:
        data = UserLogin(**request.get_json())
    except Exception as e:
        return jsonify({
            'error': 'validation_error',
            'message': str(e),
        }), 400

    db = next(get_db())
    try:
        auth_service = AuthService(db)
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')

        user, tokens = auth_service.login(data, ip_address, user_agent)

        return jsonify({
            'success': True,
            'user': user.to_dict(),
            'tokens': tokens.dict(),
        })
    except ValueError as e:
        return jsonify({
            'error': 'login_failed',
            'message': str(e),
        }), 401
    finally:
        db.close()


@app.route('/api/auth/refresh', methods=['POST'])
def refresh_token():
    """Refresh access token."""
    try:
        data = TokenRefresh(**request.get_json())
    except Exception as e:
        return jsonify({
            'error': 'validation_error',
            'message': str(e),
        }), 400

    db = next(get_db())
    try:
        auth_service = AuthService(db)
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')

        tokens = auth_service.refresh_tokens(data, ip_address, user_agent)

        return jsonify({
            'success': True,
            'tokens': tokens.dict(),
        })
    except ValueError as e:
        return jsonify({
            'error': 'refresh_failed',
            'message': str(e),
        }), 401
    finally:
        db.close()


@app.route('/api/auth/logout', methods=['POST'])
@require_auth
def logout():
    """User logout."""
    user = get_current_user()
    refresh_token = request.get_json().get('refresh_token') if request.get_json() else None

    db = next(get_db())
    try:
        auth_service = AuthService(db)
        auth_service.logout(user.id, refresh_token)

        return jsonify({'success': True, 'message': 'Logged out successfully'})
    finally:
        db.close()


@app.route('/api/auth/verify-email', methods=['POST'])
def verify_email():
    """Verify email with token."""
    try:
        data = EmailVerification(**request.get_json())
    except Exception as e:
        return jsonify({
            'error': 'validation_error',
            'message': str(e),
        }), 400

    db = next(get_db())
    try:
        auth_service = AuthService(db)
        # In practice, get user_id from token or request
        user_id = request.get_json().get('user_id')
        if not user_id:
            return jsonify({'error': 'user_id_required'}), 400

        success = auth_service.verify_email(user_id, data.token)

        if success:
            return jsonify({'success': True, 'message': 'Email verified successfully'})
        else:
            return jsonify({'error': 'invalid_token', 'message': 'Invalid or expired verification token'}), 400
    finally:
        db.close()


@app.route('/api/auth/forgot-password', methods=['POST'])
def forgot_password():
    """Request password reset."""
    try:
        data = PasswordResetRequest(**request.get_json())
    except Exception as e:
        return jsonify({
            'error': 'validation_error',
            'message': str(e),
        }), 400

    db = next(get_db())
    try:
        auth_service = AuthService(db)
        token = auth_service.request_password_reset(data.email)

        # In production, send email with token
        # For now, return token in development
        if os.getenv('FLASK_ENV') == 'development':
            return jsonify({
                'success': True,
                'message': 'Password reset token generated',
                'dev_token': token,
            })

        return jsonify({'success': True, 'message': 'If email exists, reset instructions sent'})
    finally:
        db.close()


@app.route('/api/auth/reset-password', methods=['POST'])
def reset_password():
    """Reset password with token."""
    try:
        data = PasswordResetConfirm(**request.get_json())
    except Exception as e:
        return jsonify({
            'error': 'validation_error',
            'message': str(e),
        }), 400

    db = next(get_db())
    try:
        auth_service = AuthService(db)
        success = auth_service.reset_password(data.token, data.password)

        if success:
            return jsonify({'success': True, 'message': 'Password reset successful'})
        else:
            return jsonify({'error': 'invalid_token', 'message': 'Invalid or expired reset token'}), 400
    finally:
        db.close()


# ============================================================
# USER PROFILE ROUTES
# ============================================================
@app.route('/api/users/me', methods=['GET'])
@require_auth
def get_current_user_profile():
    """Get current user profile."""
    user = get_current_user()
    return jsonify({'user': user.to_dict()})


@app.route('/api/users/me', methods=['PATCH'])
@require_auth
def update_current_user():
    """Update current user profile."""
    try:
        data = UserUpdate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        updated_user = user_service.update_user(user.id, data)
        return jsonify({'user': updated_user.to_dict()})
    except ValueError as e:
        return jsonify({'error': 'update_failed', 'message': str(e)}), 400
    finally:
        db.close()


# ============================================================
# HEALTH PROFILE ROUTES
# ============================================================
@app.route('/api/users/me/health-profile', methods=['GET'])
@require_auth
def get_health_profile():
    """Get user's health profile."""
    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        profile = user_service.get_health_profile(user.id)
        if not profile:
            return jsonify({'health_profile': None})
        return jsonify({'health_profile': profile.to_dict()})
    finally:
        db.close()


@app.route('/api/users/me/health-profile', methods=['POST'])
@require_auth
def create_health_profile():
    """Create health profile."""
    try:
        data = HealthProfileCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        profile = user_service.create_health_profile(user.id, data)
        return jsonify({'health_profile': profile.to_dict()}), 201
    except ValueError as e:
        return jsonify({'error': 'creation_failed', 'message': str(e)}), 400
    finally:
        db.close()


@app.route('/api/users/me/health-profile', methods=['PATCH'])
@require_auth
def update_health_profile():
    """Update health profile."""
    try:
        data = HealthProfileUpdate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        profile = user_service.update_health_profile(user.id, data)
        return jsonify({'health_profile': profile.to_dict()})
    except ValueError as e:
        return jsonify({'error': 'update_failed', 'message': str(e)}), 400
    finally:
        db.close()


@app.route('/api/users/me/health-assessment', methods=['POST'])
@require_auth
def submit_health_assessment():
    """Submit complete health assessment (prakriti + vikriti + lifestyle)."""
    try:
        data = HealthAssessmentSubmit(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        profile = user_service.submit_health_assessment(user.id, data)
        return jsonify({'health_profile': profile.to_dict()})
    except ValueError as e:
        return jsonify({'error': 'assessment_failed', 'message': str(e)}), 400
    finally:
        db.close()


# ============================================================
# ASSESSMENT ROUTES - guided Prakriti / Vikriti questionnaire
#
# The question bank and the scoring rules live in
# services/assessment_service.py and never touch an LLM: these endpoints only
# validate input, run the deterministic scorer, and persist the result.
# ============================================================
def _clean_answers(raw_answers, raw_notes):
    """Coerce answer/note keys and values to plain strings.

    Accepts ``{1: "a"}`` as happily as ``{"1": "a"}`` and translates a boolean
    ``True`` to ``"yes"``, so an older or hand-written payload still scores.
    """
    answers: dict = {}
    for key, value in (raw_answers or {}).items():
        if isinstance(key, bool):
            continue
        name = str(int(key)) if isinstance(key, (int, float)) else str(key).strip()
        if isinstance(value, bool):
            value = "yes" if value else "no"
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            value = str(int(value)) if float(value).is_integer() else str(value)
        elif not isinstance(value, str):
            continue
        value = value.strip().lower()
        if name and value:
            answers[name] = value

    notes: dict = {}
    for key, value in (raw_notes or {}).items():
        if isinstance(key, bool) or not isinstance(value, str):
            continue
        name = str(int(key)) if isinstance(key, (int, float)) else str(key).strip()
        text = value.strip()[:500]
        if name and text:
            notes[name] = text
    return answers, notes


def _validate_answers(answers: dict) -> tuple:
    """Drop anything that does not match a real question/option pair."""
    bank = get_question_bank()
    valid, dropped = {}, 0
    for question in bank["prakriti"] + bank["vikriti"]:
        key = str(question["id"])
        chosen = answers.get(key)
        if chosen is None:
            continue
        option = next((o for o in question["options"] if o["id"] == chosen), None)
        if option is None:
            dropped += 1
            continue
        valid[key] = option["id"]
    dropped += sum(1 for key in answers if key not in valid)
    return valid, dropped


def _assessment_summary(assessment: Assessment) -> dict:
    """Compact shape for history lists (no per-answer contributions)."""
    result = assessment.result or {}
    prakriti = result.get("prakriti", {})
    vikriti = result.get("vikriti", {})
    return {
        "id": assessment.id,
        "status": assessment.status.value,
        "completeness": assessment.completeness,
        "answered": result.get("totals", {}).get("answered"),
        "total": result.get("totals", {}).get("total"),
        "sufficient": result.get("sufficient"),
        "prakriti": {
            "scores": prakriti.get("scores"),
            "dominant": prakriti.get("dominant"),
            "secondary": prakriti.get("secondary"),
            "confidence": (prakriti.get("confidence") or {}).get("label"),
        },
        "vikriti": {
            "scores": vikriti.get("scores"),
            "primary_imbalance": vikriti.get("primary_imbalance"),
        },
        "completed_at": (assessment.completed_at.isoformat()
                         if assessment.completed_at else None),
        "created_at": assessment.created_at.isoformat(),
        "updated_at": assessment.updated_at.isoformat(),
    }


def _derive_agni_koshtha(answers: dict) -> tuple:
    """Map the appetite/bowel answers onto the profile's agni + koshtha fields."""
    agni = {"a": "vishama", "b": "tikshna", "c": "manda", "d": "sama"}.get(answers.get("5"))
    koshtha = {"a": "krura", "b": "mridu", "c": "madhya", "d": "madhya"}.get(answers.get("6"))
    return agni, koshtha


def _finalize_assessment(db, user, assessment: Assessment, result: dict) -> list:
    """Push a completed assessment into the profile and the plan table.

    Three things happen, in order: the aggregate percentages are written to
    ``health_profiles`` through the *existing* ``UserService`` method (so there
    is one implementation of that logic, not two), the previous assessment's
    recommendations are superseded, and the new rule-based plan rows are
    inserted with a ``reasoning`` string per row.
    """
    answers = assessment.answers or {}

    # --- 1. Aggregate scores -> health profile (existing service method) ---
    agni, koshtha = _derive_agni_koshtha(answers)
    lifestyle = HealthProfileBase(assessed_by="self")
    if agni:
        lifestyle.agni_type = agni
    if koshtha:
        lifestyle.koshtha_type = koshtha

    payload = HealthAssessmentSubmit(
        prakriti=PrakritiInput(**result["prakriti"]["scores"]),
        vikriti=VikritiInput(**result["vikriti"]["scores"]),
        lifestyle=lifestyle,
    )
    UserService(db).submit_health_assessment(user.id, payload)

    # --- 2. Personalised plan, compared against the previous attempt ---
    previous = (
        db.query(Assessment)
        .filter(Assessment.user_id == user.id,
                Assessment.status == AssessmentStatus.COMPLETED,
                Assessment.id != assessment.id)
        .order_by(Assessment.completed_at.desc())
        .first()
    )
    plan = generate_plan(
        result,
        answers,
        previous=previous.result if previous else None,
        user_conditions=[c.name for c in user.conditions
                         if c.status.value == "active"],
        user_medications=[m.name for m in user.medications if m.is_ongoing],
        user_allergies=[a.allergen for a in user.allergies],
    )

    # --- 3. Replace the old plan rows with the new ones ---
    db.query(Recommendation).filter(
        Recommendation.user_id == user.id,
        Recommendation.source == "assessment",
        Recommendation.status != RecommendationStatus.SUPERSEDED,
    ).update({"status": RecommendationStatus.SUPERSEDED},
             synchronize_session=False)

    for item in plan:
        db.add(Recommendation(
            user_id=user.id,
            type=RecommendationType(item["type"]),
            title=item["title"],
            description=item["description"],
            status=RecommendationStatus.ACTIVE,
            priority=RecommendationPriority(item["priority"]),
            evidence_grade=EvidenceGrade.TRADITIONAL,
            source="assessment",
            generated_by="assessment_rules_v1",
            reasoning=item["reasoning"],
            lifestyle_changes=item.get("lifestyle_changes"),
            food_items=item.get("food_items"),
            foods_to_avoid=item.get("foods_to_avoid"),
            tags=(item.get("tags") or []) + [
                f"question:{qid}" for qid in item.get("question_ids") or []
            ],
        ))
    return plan


@app.route('/api/assessment/questions', methods=['GET'])
def get_assessment_question_bank():
    """Full questionnaire + completion rules + scoring methodology."""
    return jsonify(get_question_bank())


@app.route('/api/assessment/latest', methods=['GET'])
@require_auth
def get_latest_assessment():
    """Return the user's draft (if any) and most recent completed attempt."""
    user = get_current_user()
    db = next(get_db())
    try:
        draft = (db.query(Assessment)
                 .filter(Assessment.user_id == user.id,
                         Assessment.status == AssessmentStatus.DRAFT)
                 .order_by(Assessment.updated_at.desc()).first())
        latest = (db.query(Assessment)
                  .filter(Assessment.user_id == user.id,
                          Assessment.status == AssessmentStatus.COMPLETED)
                  .order_by(Assessment.completed_at.desc()).first())
        count = db.query(Assessment).filter(
            Assessment.user_id == user.id,
            Assessment.status == AssessmentStatus.COMPLETED,
        ).count()
        return jsonify({
            "draft": draft.to_dict() if draft else None,
            "latest": latest.to_dict() if latest else None,
            "completed_count": count,
            "disclaimer": ASSESSMENT_DISCLAIMER,
        })
    finally:
        db.close()


@app.route('/api/assessment/history', methods=['GET'])
@require_auth
def get_assessment_history():
    """Every saved attempt for this user, newest first (per-user only)."""
    user = get_current_user()
    limit = min(int(request.args.get('limit', 20)), 50)
    db = next(get_db())
    try:
        rows = (db.query(Assessment)
                .filter(Assessment.user_id == user.id,
                        Assessment.status == AssessmentStatus.COMPLETED)
                .order_by(Assessment.completed_at.desc())
                .limit(limit).all())
        return jsonify({
            "assessments": [_assessment_summary(a) for a in rows],
            "total": db.query(Assessment).filter(
                Assessment.user_id == user.id,
                Assessment.status == AssessmentStatus.COMPLETED).count(),
        })
    finally:
        db.close()


@app.route('/api/assessment/<int:assessment_id>', methods=['GET'])
@require_auth
def get_assessment(assessment_id: int):
    """One saved attempt, with full answers, scores and plan."""
    user = get_current_user()
    db = next(get_db())
    try:
        assessment = db.query(Assessment).filter(
            Assessment.id == assessment_id,
            Assessment.user_id == user.id,
        ).first()
        if not assessment:
            return jsonify({'error': 'assessment_not_found'}), 404
        return jsonify({
            "assessment": assessment.to_dict(),
            "bank": get_question_bank(),
        })
    finally:
        db.close()


@app.route('/api/assessment/score', methods=['POST'])
@require_auth
def preview_assessment_score():
    """Score answers without saving anything (used for live preview)."""
    try:
        data = AssessmentScoreRequest(**request.get_json() or {})
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    answers, notes = _clean_answers(data.answers, data.notes)
    answers, dropped = _validate_answers(answers)
    return jsonify({
        "scores": score_assessment(answers, notes),
        "accepted_answers": len(answers),
        "dropped_answers": dropped,
    })


@app.route('/api/assessment/save', methods=['POST'])
@require_auth
def save_assessment():
    """Create/update a draft, or complete an assessment and build the plan."""
    try:
        data = AssessmentSaveRequest(**request.get_json() or {})
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        answers, notes = _clean_answers(data.answers, data.notes)
        answers, dropped = _validate_answers(answers)
        result = score_assessment(answers, notes)

        assessment = None
        if data.assessment_id:
            assessment = db.query(Assessment).filter(
                Assessment.id == data.assessment_id,
                Assessment.user_id == user.id,
            ).first()
            if not assessment:
                return jsonify({'error': 'assessment_not_found'}), 404
        elif data.status == "draft":
            # Exactly one live draft per user, so refreshing never forks state.
            assessment = (db.query(Assessment)
                          .filter(Assessment.user_id == user.id,
                                  Assessment.status == AssessmentStatus.DRAFT)
                          .order_by(Assessment.updated_at.desc()).first())
        elif data.status == "completed":
            # Completing consumes the in-progress draft: adopt it as the
            # completed attempt instead of creating a second row. Otherwise a
            # finished questionnaire would leave a stale draft behind, and the
            # next visit would resume it instead of showing the welcome screen.
            assessment = (db.query(Assessment)
                          .filter(Assessment.user_id == user.id,
                                  Assessment.status == AssessmentStatus.DRAFT)
                          .order_by(Assessment.updated_at.desc()).first())

        if assessment is None:
            assessment = Assessment(user_id=user.id)
            db.add(assessment)

        assessment.answers = answers
        assessment.notes = notes
        assessment.result = result
        assessment.status = AssessmentStatus(data.status)

        plan = None
        if data.status == "completed":
            assessment.completed_at = datetime.utcnow()
            assessment.completeness = (
                "final" if result["sufficient"] else "preliminary"
            )
            db.commit()
            db.refresh(assessment)
            plan = _finalize_assessment(db, user, assessment, result)
            assessment.plan = plan
            db.commit()
            db.refresh(assessment)
        else:
            assessment.completed_at = None
            assessment.completeness = None
            assessment.plan = None
            db.commit()
            db.refresh(assessment)

        response = {
            "assessment": assessment.to_dict(),
            "scores": result,
            "dropped_answers": dropped,
        }
        if plan is not None:
            response["plan"] = plan
        return jsonify(response), 201 if data.status == "completed" else 200
    finally:
        db.close()


# ============================================================
# SYMPTOM ASSESSMENT ROUTES  (the product's core workflow)
#
#   GET  /api/symptoms                          -> searchable symptom catalog
#   POST /api/symptom-assessments/preview       -> follow-up questions + safety
#   POST /api/symptom-assessments               -> screen, predict, explain, save
#   GET  /api/symptom-assessments               -> history
#   GET  /api/symptom-assessments/progress      -> compare over time
#   GET  /api/symptom-assessments/<id>          -> one full result
#   POST /api/symptom-assessments/<id>/followup -> how symptoms actually went
#   POST /api/symptom-assessments/<id>/explain  -> AI explanation of THIS result
# ============================================================
from backend.ml.predictor import get_predictor, PredictionError  # noqa: E402
from backend.services import symptom_assessment_service as symptom_service  # noqa: E402
from backend.schemas.symptom import (  # noqa: E402
    SymptomPreviewRequest, SymptomAssessmentCreate,
    SymptomFollowupUpdate, ExplainRequest,
)
from backend.models.symptom_assessment import (  # noqa: E402
    SymptomAssessment, SymptomAssessmentStatus, OUTCOME_CHOICES,
)


@app.route('/api/symptoms', methods=['GET'])
@optional_auth
def get_symptom_catalog():
    """The 132 symptoms the model understands, labelled and categorised.

    ``?search=`` filters server-side so the UI can offer type-to-find without
    shipping a second copy of the list.
    """
    predictor = get_predictor()
    catalog = predictor.catalog
    search = (request.args.get('search') or '').strip().lower()

    if search:
        catalog = [
            entry for entry in catalog
            if search in entry['label'].lower() or search in entry['key'].lower()
        ]

    grouped: dict = {}
    for entry in catalog:
        grouped.setdefault(entry['category'], []).append(entry)

    return jsonify({
        'symptoms': catalog,
        'categories': [
            {'name': name, 'symptoms': items}
            for name, items in grouped.items()
        ],
        'total': len(catalog),
        'model_features': predictor.n_features,
        'known_conditions': predictor.conditions,
        # Additive: which of those conditions rest on a citable association
        # and which are uncited legacy, so a client can label them rather
        # than repeating the list as if all 25 were equally sourced.
        'condition_provenance': predictor.condition_provenance,
    })


@app.route('/api/symptom-assessments/preview', methods=['POST'])
@require_auth
def preview_symptom_assessment():
    """Step 2: given symptoms, which follow-up questions should we ask?

    Also runs an early safety screen so a red flag surfaces *before* the
    person works through the questionnaire.  Nothing is persisted here.
    """
    try:
        data = SymptomPreviewRequest(**request.get_json() or {})
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    predictor = get_predictor()
    recognition = (symptom_service.recognize_free_text(data.free_text)
                   if data.free_text else None)

    selected = list(dict.fromkeys(
        [k for k in data.symptoms if k]
        + (recognition['symptom_keys'] if recognition else [])
    ))
    known = [k for k in selected if k in set(predictor.feature_names)]

    safety = symptom_service.safety_screen.screen(
        symptom_keys=known,
        free_text=data.free_text,
        answers=None,
    )

    return jsonify({
        'recognized': recognition or {'symptom_keys': [], 'negated': [],
                                      'unmatched': []},
        'reported_symptoms': known,
        'reported_labels': [predictor.symptom_label(k) for k in known],
        'unknown_symptoms': [k for k in selected
                             if k not in set(predictor.feature_names)],
        'questions': symptom_service.build_followup_questions(known),
        'safety': safety,
        'disclaimer': symptom_service.DISCLAIMER,
    })


@app.route('/api/symptom-assessments', methods=['POST'])
@require_auth
def create_symptom_assessment():
    """Steps 3-5: safety screen, ML prediction, guidance -- then persist.

    An emergency screen short-circuits the run: the response carries
    escalation guidance and ``status="escalated"`` with no prediction at all,
    so a routine wellness plan is never generated for someone who should be
    seeking urgent care.
    """
    try:
        data = SymptomAssessmentCreate(**request.get_json() or {})
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    try:
        result = symptom_service.run_assessment(
            symptoms=data.symptoms,
            free_text=data.free_text,
            answers=data.answers,
            notes=data.notes,
        )
    except PredictionError as exc:
        return jsonify({'error': 'no_match', 'message': str(exc)}), 422

    user = get_current_user()
    db = next(get_db())
    try:
        assessment = SymptomAssessment(
            user_id=user.id,
            symptoms=result['reported_symptoms'],
            free_text=data.free_text or None,
            answers=result['answers'],
            notes=result['notes'],
            status=result['status'],
            safety=result['safety'],
            result=result,
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
        return jsonify({
            'assessment': assessment.to_dict(include_detail=True),
            'summary': assessment.summary(),
        }), 201
    finally:
        db.close()


@app.route('/api/symptom-assessments', methods=['GET'])
@require_auth
def list_symptom_assessments():
    """Previous assessments for this user, newest first."""
    user = get_current_user()
    try:
        limit = min(int(request.args.get('limit', 20)), 100)
    except (TypeError, ValueError):
        limit = 20

    db = next(get_db())
    try:
        rows = (db.query(SymptomAssessment)
                .filter(SymptomAssessment.user_id == user.id)
                .order_by(SymptomAssessment.created_at.desc())
                .limit(limit).all())
        return jsonify({
            'assessments': [row.summary() for row in rows],
            'total': db.query(SymptomAssessment).filter(
                SymptomAssessment.user_id == user.id).count(),
        })
    finally:
        db.close()


@app.route('/api/symptom-assessments/progress', methods=['GET'])
@require_auth
def symptom_progress():
    """Compare reported symptoms across assessments over time.

    Returns per-run rows plus recurring-symptom and outcome roll-ups.  Nothing
    here treats an earlier model output as a confirmed condition: a previous
    ``top_condition`` is a past *suggestion*, and ``outcome`` is what the user
    later reported about their symptoms.
    """
    user = get_current_user()
    db = next(get_db())
    try:
        rows = (db.query(SymptomAssessment)
                .filter(SymptomAssessment.user_id == user.id)
                .order_by(SymptomAssessment.created_at.asc())
                .all())

        predictor = get_predictor()
        runs = []
        symptom_index: dict = {}
        outcomes: dict = {}

        for row in rows:
            summary = row.summary()
            labels = summary['reported_labels']
            runs.append({
                'id': row.id,
                'created_at': summary['created_at'],
                'status': row.status,
                'symptoms': labels,
                'top_condition': summary['top_condition'],
                'candidates': summary['candidates'],
                'information_level': summary['information_level'],
                'safety_decision': summary['safety_decision'],
                'outcome': row.outcome,
                'outcome_at': summary['outcome_at'],
            })
            for label in labels:
                entry = symptom_index.setdefault(label, {
                    'symptom': label, 'count': 0,
                    'first_seen': summary['created_at'],
                    'last_seen': summary['created_at'],
                    'assessments': [],
                })
                entry['count'] += 1
                entry['last_seen'] = summary['created_at']
                entry['assessments'].append(row.id)
            if row.outcome:
                outcomes[row.outcome] = outcomes.get(row.outcome, 0) + 1

        recurring = sorted(
            (entry for entry in symptom_index.values() if entry['count'] >= 2),
            key=lambda entry: (-entry['count'], entry['symptom']),
        )

        return jsonify({
            'runs': runs,
            'total': len(runs),
            'symptom_frequency': sorted(
                symptom_index.values(),
                key=lambda entry: (-entry['count'], entry['symptom']),
            ),
            'recurring_symptoms': recurring,
            'outcomes': outcomes,
            'outcome_choices': list(OUTCOME_CHOICES),
            'note': ('A previous prediction is a past suggestion, not a '
                     'confirmed diagnosis. Outcomes describe what you reported '
                     'about your symptoms afterwards.'),
        })
    finally:
        db.close()


@app.route('/api/symptom-assessments/<int:assessment_id>', methods=['GET'])
@require_auth
def get_symptom_assessment(assessment_id: int):
    """One full result: safety, ranked conditions, guidance, follow-up."""
    user = get_current_user()
    db = next(get_db())
    try:
        row = db.query(SymptomAssessment).filter(
            SymptomAssessment.id == assessment_id,
            SymptomAssessment.user_id == user.id,
        ).first()
        if not row:
            return jsonify({'error': 'assessment_not_found'}), 404
        return jsonify({'assessment': row.to_dict(include_detail=True)})
    finally:
        db.close()


@app.route('/api/symptom-assessments/<int:assessment_id>/followup',
           methods=['POST'])
@require_auth
def update_symptom_followup(assessment_id: int):
    """Record how the symptoms actually went, plus free-text notes.

    Appended alongside the original result -- it never edits or retroactively
    validates what the model said.
    """
    try:
        data = SymptomFollowupUpdate(**request.get_json() or {})
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        row = db.query(SymptomAssessment).filter(
            SymptomAssessment.id == assessment_id,
            SymptomAssessment.user_id == user.id,
        ).first()
        if not row:
            return jsonify({'error': 'assessment_not_found'}), 404

        row.outcome = data.outcome
        row.outcome_notes = data.notes
        row.outcome_at = datetime.utcnow()
        db.commit()
        db.refresh(row)
        return jsonify({'assessment': row.to_dict(include_detail=False)})
    finally:
        db.close()


def _build_explanation_prompt(assessment: SymptomAssessment,
                              focus: Optional[str]) -> str:
    """Ground the AI in *this* assessment's real model output.

    The prompt states the ranked candidates, their raw scores, the uncertainty
    signals and the reference description verbatim, then constrains the answer
    to explaining them.  Changing or inventing conditions is explicitly
    out of bounds.
    """
    result = assessment.result or {}
    prediction = result.get('prediction') or {}
    cards = result.get('condition_cards') or []
    safety = assessment.safety or {}
    answers = assessment.answers or {}

    candidates_lines = []
    for card in cards:
        candidates_lines.append(
            f"- Rank {card['rank']}: {card['condition']}\n"
            f"  Why the model suggested it: {card['why_considered']}\n"
            f"  Supporting symptoms: {', '.join(card['supporting_symptoms']) or 'none'}\n"
            f"  Missing typical symptoms: "
            f"{', '.join(card['missing_symptoms']) or 'none'}"
        )

    uncertainty = prediction.get('uncertainty') or {}
    status = result.get('status')
    insufficiency = result.get('insufficiency') or {}
    context = {
        'status': status,
        'reported_symptoms': result.get('reported_labels') or [],
        'answers': {k: answers.get(k) for k in
                    ('duration', 'severity', 'trajectory', 'age_range')},
        'safety_decision': safety.get('decision'),
        'safety_alerts': [a.get('title') for a in safety.get('alerts', [])],
        'ranked_candidates': candidates_lines or ['(none - safety screening '
                                                  'stopped the run)'],
        'why_no_ranking': insufficiency.get('message'),
        'stability': uncertainty.get('stability'),
        'information_level': uncertainty.get('information_level'),
        'model_notes': (result.get('model_info') or {}).get('limitations', []),
    }

    prompt = f"""You are the explanation layer for AyuCare AI. A machine-learning model has already produced the results below. Your job is ONLY to explain them clearly to the person who took the assessment.

WHAT THE MODEL OUTPUT WAS (verbatim, do not alter):
{json.dumps(context, indent=2)}

RULES - these are not negotiable:
- Never invent a condition that is not in ranked_candidates, and never remove or reorder them.
- If status is "insufficient_information", the system deliberately declined to rank. Lead with why_no_ranking, refer to the listed conditions only as "consistent with what you reported", never call any of them the top or first suggestion, and never order them by likelihood.
- Never change any score, rank, stability, or information level.
- Never say or imply the person definitely has a condition. Use "may", "could", "one possibility".
- Never use probability wording. Forbidden phrases include "most likely", "most probable", "best match", "you probably have", "likely diagnosis". The model output is a ranked list of suggestions with no calibrated probabilities, so words like "likely" misrepresent it.
- When referring to the first ranked entry, use exactly this framing: "the model's top suggestion was <condition>" or "the model's first suggestion". Do not rank the conditions by likelihood in prose.
- Never call the model output a diagnosis, and never claim clinical accuracy or validation.
- Do not prescribe medicine, do not suggest stopping or changing any prescribed medicine, and do not give dosing advice.
- Ayurvedic remedies may only be mentioned as optional complementary wellness information with that caveat.
- If safety_decision is "urgent", make sure the first thing you say is that they should be seen by a healthcare professional promptly.

FORMAT - keep it short and skimmable:
1. A summary of 2-3 sentences in plain everyday English.
2. Then headings: "What supports this", "What is missing", "What it means for you".
3. Under each heading use 3-5 short bullet points.
4. Finish with a one-line reminder that this is not a diagnosis (for example "These are possibilities, not a diagnosis.").
Avoid medical jargon. Do not output JSON, markdown tables, or a wall of text."""

    if focus:
        prompt += f"\n\nThe user specifically asked about: {focus}"
    return prompt


@app.route('/api/symptom-assessments/<int:assessment_id>/explain',
           methods=['POST'])
@require_auth
def explain_symptom_assessment(assessment_id: int):
    """AI explanation of an already-computed result via OpenRouter.

    The ML engine produced the prediction; this only words it.  Any provider
    failure returns the standard 502 with no fabricated text, and the
    deterministic guidance from the assessment stays on the page.
    """
    try:
        data = ExplainRequest(**request.get_json() or {})
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        row = db.query(SymptomAssessment).filter(
            SymptomAssessment.id == assessment_id,
            SymptomAssessment.user_id == user.id,
        ).first()
        if not row:
            return jsonify({'error': 'assessment_not_found'}), 404

        # Someone could type a red flag into the optional focus box.
        if data.focus:
            pre = symptom_service.safety_screen.screen(free_text=data.focus)
            if pre['blocked']:
                return jsonify({
                    'error': 'safety_blocked',
                    'message': symptom_service.safety_screen
                    .EMERGENCY_ESCALATION['headline'],
                    'safety': pre,
                }), 400

        if not (row.result or {}).get('condition_cards'):
            return jsonify({
                'error': 'nothing_to_explain',
                'message': ('This assessment was stopped by safety screening, '
                            'so there are no model results to explain.'),
            }), 400

        from backend.services.llm_service import LLMMessage
        prompt = _build_explanation_prompt(row, data.focus)
        messages = [
            LLMMessage(role="system", content=(
                "You explain medical machine-learning results to patients in "
                "plain English. You never diagnose, never prescribe, and never "
                "alter the model output you are given."
            )),
            LLMMessage(role="user", content=prompt),
        ]

        try:
            response = llm_call(
                get_llm_service().chat(messages=messages, temperature=0.4),
                timeout=float(os.getenv("LLM_TIMEOUT", "60")),
            )
        except LLMUnavailable as exc:
            # Logged server-side; nothing is invented here.
            return llm_unavailable_response(exc)

        explanation = (response.content or '').strip()
        if not explanation:
            return jsonify({
                'error': 'empty_response',
                'message': 'The AI returned an empty explanation.',
            }), 502

        stored = dict(row.result or {})
        stored['ai_explanation'] = {
            'content': explanation,
            'model': response.model,
            'focus': data.focus,
            'generated_at': datetime.utcnow().isoformat(),
            'grounded_in': 'the model output stored with this assessment',
        }
        row.result = stored
        db.commit()
        db.refresh(row)

        return jsonify({
            'explanation': stored['ai_explanation'],
            'assessment_id': row.id,
        })
    finally:
        db.close()


# ============================================================
# CONDITIONS ROUTES
# ============================================================
@app.route('/api/users/me/conditions', methods=['GET'])
@require_auth
def get_conditions():
    """Get user's conditions."""
    user = get_current_user()
    status = request.args.get('status')
    db = next(get_db())
    try:
        user_service = UserService(db)
        conditions = user_service.get_conditions(user.id, status)
        return jsonify({'conditions': [c.to_dict() for c in conditions]})
    finally:
        db.close()


@app.route('/api/users/me/conditions', methods=['POST'])
@require_auth
def create_condition():
    """Create condition."""
    try:
        data = ConditionCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        condition = user_service.create_condition(user.id, data)
        return jsonify({'condition': condition.to_dict()}), 201
    finally:
        db.close()


@app.route('/api/users/me/conditions/<int:condition_id>', methods=['PATCH'])
@require_auth
def update_condition(condition_id):
    """Update condition."""
    try:
        data = ConditionUpdate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        condition = user_service.update_condition(user.id, condition_id, data)
        return jsonify({'condition': condition.to_dict()})
    except ValueError as e:
        return jsonify({'error': 'update_failed', 'message': str(e)}), 404
    finally:
        db.close()


@app.route('/api/users/me/conditions/<int:condition_id>', methods=['DELETE'])
@require_auth
def delete_condition(condition_id):
    """Delete condition."""
    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        success = user_service.delete_condition(user.id, condition_id)
        if success:
            return jsonify({'success': True})
        return jsonify({'error': 'not_found'}), 404
    finally:
        db.close()


# ============================================================
# ALLERGIES ROUTES
# ============================================================
@app.route('/api/users/me/allergies', methods=['GET'])
@require_auth
def get_allergies():
    """Get user's allergies."""
    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        allergies = user_service.get_allergies(user.id)
        return jsonify({'allergies': [a.to_dict() for a in allergies]})
    finally:
        db.close()


@app.route('/api/users/me/allergies', methods=['POST'])
@require_auth
def create_allergy():
    """Create allergy."""
    try:
        data = AllergyCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        allergy = user_service.create_allergy(user.id, data)
        return jsonify({'allergy': allergy.to_dict()}), 201
    finally:
        db.close()


@app.route('/api/users/me/allergies/<int:allergy_id>', methods=['PATCH'])
@require_auth
def update_allergy(allergy_id):
    """Update allergy."""
    try:
        data = AllergyUpdate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        allergy = user_service.update_allergy(user.id, allergy_id, data)
        return jsonify({'allergy': allergy.to_dict()})
    except ValueError as e:
        return jsonify({'error': 'update_failed', 'message': str(e)}), 404
    finally:
        db.close()


@app.route('/api/users/me/allergies/<int:allergy_id>', methods=['DELETE'])
@require_auth
def delete_allergy(allergy_id):
    """Delete allergy."""
    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        success = user_service.delete_allergy(user.id, allergy_id)
        if success:
            return jsonify({'success': True})
        return jsonify({'error': 'not_found'}), 404
    finally:
        db.close()


# ============================================================
# MEDICATIONS ROUTES
# ============================================================
@app.route('/api/users/me/medications', methods=['GET'])
@require_auth
def get_medications():
    """Get user's medications."""
    user = get_current_user()
    ongoing_only = request.args.get('ongoing_only', 'false').lower() == 'true'
    db = next(get_db())
    try:
        user_service = UserService(db)
        medications = user_service.get_medications(user.id, ongoing_only)
        return jsonify({'medications': [m.to_dict() for m in medications]})
    finally:
        db.close()


@app.route('/api/users/me/medications', methods=['POST'])
@require_auth
def create_medication():
    """Create medication."""
    try:
        data = MedicationCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        medication = user_service.create_medication(user.id, data)
        return jsonify({'medication': medication.to_dict()}), 201
    finally:
        db.close()


@app.route('/api/users/me/medications/<int:medication_id>', methods=['PATCH'])
@require_auth
def update_medication(medication_id):
    """Update medication."""
    try:
        data = MedicationUpdate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        medication = user_service.update_medication(user.id, medication_id, data)
        return jsonify({'medication': medication.to_dict()})
    except ValueError as e:
        return jsonify({'error': 'update_failed', 'message': str(e)}), 404
    finally:
        db.close()


@app.route('/api/users/me/medications/<int:medication_id>', methods=['DELETE'])
@require_auth
def delete_medication(medication_id):
    """Delete medication."""
    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        success = user_service.delete_medication(user.id, medication_id)
        if success:
            return jsonify({'success': True})
        return jsonify({'error': 'not_found'}), 404
    finally:
        db.close()


# ============================================================
# PREFERENCES ROUTES
# ============================================================
@app.route('/api/users/me/preferences', methods=['GET'])
@require_auth
def get_preferences():
    """Get user preferences."""
    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        preferences = user_service.get_preferences(user.id)
        if not preferences:
            return jsonify({'preferences': None})
        return jsonify({'preferences': preferences.to_dict()})
    finally:
        db.close()


@app.route('/api/users/me/preferences', methods=['PATCH'])
@require_auth
def update_preferences():
    """Update user preferences."""
    try:
        data = PreferenceUpdate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        preferences = user_service.update_preferences(user.id, data)
        return jsonify({'preferences': preferences.to_dict()})
    finally:
        db.close()


# ============================================================
# CONSENTS ROUTES
# ============================================================
@app.route('/api/users/me/consents', methods=['GET'])
@require_auth
def get_consents():
    """Get user consents."""
    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        consents = user_service.get_consents(user.id)
        return jsonify({'consents': [c.to_dict() for c in consents]})
    finally:
        db.close()


@app.route('/api/users/me/consents', methods=['POST'])
@require_auth
def create_consent():
    """Create or update consent."""
    try:
        data = ConsentCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')

    db = next(get_db())
    try:
        user_service = UserService(db)
        consent = user_service.create_consent(user.id, data)
        return jsonify({'consent': consent.to_dict()})
    finally:
        db.close()


@app.route('/api/users/me/consents/<consent_type>', methods=['PATCH'])
@require_auth
def update_consent(consent_type):
    """Update consent."""
    try:
        data = ConsentUpdate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        user_service = UserService(db)
        consent = user_service.update_consent(user.id, consent_type, data)
        return jsonify({'consent': consent.to_dict()})
    except ValueError as e:
        return jsonify({'error': 'update_failed', 'message': str(e)}), 404
    finally:
        db.close()


# ============================================================
# TRACKING ROUTES
# ============================================================
@app.route('/api/tracking/daily-log', methods=['GET'])
@require_auth
def get_daily_logs():
    """Get user's daily logs."""
    user = get_current_user()
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    limit = int(request.args.get('limit', 30))

    # In production, query with date filters
    db = next(get_db())
    try:
        query = db.query(DailyLog).filter(DailyLog.user_id == user.id)
        if start_date:
            query = query.filter(DailyLog.log_date >= start_date)
        if end_date:
            query = query.filter(DailyLog.log_date <= end_date)
        logs = query.order_by(DailyLog.log_date.desc()).limit(limit).all()
        return jsonify({'daily_logs': [log.to_dict() for log in logs]})
    finally:
        db.close()


@app.route('/api/tracking/daily-log', methods=['POST'])
@require_auth
def create_daily_log():
    """Create or update daily log."""
    try:
        data = DailyLogCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        # Check if log exists for this date
        existing = db.query(DailyLog).filter(
            DailyLog.user_id == user.id,
            DailyLog.log_date == data.log_date
        ).first()

        if existing:
            # Update
            update_data = data.dict(exclude_unset=True)
            for key, value in update_data.items():
                setattr(existing, key, value)
            existing.updated_at = datetime.utcnow()
            existing.is_complete = True
            existing.completed_at = datetime.utcnow()
            db.commit()
            db.refresh(existing)
            return jsonify({'daily_log': existing.to_dict()})
        else:
            # Create new
            log = DailyLog(user_id=user.id, **data.dict())
            log.is_complete = True
            log.completed_at = datetime.utcnow()
            db.add(log)
            db.commit()
            db.refresh(log)
            return jsonify({'daily_log': log.to_dict()}), 201
    finally:
        db.close()


@app.route('/api/tracking/symptoms', methods=['GET'])
@require_auth
def get_symptom_logs():
    """Get user's symptom logs."""
    user = get_current_user()
    limit = int(request.args.get('limit', 50))
    symptom_name = request.args.get('symptom')

    db = next(get_db())
    try:
        query = db.query(SymptomLog).filter(SymptomLog.user_id == user.id)
        if symptom_name:
            query = query.filter(SymptomLog.symptom_name.ilike(f'%{symptom_name}%'))
        logs = query.order_by(SymptomLog.occurred_at.desc()).limit(limit).all()
        return jsonify({'symptom_logs': [log.to_dict() for log in logs]})
    finally:
        db.close()


@app.route('/api/tracking/symptoms', methods=['POST'])
@require_auth
def create_symptom_log():
    """Create symptom log."""
    try:
        data = SymptomLogCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        log = SymptomLog(user_id=user.id, **data.dict())
        db.add(log)
        db.commit()
        db.refresh(log)
        return jsonify({'symptom_log': log.to_dict()}), 201
    finally:
        db.close()


@app.route('/api/tracking/adherence', methods=['GET'])
@require_auth
def get_adherence_logs():
    """Get user's adherence logs."""
    user = get_current_user()
    limit = int(request.args.get('limit', 50))
    item_type = request.args.get('item_type')

    db = next(get_db())
    try:
        query = db.query(AdherenceLog).filter(AdherenceLog.user_id == user.id)
        if item_type:
            query = query.filter(AdherenceLog.item_type == item_type)
        logs = query.order_by(AdherenceLog.scheduled_date.desc()).limit(limit).all()
        return jsonify({'adherence_logs': [log.to_dict() for log in logs]})
    finally:
        db.close()


@app.route('/api/tracking/adherence', methods=['POST'])
@require_auth
def create_adherence_log():
    """Create adherence log."""
    try:
        data = AdherenceLogCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        log = AdherenceLog(user_id=user.id, **data.dict())
        db.add(log)
        db.commit()
        db.refresh(log)
        return jsonify({'adherence_log': log.to_dict()}), 201
    finally:
        db.close()


# ============================================================
# AI CHAT ROUTES
# ============================================================
def _conversation_title(text: str) -> str:
    """Derive a sidebar title from the first message of a conversation.

    Truncated on a word boundary (never mid-word) so the sidebar reads like a
    sentence fragment rather than a chopped word. Whitespace is collapsed so a
    multi-line paste does not produce a multi-line sidebar entry.
    """
    collapsed = " ".join((text or "").split())
    if not collapsed:
        return "New conversation"
    if len(collapsed) <= 60:
        return collapsed
    cut = collapsed[:60].rsplit(" ", 1)[0]
    return (cut if len(cut) > 10 else collapsed[:60]) + "…"


@app.route('/api/ai/chat', methods=['POST'])
@require_auth
@safety_check_required
def ai_chat():
    """Main AI chat endpoint with streaming support."""
    try:
        data = ChatRequest(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())

    try:
        # Get or create conversation
        if data.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == data.conversation_id,
                Conversation.user_id == user.id
            ).first()
            if not conversation:
                return jsonify({'error': 'conversation_not_found'}), 404
        else:
            # Create new conversation. The title is stored server-side from the
            # very first message: without it the sidebar shows "Untitled
            # Conversation" after a reload, because the client-side title only
            # ever existed in that tab's memory.
            conversation = Conversation(
                user_id=user.id,
                title=_conversation_title(data.message),
                language=data.language,
                initial_context=data.context,
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)

        # Save user message
        user_message = Message(
            conversation_id=conversation.id,
            role='user',
            content=data.message,
            content_type='text',
        )
        db.add(user_message)
        # Count both sides of the exchange: the sidebar's "N messages" was
        # previously only counting replies, so a fresh chat showed "0 messages"
        # until the first answer landed.
        conversation.message_count = (conversation.message_count or 0) + 1
        conversation.last_message_at = datetime.utcnow()

        # Get health profile for context
        health_profile = db.query(HealthProfile).filter(HealthProfile.user_id == user.id).first()

        # Build context for LLM
        context_messages = build_llm_context(
            user=user,
            health_profile=health_profile,
            conversation=conversation,
            current_message=data.message,
            db=db,
        )

        # Get LLM service
        llm_service = get_llm_service()

        # Generate AI response
        if data.stream:
            return stream_ai_response(
                llm_service=llm_service,
                messages=context_messages,
                conversation=conversation,
                user=user,
                health_profile=health_profile,
                db=db,
                language=data.language,
                temperature=data.temperature,
            )
        else:
            try:
                response = llm_call(llm_service.chat(
                    messages=context_messages,
                    temperature=data.temperature or 0.7,
                ))
            except LLMUnavailable as exc:
                return llm_unavailable_response(exc)

            # Validate response with safety engine.  LLMResponse carries no
            # structured payload of its own, so structured_data is derived from
            # the content when the model answers with JSON.
            structured_data = _extract_structured(response.content)
            validated_response = validate_ai_response(
                {'content': response.content, 'structured_data': structured_data},
                user,
                health_profile,
            )

            # Save assistant message
            assistant_message = Message(
                conversation_id=conversation.id,
                role='assistant',
                content=validated_response.get('content', response.content),
                content_type='structured' if validated_response.get('structured_data') else 'text',
                structured_data=validated_response.get('structured_data'),
                tool_calls=response.tool_calls,
                tokens_used=response.usage.get('total_tokens') if response.usage else None,
                model=response.model,
            )
            db.add(assistant_message)

            # Update conversation
            conversation.message_count += 1
            conversation.last_message_at = datetime.utcnow()
            if response.usage:
                conversation.total_tokens += response.usage.get('total_tokens', 0)

            db.commit()

            return jsonify({
                'conversation_id': conversation.id,
                'message': assistant_message.to_dict(),
                'safety': validated_response.get('safety_alerts', []),
            })

    finally:
        db.close()


@app.route('/api/ai/suggestions', methods=['GET'])
@require_auth
def get_chat_suggestions():
    """Suggested prompts derived from this user's real state.

    Not a canned list: what appears depends on whether they have a draft, a
    finished assessment, or neither, so the chips change as their situation
    changes.  Sending one of these is an ordinary chat request — the answer
    still comes from the model, never from this endpoint.
    """
    user = get_current_user()
    db = next(get_db())
    try:
        draft = (db.query(Assessment)
                 .filter(Assessment.user_id == user.id,
                         Assessment.status == AssessmentStatus.DRAFT)
                 .order_by(Assessment.updated_at.desc()).first())
        latest = (db.query(Assessment)
                  .filter(Assessment.user_id == user.id,
                          Assessment.status == AssessmentStatus.COMPLETED)
                  .order_by(Assessment.completed_at.desc()).first())
        profile = db.query(HealthProfile).filter(
            HealthProfile.user_id == user.id).first()

        suggestions: List[dict] = []

        if draft:
            suggestions.append({
                "id": "resume_assessment",
                "text": "Continue my assessment where I left off",
                "group": "assessment",
            })
        if latest and latest.result:
            scores = latest.result.get("prakriti", {}).get("scores", {})
            dominant = latest.result.get("prakriti", {}).get("dominant")
            imbalance = latest.result.get("vikriti", {}).get("primary_imbalance")
            suggestions.append({
                "id": "explain_result",
                "text": "Explain my assessment result in simple words",
                "group": "assessment",
            })
            suggestions.append({
                "id": "compare",
                "text": "How is my current Vikriti different from my Prakriti?",
                "group": "assessment",
            })
            if dominant and scores:
                suggestions.append({
                    "id": "why_dominant",
                    "text": f"Why does {dominant} show up highest in my score?",
                    "group": "assessment",
                })
            if imbalance and imbalance != dominant:
                suggestions.append({
                    "id": "focus",
                    "text": f"What should I focus on first for my {imbalance} increase?",
                    "group": "assessment",
                })
        elif not draft:
            suggestions.append({
                "id": "start_assessment",
                "text": "How do I take the dosha assessment?",
                "group": "assessment",
            })
            suggestions.append({
                "id": "what_is_prakriti",
                "text": "What are Prakriti and Vikriti?",
                "group": "assessment",
            })

        # Always-available, ordinary wellness prompts.
        suggestions.extend([
            {"id": "sleep", "text": "How can I sleep better?", "group": "wellness"},
            {"id": "stress", "text": "I've been feeling stressed lately", "group": "wellness"},
            {"id": "eat", "text": "What should I eat today?", "group": "wellness"},
        ])

        return jsonify({
            "suggestions": suggestions[:7],
            "has_draft": bool(draft),
            "has_completed_assessment": bool(latest),
            "assessment_id": latest.id if latest else None,
            "profile_known": bool(profile and profile.prakriti_assessed_at),
        })
    finally:
        db.close()


def build_llm_context(
    user: User,
    health_profile: HealthProfile,
    conversation: Conversation,
    current_message: str,
    db,
) -> List:
    """Build context messages for LLM."""
    from backend.services.llm_service import LLMMessage

    # System prompt with user context
    system_prompt = build_system_prompt(user, health_profile)

    messages = [LLMMessage(role="system", content=system_prompt)]

    # Add conversation history (last 10 messages)
    recent_messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at.desc()).limit(10).all()

    for msg in reversed(recent_messages):
        messages.append(LLMMessage(role=msg.role, content=msg.content))

    # Add current message
    messages.append(LLMMessage(role="user", content=current_message))

    return messages


def _extract_structured(content: str):
    """Best-effort parse of a JSON object embedded in model output.

    Returns None when the content is ordinary prose so that callers never
    treat free text as structured data.
    """
    if not content:
        return None
    text = content.strip()
    if text.startswith("```"):
        text = text.split("```")[1] if "```" in text[3:] else text
        if text.startswith("json"):
            text = text[4:]
    if not text.startswith("{") and not text.startswith("["):
        start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
        if start < 0:
            return None
        text = text[start:]
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return None


def build_system_prompt(user: User, health_profile: HealthProfile) -> str:
    """Build the system prompt: voice, safety rules and assessment behaviour.

    Two things in here matter more than they look:

    * The old prompt asked the model for ``content`` / ``structured_data`` /
      ``safety_notes`` fields, so it printed those labels as prose and the JSON
      parser never matched.  There is no structured-output request any more.
    * The old prompt never said how to run an assessment, so the model opened a
      free-form interview, gave up after roughly six questions and handed back
      generic advice.  Constitution assessment now has an explicit home: the
      guided questionnaire, which scores answers with code.
    """
    prompt = f"""You are AyuCare AI, a friendly Ayurvedic wellness assistant.

WHO YOU ARE TALKING TO
- Name: {user.name}
- Role: {user.role.value}
"""

    agni = getattr(health_profile, "agni_type", None)
    koshtha = getattr(health_profile, "koshtha_type", None)
    if health_profile:
        prakriti_known = bool(health_profile.prakriti_assessed_at)
        vikriti_known = bool(health_profile.vikriti_assessed_at)
        lines = ["", "WHAT WE ALREADY KNOW ABOUT THEM"]
        lines.append(f"- Age: {health_profile.age or 'unknown'}")
        if health_profile.gender:
            lines.append(f"- Gender: {health_profile.gender}")
        if prakriti_known:
            lines.append(
                f"- Prakriti (lifelong constitution, from their questionnaire): "
                f"Vata {health_profile.prakriti_vata}%, Pitta {health_profile.prakriti_pitta}%, "
                f"Kapha {health_profile.prakriti_kapha}% — dominant {health_profile.prakriti_type}"
            )
        else:
            lines.append("- Prakriti: not assessed yet")
        if vikriti_known:
            lines.append(
                f"- Vikriti (current state, from their questionnaire): "
                f"Vata {health_profile.vikriti_vata}%, Pitta {health_profile.vikriti_pitta}%, "
                f"Kapha {health_profile.vikriti_kapha}% — "
                + (f"main increase: {health_profile.vikriti_type}"
                   if health_profile.vikriti_type != "none" else "no increase reported")
            )
        else:
            lines.append("- Vikriti: not assessed yet")
        if agni:
            lines.append(f"- Digestive fire (agni): {agni.value}")
        if koshtha:
            lines.append(f"- Bowel type (koshtha): {koshtha.value}")
        conditions = [c.name for c in user.conditions if c.status.value == "active"]
        allergies = [a.allergen for a in user.allergies]
        meds = [m.name for m in user.medications if m.is_ongoing]
        if conditions:
            lines.append(f"- Ongoing conditions: {', '.join(conditions)}")
        if allergies:
            lines.append(f"- Allergies: {', '.join(allergies)}")
        if meds:
            lines.append(f"- Current medicines: {', '.join(meds)}")
        prompt += "\n".join(lines) + "\n"

    prompt += """
HOW TO ANSWER (these override your defaults)
- Answer the question first, in the first sentence. Never repeat or reword the
  user's question back to them.
- Ordinary answers are 50-120 words. Use 3-5 short bullet points when listing
  helps; otherwise one short paragraph of 2-3 sentences.
- Plain everyday English. One short bold heading only if it genuinely helps.
  No big blocks of text, no bold on every line, no asterisk storms.
- One follow-up question per reply, max. Make it count.
- If you mentioned an Ayurvedic term, gloss it in a few words right there
  (for example "agni — your digestive fire").
- Only add a safety warning when the message actually needs one. Never paste a
  blanket disclaimer onto routine answers.
- Write in the language the user writes in (English, हिंदी, or मराठी).
- Never emit JSON, field names, code fences, scores you computed yourself, or
  any internal metadata. That is handled elsewhere.

WHEN THEY ASK ABOUT THEIR CONSTITUTION OR "AN ASSESSMENT"
- The guided questionnaire is the way to get Prakriti and Vikriti scores. It
  asks one question at a time with a progress bar, lets them go back and edit,
  and saves to their profile. Point them there: tell them to open Assessment
  (route /assessment) rather than starting your own interview in chat. An
  interview you improvise stops early and produces no score, which is worse
  than no interview at all.
- If they already have scores, use the numbers above and say plainly what they
  do and do not mean.
- These are traditional wellness estimates from their own answers. They are not
  a clinical diagnosis, not a validated medical test, and a dosha score can
  never confirm or rule out a disease.

SAFETY - NON-NEGOTIABLE
- Wellness information only: no diagnosis, no treatment plan, no dosing.
- Never tell them to start, stop or change a prescribed medicine. Full stop.
- Chest pain, trouble breathing, stroke signs, severe bleeding, confusion or
  suicidal thoughts: stop and tell them to get emergency care now.
- Do not explain away real symptoms with a dosha. If something is new, severe
  or getting worse, it needs a clinician regardless of their scores.
- Any disease-prediction style output on this platform is an unvalidated
  research model. Never present it as a diagnosis or as clinically validated.
- No herb or formulation suggestions without checking their medicines,
  allergies and conditions first; if you cannot check, say that instead.

WHEN YOU OFFER THE USER A SHORT SET OF CHOICES
End your reply with exactly one extra line, in this form and nothing else:
FOLLOW-UPS: option one | option two | option three
Use 2-4 short options. The app turns that line into tappable reply chips and
hides the line itself. Omit the line entirely when you are not offering choices
or asking them to pick between things.
"""
    return prompt


def stream_ai_response(
    llm_service,
    messages: List,
    conversation: Conversation,
    user: User,
    health_profile: HealthProfile,
    db,
    language: str,
    temperature: float,
):
    """Stream AI response as Server-Sent Events.

    The async generator is consumed on the shared LLM event loop and each
    chunk is handed to the synchronous WSGI generator through a queue, so the
    httpx client is never used from two different loops.
    """
    from flask import Response
    import queue as queue_mod

    chunk_queue: queue_mod.Queue = queue_mod.Queue(maxsize=64)
    _SENTINEL = object()

    async def _pump():
        """Consume the async stream on the shared loop and enqueue chunks."""
        try:
            async for chunk in llm_service.chat_stream(
                messages=messages,
                temperature=temperature or 0.7,
            ):
                await asyncio.to_thread(chunk_queue.put, ("chunk", chunk))
            await asyncio.to_thread(chunk_queue.put, ("done", None))
        except Exception as exc:  # surface transport/model errors to the client
            await asyncio.to_thread(chunk_queue.put, ("error", str(exc)))

    def generate():
        full_content = ""
        try:
            loop = _get_llm_loop()
            asyncio.run_coroutine_threadsafe(_pump(), loop)

            while True:
                kind, payload = chunk_queue.get()
                if kind == "chunk":
                    full_content += payload
                    yield f"data: {json.dumps({'content': payload, 'done': False})}\n\n"
                elif kind == "error":
                    logger.error(f"Streaming error: {payload}")
                    yield f"data: {json.dumps({'error': payload, 'done': True})}\n\n"
                    return
                else:
                    break

            # After streaming, validate and save
            validated = validate_ai_response(
                {'content': full_content},
                user,
                health_profile,
            )

            # Save assistant message
            assistant_message = Message(
                conversation_id=conversation.id,
                role='assistant',
                content=validated.get('content', full_content),
                content_type='text',
            )
            db.add(assistant_message)
            conversation.message_count += 1
            conversation.last_message_at = datetime.utcnow()
            db.commit()

            yield f"data: {json.dumps({'content': '', 'done': True, 'message_id': assistant_message.id, 'safety': validated.get('safety_alerts', [])})}\n\n"

        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield f"data: {json.dumps({'error': str(e), 'done': True})}\n\n"
        finally:
            # Never leave a producer blocked on a full queue.
            try:
                while True:
                    chunk_queue.get_nowait()
            except queue_mod.Empty:
                pass

    return Response(generate(), mimetype='text/event-stream')


@app.route('/api/ai/conversations', methods=['GET'])
@require_auth
def get_conversations():
    """Get user's conversations."""
    user = get_current_user()
    limit = int(request.args.get('limit', 20))
    status = request.args.get('status')

    db = next(get_db())
    try:
        query = db.query(Conversation).filter(Conversation.user_id == user.id)
        if status:
            query = query.filter(Conversation.status == status)
        conversations = query.order_by(Conversation.last_message_at.desc()).limit(limit).all()
        return jsonify({'conversations': [c.to_dict() for c in conversations]})
    finally:
        db.close()


@app.route('/api/ai/conversations', methods=['POST'])
@require_auth
def create_conversation():
    """Create new conversation."""
    try:
        data = ConversationCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        conversation = Conversation(
            user_id=user.id,
            title=data.title,
            language=data.language,
            initial_context=data.initial_context,
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        return jsonify({'conversation': conversation.to_dict()}), 201
    finally:
        db.close()


@app.route('/api/ai/conversations/<int:conversation_id>', methods=['GET'])
@require_auth
def get_conversation(conversation_id):
    """Get conversation with messages."""
    user = get_current_user()
    include_messages = request.args.get('messages', 'false').lower() == 'true'

    db = next(get_db())
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user.id
        ).first()
        if not conversation:
            return jsonify({'error': 'not_found'}), 404

        return jsonify({'conversation': conversation.to_dict(include_messages=include_messages)})
    finally:
        db.close()


def _owned_conversation(db, user, conversation_id):
    """Load a conversation only if it belongs to this user.

    A conversation belonging to someone else and a conversation that does not
    exist are deliberately indistinguishable (both return None -> 404), so an
    id cannot be used to probe for other people's data.
    """
    return db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == user.id,
    ).first()


@app.route('/api/ai/conversations/<int:conversation_id>', methods=['PATCH'])
@require_auth
def update_conversation(conversation_id):
    """Rename a conversation (or change its status).

    Ownership is enforced server-side; a title is stored trimmed and capped at
    500 chars so a paste cannot blow up the sidebar.
    """
    user = get_current_user()
    try:
        data = ConversationUpdate(**(request.get_json(silent=True) or {}))
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    payload = data.dict(exclude_unset=True)
    if not payload:
        return jsonify({'error': 'validation_error', 'message': 'Nothing to update.'}), 400

    db = next(get_db())
    try:
        conversation = _owned_conversation(db, user, conversation_id)
        if not conversation:
            return jsonify({'error': 'not_found', 'message': 'Conversation not found.'}), 404

        if 'title' in payload:
            title = (payload['title'] or '').strip()
            if not title:
                return jsonify({'error': 'validation_error', 'message': 'Title cannot be empty.'}), 400
            conversation.title = title[:500]
        if 'status' in payload and payload['status'] is not None:
            # Normalise to the raw string first: str-enums stringify as
            # "ConversationStatus.ACTIVE", which the model enum cannot parse.
            status_value = payload['status']
            conversation.status = ConversationStatus(getattr(status_value, 'value', status_value))

        db.commit()
        db.refresh(conversation)
        return jsonify({'conversation': conversation.to_dict()})
    finally:
        db.close()


@app.route('/api/ai/conversations/<int:conversation_id>', methods=['DELETE'])
@require_auth
def delete_conversation(conversation_id):
    """Permanently delete a conversation and its messages."""
    user = get_current_user()
    db = next(get_db())
    try:
        conversation = _owned_conversation(db, user, conversation_id)
        if not conversation:
            return jsonify({'error': 'not_found', 'message': 'Conversation not found.'}), 404

        # Messages are deleted by the relationship cascade (all, delete-orphan).
        db.delete(conversation)
        db.commit()
        return jsonify({'deleted': True, 'id': conversation_id})
    finally:
        db.close()


@app.route('/api/ai/conversations/<int:conversation_id>/messages', methods=['DELETE'])
@require_auth
def clear_conversation_messages(conversation_id):
    """Remove every message in a conversation, keeping the conversation itself."""
    user = get_current_user()
    db = next(get_db())
    try:
        conversation = _owned_conversation(db, user, conversation_id)
        if not conversation:
            return jsonify({'error': 'not_found', 'message': 'Conversation not found.'}), 404

        db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).delete(synchronize_session=False)
        conversation.message_count = 0
        conversation.total_tokens = 0
        conversation.last_message_at = datetime.utcnow()
        db.commit()
        db.refresh(conversation)
        return jsonify({'conversation': conversation.to_dict()})
    finally:
        db.close()


# ============================================================
# SYMPTOM EXTRACTION & FOLLOW-UP
# ============================================================
@app.route('/api/ai/symptoms/extract', methods=['POST'])
@require_auth
@safety_check_required
def extract_symptoms():
    """Extract symptoms from natural language text."""
    try:
        data = SymptomExtractionRequest(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())

    try:
        health_profile = db.query(HealthProfile).filter(HealthProfile.user_id == user.id).first()

        # Use LLM to extract symptoms
        llm_service = get_llm_service()

        # Build extraction prompt
        extraction_prompt = f"""Extract symptoms from the following text. Return JSON with:
- symptoms: array of {{name, severity, duration, location, triggers, associated_symptoms}}
- duration: {{value, unit}} if mentioned
- severity: overall severity if mentioned
- negation_detected: boolean
- confidence: 0-1

Text: "{data.text}"
Language: {data.language}
"""

        from backend.services.llm_service import LLMMessage
        messages = [
            LLMMessage(role="system", content="You are a medical symptom extraction specialist. Return only valid JSON."),
            LLMMessage(role="user", content=extraction_prompt),
        ]

        try:
            response = llm_call(llm_service.chat(messages=messages, temperature=0.3))
        except LLMUnavailable as exc:
            return llm_unavailable_response(exc)

        # Tolerant parse: the model sometimes wraps JSON in markdown fences or
        # adds a sentence of prose, which a bare json.loads would reject.
        result = _extract_structured(response.content)
        if not isinstance(result, dict):
            result = {
                "symptoms": [],
                "duration": None,
                "severity": None,
                "negation_detected": False,
                "confidence": 0.5,
            }

        return jsonify({
            'success': True,
            'extraction': result,
            'language': data.language,
        })

    finally:
        db.close()


@app.route('/api/ai/followup/generate', methods=['POST'])
@require_auth
def generate_followup():
    """Generate follow-up questions based on extracted symptoms."""
    try:
        data = FollowupGenerationRequest(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    user = get_current_user()
    db = next(get_db())

    try:
        health_profile = db.query(HealthProfile).filter(HealthProfile.user_id == user.id).first()

        llm_service = get_llm_service()

        followup_prompt = f"""Generate {data.max_questions} follow-up questions to better understand the user's symptoms.
Consider their Ayurvedic profile and the symptoms already extracted.

User Profile:
- Prakriti: {health_profile.prakriti_type if health_profile else 'Unknown'}
- Vikriti: {health_profile.vikriti_type if health_profile else 'Unknown'}
- Age: {health_profile.age if health_profile else 'Unknown'}
- Gender: {health_profile.gender if health_profile else 'Unknown'}
- Conditions: {[c.name for c in user.conditions if c.status.value == 'active']}

Extracted Symptoms:
{json.dumps(data.extracted_symptoms, indent=2)}

Return JSON with:
- questions: array of {{question, rationale, category}}
- rationale: overall reasoning
"""

        from backend.services.llm_service import LLMMessage
        messages = [
            LLMMessage(role="system", content="You are an Ayurvedic practitioner generating follow-up questions. Return only valid JSON."),
            LLMMessage(role="user", content=followup_prompt),
        ]

        try:
            response = llm_call(llm_service.chat(messages=messages, temperature=0.5))
        except LLMUnavailable as exc:
            return llm_unavailable_response(exc)

        # NOTE: no local `import json` here -- a local import anywhere in this
        # function would shadow the module-level `json` and make the earlier
        # `json.dumps(...)` in the prompt raise UnboundLocalError.
        result = _extract_structured(response.content)
        if not isinstance(result, dict) or "questions" not in result:
            result = {"questions": [], "rationale": "Failed to generate questions"}

        return jsonify({
            'success': True,
            'followup': result,
            'language': data.language,
        })

    finally:
        db.close()


# ============================================================
# RECOMMENDATIONS ROUTES
# ============================================================
@app.route('/api/recommendations', methods=['GET'])
@require_auth
def get_recommendations():
    """Get user's recommendations.

    Defaults to ``status=active`` so a superseded plan from an earlier
    assessment cannot be read alongside its replacement; pass ``status=all``
    for the full history.
    """
    user = get_current_user()
    status = request.args.get('status', 'active')
    rec_type = request.args.get('type')
    limit = int(request.args.get('limit', 50))

    db = next(get_db())
    try:
        query = db.query(Recommendation).filter(Recommendation.user_id == user.id)
        if status and status != 'all':
            query = query.filter(Recommendation.status == status)
        if rec_type:
            query = query.filter(Recommendation.type == rec_type)
        recommendations = query.order_by(Recommendation.created_at.desc()).limit(limit).all()
        # Stable sort: safety-critical rows first, original recency preserved
        # within each priority band.
        rank = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        recommendations.sort(key=lambda r: rank.get(getattr(r.priority, 'value', r.priority), 9))
        return jsonify({'recommendations': [r.to_dict() for r in recommendations]})
    finally:
        db.close()


@app.route('/api/recommendations/<int:recommendation_id>/feedback', methods=['POST'])
@require_auth
def create_recommendation_feedback(recommendation_id):
    """Submit feedback on recommendation."""
    try:
        data = RecommendationFeedbackCreate(**request.get_json())
    except Exception as e:
        return jsonify({'error': 'validation_error', 'message': str(e)}), 400

    if data.recommendation_id != recommendation_id:
        return jsonify({'error': 'id_mismatch'}), 400

    user = get_current_user()
    db = next(get_db())
    try:
        # Verify recommendation belongs to user
        recommendation = db.query(Recommendation).filter(
            Recommendation.id == recommendation_id,
            Recommendation.user_id == user.id
        ).first()
        if not recommendation:
            return jsonify({'error': 'not_found'}), 404

        feedback = RecommendationFeedback(
            recommendation_id=recommendation_id,
            user_id=user.id,
            **data.dict(),
        )
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        return jsonify({'feedback': feedback.to_dict()}), 201
    finally:
        db.close()


# ============================================================
# WELLNESS DATA ROUTES
# ============================================================
@app.route('/api/wellness/formulations', methods=['GET'])
@optional_auth
def get_formulations():
    """Get classical formulations."""
    # In production, query from database
    formulations = [
        {
            'id': 'avipattikar_churna',
            'name': 'Avipattikar Churna',
            'sanskrit': 'अविपत्तिकर चूर्ण',
            'type': 'churna',
            'source_text': 'Ashtanga Hridaya',
            'indications': ['Amlapitta', 'GERD', 'Hyperacidity', 'Heartburn'],
            'dosage': '3-6 g with warm water before meals',
            'anupana': ['Warm water', 'Honey'],
            'contraindications': ['Diarrhea', 'Ulcerative colitis', 'Severe Vata'],
            'evidence_grade': 'B',
        },
        {
            'id': 'triphala_churna',
            'name': 'Triphala Churna',
            'sanskrit': 'त्रिफला चूर्ण',
            'type': 'churna',
            'source_text': 'Charaka Samhita',
            'indications': ['Constipation', 'Detoxification', 'Eye disorders', 'Rasayana'],
            'dosage': '3-6 g at bedtime with warm water',
            'anupana': ['Warm water', 'Honey', 'Ghee'],
            'contraindications': ['Pregnancy (high dose)', 'Diarrhea', 'Severe Vata'],
            'evidence_grade': 'A',
        },
        # ... more formulations
    ]

    category = request.args.get('category')
    if category:
        formulations = [f for f in formulations if category.lower() in str(f.get('indications', [])).lower()]

    return jsonify({'formulations': formulations})


@app.route('/api/wellness/herbs', methods=['GET'])
@optional_auth
def get_herbs():
    """Get herb database."""
    herbs = [
        {
            'id': 'ashwagandha',
            'name': 'Ashwagandha',
            'sanskrit': 'अश्वगन्धा',
            'latin': 'Withania somnifera',
            'rasa': ['tikta', 'kashaya', 'madhura'],
            'virya': 'ushna',
            'vipaka': 'madhura',
            'dosha_effect': {'vata': 'decreases', 'pitta': 'increases', 'kapha': 'decreases'},
            'indications': ['Stress', 'Anxiety', 'Fatigue', 'Insomnia', 'Vata disorders'],
            'contraindications': ['Pregnancy', 'Hyperthyroidism', 'Autoimmune'],
            'safety_class': 'A',
            'evidence_grade': 'B',
        },
        # ... more herbs
    ]

    search = request.args.get('search')
    if search:
        herbs = [h for h in herbs if search.lower() in h['name'].lower() or search.lower() in h['sanskrit'].lower()]

    return jsonify({'herbs': herbs})


@app.route('/api/wellness/dosha/questions', methods=['GET'])
@optional_auth
def get_dosha_questions():
    """Get dosha assessment questions.

    Thin alias over the same question bank used by /api/assessment/questions,
    kept so older clients that already call this path keep working instead of
    receiving a second, divergent copy of the questionnaire.
    """
    return jsonify(get_question_bank())


# ============================================================
# LEGACY ROUTES (Backward Compatibility)
# ============================================================
@app.route('/api/symptoms/recognize', methods=['POST'])
def api_recognize_symptoms():
    """Legacy symptom recognition."""
    from main import recognize_symptoms_api  # Import from original main.py logic
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'error': 'Missing text field'}), 400
    result = recognize_symptoms_api(data['text'])
    return jsonify(result)


@app.route('/api/predict', methods=['POST'])
def api_predict():
    """Legacy disease prediction."""
    from main import get_predicted_value, helper
    data = request.get_json()
    if not data or 'symptoms' not in data:
        return jsonify({'error': 'Missing symptoms field'}), 400

    symptoms = data['symptoms']
    if isinstance(symptoms, str):
        symptoms = [s.strip() for s in symptoms.split(',')]

    result = get_predicted_value(symptoms)
    if result:
        dis_des, prec, med, die, wrkout, ayu = helper(result['disease'])
        return jsonify({
            'success': True,
            'diagnosis': {
                'disease': result['disease'],
                'confidence': result['confidence'],
                'description': dis_des,
                'precautions': [i for i in prec[0]] if prec else [],
                'medications': med,
                'diet': die,
                'workout': wrkout.tolist() if hasattr(wrkout, 'tolist') else list(wrkout),
                'ayurvedic': ayu
            }
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Unable to predict disease from given symptoms'
        }), 400


# ============================================================
# REACT APP SERVING
# ============================================================
def _spa_index_or_api_notice():
    """Serve the React build when it exists, otherwise describe the API.

    ``frontend/dist`` is gitignored, so a backend-only deploy (Render without
    a frontend build step) has no ``index.html``. Calling
    ``send_from_directory`` anyway raised ``NotFound``, which surfaced Flask's
    bare "404 Not Found" HTML page at the site root even though the API was
    healthy. Instead answer with a small JSON notice saying the SPA is served
    elsewhere, so a bare backend URL is informative rather than a 404.
    """
    if (FRONTEND_DIST / "index.html").is_file():
        return send_from_directory(str(FRONTEND_DIST), "index.html")

    notice = {
        "service": "AyuCare AI API",
        "status": "running",
        "message": (
            "The React build (frontend/dist) is not present on this server, "
            "so there is no site to serve here. This process is serving the "
            "API only."
        ),
        "endpoints": {"health": "/api/health"},
    }
    frontend_url = os.getenv("FRONTEND_URL", "").strip()
    if frontend_url:
        notice["frontend"] = frontend_url
    return jsonify(notice), 200


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_react(path):
    """Serve React app for all non-API routes."""
    if path.startswith('api/'):
        return jsonify({'error': 'not_found', 'message': 'Endpoint not found'}), 404

    # safe_join rejects traversal before the file-existence check.
    candidate = safe_join(str(FRONTEND_DIST), path) if path else None
    if candidate and os.path.isfile(candidate):
        return send_from_directory(str(FRONTEND_DIST), path)

    return _spa_index_or_api_notice()


# ============================================================
# ERROR HANDLERS
# ============================================================
@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'not_found', 'message': 'Endpoint not found'}), 404
    return _spa_index_or_api_notice()


@app.errorhandler(400)
def bad_request(e):
    # Flask raises 400 itself for malformed JSON bodies — answer with JSON
    # (not an HTML error page) so API clients can parse the message.
    description = getattr(e, 'description', None) or 'Bad request'
    return jsonify({'error': 'bad_request', 'message': description}), 400


@app.errorhandler(405)
def method_not_allowed(e):
    if request.path.startswith('/api/'):
        return jsonify({
            'error': 'method_not_allowed',
            'message': 'Method not allowed for this endpoint',
        }), 405
    return jsonify({'error': 'method_not_allowed', 'message': 'Method not allowed'}), 405


@app.errorhandler(500)
def internal_error(e):
    logger.error(f"Internal server error: {e}")
    return jsonify({'error': 'internal_error', 'message': 'An unexpected error occurred'}), 500


# ============================================================
# MAIN
# ============================================================
if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    app.run(debug=debug, host='0.0.0.0', port=port)