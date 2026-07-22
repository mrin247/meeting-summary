from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.database import get_db
from app.schemas.summary import SummaryResponse
from app.services import summary_service

router = APIRouter(tags=["summary"])


@router.post("/meeting/{meeting_id}/summary", response_model=SummaryResponse)
def summarize_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SummaryResponse:
    return summary_service.summarize_meeting(db, meeting_id, settings)
