"""Schema package exports."""
from backend.schemas.auth import (
    UserRegister,
    UserLogin,
    TokenResponse,
    TokenRefresh,
    PasswordResetRequest,
    PasswordResetConfirm,
    EmailVerification,
)
from backend.schemas.user import (
    UserResponse,
    UserUpdate,
    HealthProfileCreate,
    HealthProfileUpdate,
    HealthProfileResponse,
)
from backend.schemas.condition import (
    ConditionCreate,
    ConditionUpdate,
    ConditionResponse,
)
from backend.schemas.allergy import (
    AllergyCreate,
    AllergyUpdate,
    AllergyResponse,
)
from backend.schemas.medication import (
    MedicationCreate,
    MedicationUpdate,
    MedicationResponse,
)
from backend.schemas.preference import (
    PreferenceUpdate,
    PreferenceResponse,
)
from backend.schemas.consent import (
    ConsentCreate,
    ConsentUpdate,
    ConsentResponse,
)
from backend.schemas.tracking import (
    DailyLogCreate,
    DailyLogUpdate,
    DailyLogResponse,
    SymptomLogCreate,
    SymptomLogUpdate,
    SymptomLogResponse,
    AdherenceLogCreate,
    AdherenceLogUpdate,
    AdherenceLogResponse,
)
from backend.schemas.chat import (
    ConversationCreate,
    ConversationResponse,
    MessageCreate,
    MessageResponse,
    ChatRequest,
    ChatResponse,
)
from backend.schemas.recommendation import (
    RecommendationResponse,
    RecommendationFeedbackCreate,
    RecommendationFeedbackResponse,
)

__all__ = [
    # Auth
    "UserRegister",
    "UserLogin",
    "TokenResponse",
    "TokenRefresh",
    "PasswordResetRequest",
    "PasswordResetConfirm",
    "EmailVerification",
    # User
    "UserResponse",
    "UserUpdate",
    "HealthProfileCreate",
    "HealthProfileUpdate",
    "HealthProfileResponse",
    # Condition
    "ConditionCreate",
    "ConditionUpdate",
    "ConditionResponse",
    # Allergy
    "AllergyCreate",
    "AllergyUpdate",
    "AllergyResponse",
    # Medication
    "MedicationCreate",
    "MedicationUpdate",
    "MedicationResponse",
    # Preference
    "PreferenceUpdate",
    "PreferenceResponse",
    # Consent
    "ConsentCreate",
    "ConsentUpdate",
    "ConsentResponse",
    # Tracking
    "DailyLogCreate",
    "DailyLogUpdate",
    "DailyLogResponse",
    "SymptomLogCreate",
    "SymptomLogUpdate",
    "SymptomLogResponse",
    "AdherenceLogCreate",
    "AdherenceLogUpdate",
    "AdherenceLogResponse",
    # Chat
    "ConversationCreate",
    "ConversationResponse",
    "MessageCreate",
    "MessageResponse",
    "ChatRequest",
    "ChatResponse",
    # Recommendation
    "RecommendationResponse",
    "RecommendationFeedbackCreate",
    "RecommendationFeedbackResponse",
]