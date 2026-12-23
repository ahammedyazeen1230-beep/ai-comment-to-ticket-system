from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(100), nullable=False)
    email      = Column(String(150), unique=True, index=True, nullable=False)
    password   = Column(String(255), nullable=False)
    role       = Column(String(50), default="agent")       # agent | admin
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    tickets = relationship("Ticket", back_populates="assigned_user")


class Comment(Base):
    __tablename__ = "comments"

    id         = Column(Integer, primary_key=True, index=True)
    author     = Column(String(100), nullable=False)
    text       = Column(Text, nullable=False)
    source     = Column(String(100), default="manual")     # manual | email | slack
    status     = Column(String(50), default="Pending")     # Pending | Reviewed
    priority   = Column(String(50), default="Medium")      # Low | Medium | High
    type       = Column(String(50), default="General")     # Bug | Billing | Feature | General
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    ticket = relationship("Ticket", back_populates="comment", uselist=False)


class Ticket(Base):
    __tablename__ = "tickets"

    id              = Column(Integer, primary_key=True, index=True)
    title           = Column(String(255), nullable=False)
    description     = Column(Text, nullable=True)
    priority        = Column(String(50), default="Medium")    # Low | Medium | High
    status          = Column(String(50), default="Open")      # Open | In Progress | Resolved | Closed
    type            = Column(String(50), default="General")   # Bug | Billing | Feature | General
    tags            = Column(String(255), nullable=True)      # comma-separated tags
    sentiment       = Column(String(50), nullable=True)       # Positive | Neutral | Negative
    confidence      = Column(Float, nullable=True)            # AI confidence score 0-1
    suggested_reply = Column(Text, nullable=True)             # AI-generated suggested reply
    comment_id      = Column(Integer, ForeignKey("comments.id"), nullable=True)
    assigned_to     = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())
    updated_at      = Column(DateTime(timezone=True), onupdate=func.now())

    comment       = relationship("Comment", back_populates="ticket")
    assigned_user = relationship("User", back_populates="tickets")
    activity_log  = relationship("ActivityLog", back_populates="ticket")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id         = Column(Integer, primary_key=True, index=True)
    ticket_id  = Column(Integer, ForeignKey("tickets.id"), nullable=False)
    action     = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    ticket = relationship("Ticket", back_populates="activity_log")


class AILog(Base):
    __tablename__ = "ai_logs"

    id              = Column(Integer, primary_key=True, index=True)
    comment_id      = Column(Integer, ForeignKey("comments.id"), nullable=False)
    type            = Column(String(50), nullable=False)
    priority        = Column(String(50), nullable=False)
    sentiment       = Column(String(50), nullable=False)
    confidence      = Column(Float, nullable=False)
    suggested_title = Column(String(255), nullable=True)
    suggested_reply = Column(Text, nullable=True)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())


class Settings(Base):
    __tablename__ = "settings"

    id                   = Column(Integer, primary_key=True, index=True)
    ai_model             = Column(String(100), default="llama-3.1-8b-instant")
    confidence_threshold = Column(Float, default=0.72)
    auto_assign          = Column(Boolean, default=True)
    notifications        = Column(Boolean, default=True)
    email_alerts         = Column(Boolean, default=False)