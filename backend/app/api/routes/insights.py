from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services import insights as insights_service

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("/weekly")
def weekly(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> dict:
    """On-demand weekly market analysis (also generated on a schedule)."""
    return insights_service.weekly_analysis(db, user.id)
