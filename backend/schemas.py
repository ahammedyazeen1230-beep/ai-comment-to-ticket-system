from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


# ─── User ────────────────────────────────────────────────────────────────────
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: Optional[str] = "agent"

class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str


# ─── Comment ─────────────────────────────────────────────────────────────────
class CommentCreate(BaseModel):
    author: str
    text: str
    source: Optional[str] = "manual"

class CommentOut(BaseModel):
    id: int
    author: str
    text: str
    source: str
    status: str
    priority: str
    type: str
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Ticket ──────────────────────────────────────────────────────────────────
class TicketCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: Optional[str] = "Medium"
    type: Optional[str] = "General"
    comment_id: Optional[int] = None
    assigned_to: Optional[int] = None

class TicketUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    type: Optional[str] = None
    assigned_to: Optional[int] = None

class TicketOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    priority: str
    status: str
    type: str
    tags: Optional[str]
    sentiment: Optional[str]
    confidence: Optional[float]
    suggested_reply: Optional[str]
    comment_id: Optional[int]
    assigned_to: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# ─── AI Analyze ──────────────────────────────────────────────────────────────
class AnalyzeRequest(BaseModel):
    comment_id: int
    text: str

class AnalyzeOut(BaseModel):
    type: str
    priority: str
    sentiment: str
    confidence: float
    tags: list[str]
    suggested_title: str
    suggested_reply: str


# ─── AI Log ──────────────────────────────────────────────────────────────────
class AILogOut(BaseModel):
    id: int
    comment_id: int
    type: str
    priority: str
    sentiment: str
    confidence: float
    suggested_title: str
    suggested_reply: str
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Settings ────────────────────────────────────────────────────────────────
class SettingsUpdate(BaseModel):
    ai_model: Optional[str] = None
    confidence_threshold: Optional[float] = None
    auto_assign: Optional[bool] = None
    notifications: Optional[bool] = None
    email_alerts: Optional[bool] = None

class SettingsOut(BaseModel):
    id: int
    ai_model: str
    confidence_threshold: float
    auto_assign: bool
    notifications: bool
    email_alerts: bool

    class Config:
        from_attributes = True