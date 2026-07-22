from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.common import Page
from app.schemas.dialog import DialogOut
from app.services import dialog_service

router = APIRouter(tags=["dialogs"])


@router.get("/dialogs", response_model=Page[DialogOut])
def list_dialogs(
    meeting_id: int | None = Query(default=None),
    speaker: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> Page[DialogOut]:
    return dialog_service.list_dialogs(db, page, limit, meeting_id=meeting_id, speaker=speaker)


@router.get("/dialog/{dialog_id}", response_model=DialogOut)
def get_dialog(dialog_id: int, db: Session = Depends(get_db)) -> DialogOut:
    return dialog_service.get_dialog(db, dialog_id)
