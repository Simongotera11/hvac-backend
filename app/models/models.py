import uuid
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

from sqlalchemy import (
    Column, String, Integer, DateTime,
    ForeignKey, Text, Numeric, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

db = SQLAlchemy()


class ChatOwner(db.Model):
    __tablename__ = "owners"
    __table_args__ = {"schema": "hvac"}

    # Provisioned by the auth.users trigger, never by the request handler.
    id = Column(UUID(as_uuid=True), primary_key=True)
    sessions = relationship("ChatSession", back_populates="user", passive_deletes="all")


class ChatSession(db.Model):
    __tablename__ = "chat_sessions"
    __table_args__ = {"schema": "hvac"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True),
                     ForeignKey("hvac.owners.id", ondelete="CASCADE"),
                     nullable=False)

    title = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("ChatOwner", back_populates="sessions")
    messages = relationship("ChatMessage", back_populates="session",
                            cascade="all, delete-orphan")


class ChatMessage(db.Model):
    __tablename__ = "chat_messages"
    __table_args__ = {"schema": "hvac"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True),
                        ForeignKey("hvac.chat_sessions.id", ondelete="CASCADE"),
                        nullable=False)

    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)

    token_prompt = Column(Integer)
    token_completion = Column(Integer)
    token_total = Column(Integer)
    cost_usd = Column(Numeric(10,6))

    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("ChatSession", back_populates="messages")


class MessageEvidence(db.Model):
    __tablename__ = "chat_message_evidence"
    __table_args__ = {"schema": "hvac"}

    message_id = Column(UUID(as_uuid=True), ForeignKey("hvac.chat_messages.id", ondelete="CASCADE"),
                        primary_key=True)
    passages = Column(JSON, nullable=False)
