from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from groq import Groq
from database import get_db
from models import Comment, Ticket, ActivityLog, AILog, Settings
from schemas import AnalyzeRequest, AnalyzeOut, AILogOut
from routes.auth import get_current_user
from models import User
from dotenv import load_dotenv
import os
import json

load_dotenv()

router = APIRouter(prefix="/analyze", tags=["AI Analysis"])
client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def get_settings(db: Session):
    """Fetch current AI settings from DB."""
    settings = db.query(Settings).first()
    if not settings:
        return {"ai_model": "llama-3.1-8b-instant", "confidence_threshold": 0.72, "auto_assign": True}
    return {
        "ai_model": settings.ai_model,
        "confidence_threshold": settings.confidence_threshold,
        "auto_assign": settings.auto_assign,
    }


@router.post("/", response_model=AnalyzeOut)
def analyze_comment(
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Send a comment to the AI for analysis.
    Returns: type, priority, sentiment, confidence, tags, suggested_title, suggested_reply.
    If confidence >= threshold, auto-creates a ticket.
    Requires: Bearer JWT token.
    """
    comment = db.query(Comment).filter(Comment.id == payload.comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    settings = get_settings(db)

    # ── Build prompt ─────────────────────────────────────────────────────────
    prompt = f"""
You are a support ticket classification system. Analyze the following customer comment and return a JSON object with these fields:

- type: one of "Bug", "Billing", "Feature", "General"
- priority: one of "Low", "Medium", "High"
- sentiment: one of "Positive", "Neutral", "Negative"
- confidence: a float between 0 and 1 representing your confidence
- tags: a list of 2-4 short descriptive tags (strings)
- suggested_title: a short ticket title (max 10 words)
- suggested_reply: a brief, professional reply to send to the customer (2-3 sentences)

Classification rules:
- type "Bug": something is broken, crashing, not working, or behaving incorrectly
- type "Billing": charges, invoices, payments, refunds, subscriptions, pricing
- type "Feature": user is requesting a new feature or improvement that does not currently exist
- type "General": questions about how to use the system, general inquiries, praise, compliments, or positive feedback — NOT a feature request
- priority "High": system is down, data loss, payment issue, user completely blocked
- priority "Medium": functionality is impaired but a workaround exists, or a moderately important feature request
- priority "Low": minor cosmetic issues, simple questions, positive feedback, low-impact feature suggestions
- sentiment "Positive": praise, satisfaction, compliments, happy feedback
- sentiment "Neutral": questions, neutral requests, informational inquiries, bug reports stated without strong emotion
- sentiment "Negative": complaints, frustration, anger, broken functionality, billing disputes, urgent problems

Return ONLY valid JSON, no explanation.

Comment: "{payload.text}"
"""
    # ── Call AI ──────────────────────────────────────────────────────────────
    try:
        response = client.chat.completions.create(
            model=settings["ai_model"],
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        raw = response.choices[0].message.content.strip()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Groq API error: {str(e)}")

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="AI returned invalid JSON")

    confidence      = float(result.get("confidence", 0))
    suggested_reply = result.get("suggested_reply", "")

    # ── Update the comment with AI results ───────────────────────────────────
    comment.priority = result.get("priority", "Medium")
    comment.type     = result.get("type", "General")
    db.commit()

    # ── Save AI log entry ────────────────────────────────────────────────────
    ai_log = AILog(
        comment_id      = payload.comment_id,
        type            = result.get("type", "General"),
        priority        = result.get("priority", "Medium"),
        sentiment       = result.get("sentiment", "Neutral"),
        confidence      = confidence,
        suggested_title = result.get("suggested_title", ""),
        suggested_reply = suggested_reply,
    )
    db.add(ai_log)
    db.commit()

    # ── Auto-create ticket if confidence is high enough ──────────────────────
    if confidence >= settings["confidence_threshold"]:
        ticket = Ticket(
            title           = result.get("suggested_title", "Support request"),
            description     = payload.text,
            priority        = result.get("priority", "Medium"),
            type            = result.get("type", "General"),
            tags            = ", ".join(result.get("tags", [])),
            sentiment       = result.get("sentiment", "Neutral"),
            confidence      = confidence,
            suggested_reply = suggested_reply,
            comment_id      = payload.comment_id,
        )
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

        comment.status = "Reviewed"
        db.commit()

        log = ActivityLog(
            ticket_id=ticket.id,
            action=f"Ticket auto-created by AI (confidence: {confidence:.0%})"
        )
        db.add(log)
        db.commit()

    return AnalyzeOut(
        type            = result.get("type", "General"),
        priority        = result.get("priority", "Medium"),
        sentiment       = result.get("sentiment", "Neutral"),
        confidence      = confidence,
        tags            = result.get("tags", []),
        suggested_title = result.get("suggested_title", "Support request"),
        suggested_reply = suggested_reply,
    )


@router.get("/logs", response_model=list[AILogOut])
def get_ai_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all AI analysis log entries, newest first. Requires: Bearer JWT token."""
    logs = db.query(AILog).order_by(AILog.created_at.desc()).all()
    return logs