"""Chat and conversation schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class ConversationStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    COMPLETED = "completed"
    ESCALATED = "escalated"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class ConversationCreate(BaseModel):
    """Create conversation request."""
    title: Optional[str] = Field(None, max_length=500)
    language: str = Field(default="en", pattern="^(en|hi|mr)$")
    initial_context: Optional[Dict[str, Any]] = None


class ConversationUpdate(BaseModel):
    """Update conversation request (rename / status change).

    All fields optional: the API only applies the keys that were sent, so a
    rename never wipes a title it was not asked to touch.
    """
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    status: Optional[ConversationStatus] = None


class ConversationResponse(BaseModel):
    """Conversation response."""
    id: int
    user_id: int
    title: Optional[str]
    status: ConversationStatus
    language: str
    ai_model: Optional[str]
    summary: Optional[str]
    key_topics: Optional[List[str]]
    extracted_symptoms: Optional[List[str]]
    safety_flags: Optional[List[Dict[str, Any]]]
    message_count: int
    total_tokens: int
    total_cost_usd: float
    started_at: datetime
    ended_at: Optional[datetime]
    last_message_at: datetime
    source: str
    tags: Optional[List[str]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    """Create message request."""
    role: MessageRole
    content: str = Field(..., min_length=1)
    content_type: str = Field(default="text", pattern="^(text|structured|tool_call|tool_result)$")
    structured_data: Optional[Dict[str, Any]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None


class MessageResponse(BaseModel):
    """Message response."""
    id: int
    conversation_id: int
    role: MessageRole
    content: str
    content_type: str
    structured_data: Optional[Dict[str, Any]]
    tool_calls: Optional[List[Dict[str, Any]]]
    tool_call_id: Optional[str]
    tokens_used: Optional[int]
    cost_usd: Optional[float]
    model: Optional[str]
    temperature: Optional[float]
    finish_reason: Optional[str]
    safety_checked: bool
    safety_flags: Optional[List[Dict[str, Any]]]
    blocked: bool
    block_reason: Optional[str]
    user_feedback: Optional[int]
    feedback_comment: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    """Chat request - main endpoint for AI conversation."""
    conversation_id: Optional[int] = None
    message: str = Field(..., min_length=1, max_length=10000)
    language: str = Field(default="en", pattern="^(en|hi|mr)$")
    stream: bool = Field(default=True, description="Stream response")
    temperature: Optional[float] = Field(None, ge=0, le=2)
    context: Optional[Dict[str, Any]] = None  # Additional context (symptoms, profile, etc.)


class ChatResponse(BaseModel):
    """Chat response - can be streaming or complete."""
    conversation_id: int
    message_id: int
    role: MessageRole
    content: str
    content_type: str
    structured_data: Optional[Dict[str, Any]]
    safety_checked: bool
    safety_flags: Optional[List[Dict[str, Any]]]
    blocked: bool
    block_reason: Optional[str]
    tokens_used: Optional[int]
    cost_usd: Optional[float]
    finish_reason: Optional[str]
    is_complete: bool = Field(default=True, description="False for streaming chunks")

    class Config:
        from_attributes = True


class SymptomExtractionRequest(BaseModel):
    """Request to extract symptoms from text."""
    text: str = Field(..., min_length=1, max_length=10000)
    language: str = Field(default="en", pattern="^(en|hi|mr)$")
    user_id: Optional[int] = None  # For personalization


class SymptomExtractionResponse(BaseModel):
    """Symptom extraction response."""
    symptoms: List[Dict[str, Any]] = Field(default_factory=list)
    duration: Optional[Dict[str, Any]] = None
    severity: Optional[Dict[str, Any]] = None
    negation_detected: bool = False
    confidence: float = Field(default=1.0, ge=0, le=1)
    language: str


class FollowupGenerationRequest(BaseModel):
    """Request to generate follow-up questions."""
    conversation_id: int
    extracted_symptoms: List[Dict[str, Any]]
    user_profile: Optional[Dict[str, Any]] = None
    max_questions: int = Field(default=5, ge=1, le=10)
    language: str = Field(default="en", pattern="^(en|hi|mr)$")


class FollowupGenerationResponse(BaseModel):
    """Follow-up questions response."""
    questions: List[Dict[str, Any]] = Field(default_factory=list)
    rationale: Optional[str] = None