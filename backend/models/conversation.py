"""Conversation and message models for AI chat."""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Text, Enum, Index, Boolean, JSON, Float
)
from sqlalchemy.orm import relationship
from backend.database import Base


class ConversationStatus(str, enum.Enum):
    """Conversation status."""
    ACTIVE = "active"
    ARCHIVED = "archived"
    COMPLETED = "completed"
    ESCALATED = "escalated"


class MessageRole(str, enum.Enum):
    """Message role in conversation."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class Conversation(Base):
    """AI conversation session."""
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Conversation metadata
    title = Column(String(500), nullable=True)
    status = Column(Enum(ConversationStatus), default=ConversationStatus.ACTIVE, nullable=False, index=True)

    # Context
    initial_context = Column(JSON, nullable=True)  # Initial symptoms, profile snapshot
    language = Column(String(10), default="en", nullable=False)
    ai_model = Column(String(100), nullable=True)  # Model used
    ai_temperature = Column(Float, nullable=True)

    # Summary
    summary = Column(Text, nullable=True)
    key_topics = Column(JSON, nullable=True)  # Extracted topics
    extracted_symptoms = Column(JSON, nullable=True)  # Symptoms mentioned
    safety_flags = Column(JSON, nullable=True)  # Any safety concerns raised

    # Metrics
    message_count = Column(Integer, default=0, nullable=False)
    total_tokens = Column(Integer, default=0, nullable=False)
    total_cost_usd = Column(Float, default=0.0, nullable=False)

    # Timing
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    ended_at = Column(DateTime, nullable=True)
    last_message_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Metadata
    source = Column(String(50), default="web", nullable=False)  # web, mobile, api
    tags = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")

    __table_args__ = (
        Index("ix_conversations_user_status", "user_id", "status"),
        Index("ix_conversations_user_date", "user_id", "started_at"),
    )

    def to_dict(self, include_messages: bool = False) -> dict:
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "status": self.status.value,
            "language": self.language,
            "ai_model": self.ai_model,
            "summary": self.summary,
            "key_topics": self.key_topics,
            "extracted_symptoms": self.extracted_symptoms,
            "safety_flags": self.safety_flags,
            "message_count": self.message_count,
            "total_tokens": self.total_tokens,
            "total_cost_usd": self.total_cost_usd,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None,
            "source": self.source,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_messages:
            data["messages"] = [m.to_dict() for m in self.messages]
        return data


class Message(Base):
    """Individual message in a conversation."""
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)

    # Message content
    role = Column(Enum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)
    content_type = Column(String(20), default="text", nullable=False)  # text, structured, tool_call, tool_result

    # Structured data (for function calls, symptom extraction, etc.)
    structured_data = Column(JSON, nullable=True)

    # Tool calls
    tool_calls = Column(JSON, nullable=True)  # OpenAI tool calls format
    tool_call_id = Column(String(100), nullable=True)

    # Metadata
    tokens_used = Column(Integer, nullable=True)
    cost_usd = Column(Float, nullable=True)
    model = Column(String(100), nullable=True)
    temperature = Column(Float, nullable=True)
    finish_reason = Column(String(50), nullable=True)

    # Safety
    safety_checked = Column(Boolean, default=False, nullable=False)
    safety_flags = Column(JSON, nullable=True)
    blocked = Column(Boolean, default=False, nullable=False)
    block_reason = Column(Text, nullable=True)

    # Feedback
    user_feedback = Column(Integer, nullable=True)  # -1, 0, 1 (thumbs down, neutral, thumbs up)
    feedback_comment = Column(Text, nullable=True)

    # Timing
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    __table_args__ = (
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "role": self.role.value,
            "content": self.content,
            "content_type": self.content_type,
            "structured_data": self.structured_data,
            "tool_calls": self.tool_calls,
            "tool_call_id": self.tool_call_id,
            "tokens_used": self.tokens_used,
            "cost_usd": self.cost_usd,
            "model": self.model,
            "temperature": self.temperature,
            "finish_reason": self.finish_reason,
            "safety_checked": self.safety_checked,
            "safety_flags": self.safety_flags,
            "blocked": self.blocked,
            "block_reason": self.block_reason,
            "user_feedback": self.user_feedback,
            "feedback_comment": self.feedback_comment,
            "created_at": self.created_at.isoformat(),
        }