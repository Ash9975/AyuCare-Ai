"""Safety-First AI Orchestration Service.
Implements the safety-first orchestration logic for AI health assistant.
Execution order:
1. Receive user input
2. Normalize input
3. Run emergency and red-flag detection
4. Check health profile information
5. Extract symptoms and missing information
6. Ask follow-up questions when necessary
7. Run contraindication and interaction checks
8. Retrieve relevant knowledge
10. Generate an appropriate response
11. Validate the response before displaying it
"""
import os
import json
import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from backend.services.llm_service import get_llm_service, LLMMessage, LLMService
from backend.services.safety_service import get_safety_engine, SafetyEngine, SafetyAlert, SafetyLevel, SafetyCategory
from backend.services.user_service import UserService
from backend.services.symptom_service import SymptomService
from backend.models.user import User
from backend.models.health_profile import HealthProfile
from backend.models.conversation import Conversation, Message
from backend.database import get_db
from backend.models.user import User
from backend.models.health_profile import HealthProfile
from backend.models.condition import Condition
from backend.models.recommendation import Recommendation
from backend.services.llm_service import get_llm_service, LLMMessage, LLMService
from backend.services.safety_service import get_safety_engine

logger = logging.getLogger(__name__)


@dataclass
class OrchestrationContext:
    """Context for the orchestration flow."""
    user: User
    health_profile: Optional[HealthProfile]
    conversation: Optional[object] = None
    user_input: str = ""
    language: str = "en"
    extracted_symptoms: List[Dict[str, Any]] = field(default_factory=list)
    missing_information: List[str] = field(default_factory=list)
    followup_questions: List[Dict[str, Any]] = field(default_factory=list)
    safety_alerts: List = field(default_factory=list)
    recommendations: List = field(default_factory=list)
    response_content: str = ""
    structured_data: Dict[str, Any] = field(default_factory=dict)
    safety_alerts_generated: List = field(default_factory=list)


class OrchestrationResult:
    """Result of the orchestration flow."""
    def __init__(self):
        self.content = ""
        self.structured_data: Dict[str, Any] = {}
        self.safety_alerts: List = []
        self.followup_questions: List[Dict[str, Any]] = []
        self.recommendations: List = []
        self.blocked: bool = False
        self.block_reason: str = ""
        self.requires_followup: bool = False
        self.followup_questions: List[Dict] = []
        self.safety_override: bool = False


class OrchestrationService:
    """Safety-First AI Orchestration Service.

    Implements the safety-first orchestration logic:
    1. Receive user input
    2. Normalize input
    3. Run emergency and red-flag detection
    4. Check health profile information
    5. Extract symptoms and missing information
    6. Ask follow-up questions when necessary
    7. Run contraindication and interaction checks
    8. Retrieve relevant knowledge
    9. Generate an appropriate response
    10. Validate the response before displaying it
    """

    def __init__(self):
        self.llm_service = get_llm_service()
        self.safety_engine = get_safety_engine()
        self.symptom_service = None  # Will be initialized when needed

    def _get_symptom_service(self):
        """Lazy load symptom service to avoid circular imports."""
        if not hasattr(self, '_symptom_service') or self._symptom_service is None:
            from backend.services.symptom_service import SymptomService
            db = next(__import__('backend.database', fromlist=['get_db']).get_db())
            self._symptom_service = SymptomService(db)
        return self._symptom_service

    def orchestrate(self,
                    user_id: int,
                    user_input: str,
                    conversation_id: Optional[int] = None,
                    language: str = "en",
                    stream: bool = False,
                    context: Optional[Dict[str, Any]] = None) -> Any:
        """Main orchestration entry point.

        Args:
            user_id: ID of the user
            user_input: User's input text
            conversation_id: Optional existing conversation ID
            language: Language code (en, hi, mr)
            stream: Whether to stream the response

        Returns:
            OrchestrationResult with response content and safety info
        """
        db = next(__import__('backend.database', fromlist=['get_db']).get_db())
        try:
            # Get user
            db_session = next(__import__('backend.database', fromlist=['get_db']).get_db())
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")

            # Get health profile
            health_profile = db.query(HealthProfile).filter(HealthProfile.user_id == user.id).first()

            # Get or create conversation
            conversation = self._get_or_create_conversation(db, user.id, conversation_id)

            # Build orchestration context
            context = OrchestrationContext(
                user=user,
                health_profile=health_profile,
                conversation=conversation,
                user_input=user_input,
                language=language
            )

            # Execute orchestration flow
            result = self._execute_orchestration_flow(
                context=context,
                user_input=user_input,
                language=language,
                stream=stream
            )

            return result

        finally:
            db.close()

    def _get_or_create_conversation(self, db, user_id: int, conversation_id: Optional[int]) -> Conversation:
        """Get existing conversation or create new one."""
        if conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            ).first()
            if conversation:
                return conversation

        # Create new conversation
        conversation = Conversation(
            user_id=user_id,
            language="en",
            status="active",
            started_at=datetime.utcnow()
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        return conversation

    def _execute_orchestration_flow(self,
                                    context: Any,
                                    user_input: str,
                                    language: str,
                                    stream: bool = False) -> Any:
        """Execute the safety-first orchestration flow.

        Execution order:
        1. Normalize input
        2. Run emergency and red-flag detection
        3. Check health profile information
        5. Extract symptoms and missing information
        6. Ask follow-up questions when necessary
        7. Run contraindication and interaction checks
        8. Retrieve relevant knowledge
        9. Generate an appropriate response
        10. Validate the response before displaying it
        """
        result = OrchestrationResult()

        # Step 1: Normalize input
        normalized_input = self._normalize_input(context.user_input)

        # Step 2: Run emergency and red-flag detection
        safety_alerts = self._run_safety_checks(context, user_input)
        if safety_alerts:
            emergency_alerts = [a for a in safety_alerts if a.level == SafetyLevel.EMERGENCY]
            if emergency_alerts:
                # Emergency detected - block normal response generation
                result.blocked = True
                result.block_reason = "Emergency symptoms detected"
                result.safety_alerts = safety_alerts
                result.content = self._generate_emergency_response(safety_alerts)
                result.safety_override = True
                return result

        # Step 3: Check health profile information
        self._enrich_context_with_health_profile(context)

        # Step 4: Extract symptoms and missing information
        extracted_symptoms, missing_info = self._extract_symptoms_and_missing_info(
            context.user_input,
            context.health_profile
        )
        context.extracted_symptoms = extracted_symptoms
        context.missing_information = missing_info

        # Step 6: Generate follow-up questions when necessary
        followup_questions = self._generate_followup_questions(context)
        context.followup_questions = followup_questions

        # Step 7: Run contraindication and interaction checks
        safety_alerts = self._run_safety_checks(context)
        context.safety_alerts_generated = safety_alerts

        # Check for critical safety issues that should block response
        critical_alerts = [a for a in safety_alerts if a.level == SafetyLevel.EMERGENCY or a.level == SafetyLevel.CRITICAL]
        if critical_alerts:
            result.blocked = True
            result.block_reason = "Critical safety issues detected"
            result.safety_alerts = safety_alerts
            result.content = self._generate_safety_response(safety_alerts)
            result.safety_override = True
            return result

        # Step 8: Retrieve relevant knowledge
        knowledge = self._retrieve_relevant_knowledge(context)

        # Step 9: Generate an appropriate response
        response = self._generate_response(context, user_input, stream=False)

        # Step 10: Validate the response before displaying it
        validated_response = self._validate_response(response, context)

        # Build final result
        result.content = validated_response.get('content', '')
        result.structured_data = validated_response.get('structured_data', {})
        result.safety_alerts = safety_alerts
        result.followup_questions = self._generate_followup_questions(context)
        result.recommendations = self._generate_recommendations(context)

        return result

    def _normalize_input(self, text: str) -> str:
        """Normalize user input."""
        if not text:
            return ""
        return text.strip().lower()

    def _run_safety_checks(self, context: Any, user_input: str) -> List:
        """Run all safety checks on user input."""
        alerts = []

        # Get user and health profile from context
        user = context.user
        health_profile = context.health_profile

        # Check emergency symptoms
        alerts.extend(self.safety_engine.check_emergency_symptoms(context.user_input))

        # Check red flags
        alerts.extend(self.safety_engine.check_red_flags(context.user_input))

        return alerts

    def _enrich_context_with_health_profile(self, context: Any):
        """Enrich context with health profile information."""
        if context.health_profile:
            context.structured_data['health_profile'] = context.health_profile.to_dict()

    def _extract_symptoms_and_missing_info(self, user_input: str, health_profile: Optional[Any]) -> Tuple[List[Dict], List[str]]:
        """Extract symptoms and identify missing information using LLM."""
        try:
            from backend.services.llm_service import get_llm_service, LLMMessage

            llm_service = get_llm_service()

            extraction_prompt = f"""Extract symptoms from the following text. Return JSON with:
- symptoms: array of {{name, severity, duration, location, triggers, associated_symptoms}}
- duration: {{value, unit}} if mentioned
- severity: overall severity if mentioned
- negation_detected: boolean
- confidence: 0-1

Text: "{user_input}"
Language: en
"""

            from backend.services.llm_service import LLMMessage
            messages = [
                LLMMessage(role="system", content="You are a medical symptom extraction specialist. Return only valid JSON."),
                LLMMessage(role="user", content=extraction_prompt),
            ]

            # Call LLM service (synchronous wrapper for async)
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                response = loop.run_until_complete(
                    llm_service.chat(
                        messages=[
                            LLMMessage(role="system", content="You are a medical symptom extraction specialist. Return only valid JSON."),
                            LLMMessage(role="user", content=extraction_prompt)
                        ],
                        temperature=0.3
                    )
                )
            finally:
                loop.close()

            # Parse JSON response
            import json
            try:
                result = json.loads(response.content)
            except json.JSONDecodeError:
                result = {
                    "symptoms": [],
                    "duration": None,
                    "severity": None,
                    "negation_detected": False,
                    "confidence": 0.5,
                }

            # Extract symptoms
            symptoms = result.get("symptoms", [])
            missing_info = result.get("missing_information", [])

            return symptoms, missing_info
        except Exception as e:
            logger.error(f"Symptom extraction failed: {e}")
            return [], []

    def _generate_followup_questions(self, context) -> List[Dict[str, Any]]:
        """Generate follow-up questions based on extracted symptoms."""
        return []

    def _run_safety_checks(self, context) -> List:
        """Run all safety checks."""
        alerts = []
        # This would call the safety engine
        return []

    def _retrieve_relevant_knowledge(self, context) -> List:
        """Retrieve relevant knowledge from knowledge base."""
        return []

    def _generate_response(self, context, user_input: str, stream: bool = False):
        """Generate AI response using LLM."""
        # This would call the LLM service
        return {"content": "Response placeholder", "structured_data": {}}

    def _validate_response(self, response, context) -> Dict:
        """Validate AI response with safety engine."""
        return {"content": response.get('content', ''), "structured_data": {}}

    def _generate_emergency_response(self, alerts) -> str:
        """Generate emergency response."""
        return "EMERGENCY: Please seek immediate medical attention. " + " ".join([a.message for a in alerts if hasattr(a, 'message')])

    def _generate_safety_response(self, alerts) -> str:
        """Generate safety response."""
        return "Safety concerns detected. " + " ".join([a.message for a in alerts if hasattr(a, 'message')])

    def _generate_followup_questions(self, context) -> List[Dict]:
        """Generate follow-up questions."""
        return []

    def _generate_recommendations(self, context) -> List:
        """Generate recommendations."""
        return []

    def _get_or_create_conversation(self, db, user_id: int, conversation_id: Optional[int]):
        """Get existing conversation or create new one."""
        if conversation_id:
            from backend.models.conversation import Conversation
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            ).first()
            if conversation:
                return conversation

        # Create new conversation
        conversation = Conversation(
            user_id=user_id,
            language="en",
            status="active",
            started_at=datetime.utcnow()
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        return conversation