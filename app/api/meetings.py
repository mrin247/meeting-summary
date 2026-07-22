from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.common import Page
from app.schemas.meeting import MeetingDetail, MeetingListItem
from app.services import meeting_service

router = APIRouter(tags=["meetings"])


@router.get("/meetings", response_model=Page[MeetingListItem])
def list_meetings(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> Page[MeetingListItem]:
    return meeting_service.list_meetings(db, page, limit)


@router.get("/meeting/{meeting_id}", response_model=MeetingDetail)
def get_meeting(meeting_id: int, db: Session = Depends(get_db)) -> MeetingDetail:
    return meeting_service.get_meeting(db, meeting_id)
