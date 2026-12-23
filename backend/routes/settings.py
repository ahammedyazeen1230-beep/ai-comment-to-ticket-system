from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Settings, User
from schemas import SettingsUpdate, SettingsOut
from routes.auth import get_current_user

router = APIRouter(prefix="/settings", tags=["Settings"])


def get_or_create_settings(db: Session):
    """Return the settings row, creating defaults if it doesn't exist yet."""
    settings = db.query(Settings).first()
    if not settings:
        settings = Settings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("/", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    """Get current AI settings. Public — needed by frontend before login."""
    return get_or_create_settings(db)


@router.patch("/", response_model=SettingsOut)
def update_settings(
    payload: SettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update AI settings. Requires authentication."""
    settings = get_or_create_settings(db)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(settings, field, value)
    db.commit()
    db.refresh(settings)
    return settings