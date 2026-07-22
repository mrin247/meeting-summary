from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.db.models import Dialog, Meeting
from app.schemas.common import Page, paginate
from app.schemas.meeting import MeetingDetail, MeetingListItem, MeetingOut


def list_meetings(db: Session, page: int, limit: int) -> Page[MeetingListItem]:
    total = db.scalar(select(func.count()).select_from(Meeting)) or 0

    rows = db.execute(
        select(Meeting, func.count(Dialog.id).label("dialog_count"))
        .outerjoin(Dialog, Dialog.meeting_id == Meeting.id)
        .group_by(Meeting.id)
        .order_by(Meeting.id)
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()

    items = [
        MeetingListItem(
            id=meeting.id,
            meeting_identifier=meeting.meeting_identifier,
            title=meeting.title,
            dialog_count=dialog_count,
        )
        for meeting, dialog_count in rows
    ]
    return paginate(items, page, limit, total)


def get_meeting(db: Session, meeting_id: int) -> MeetingDetail:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise NotFoundError(f"Meeting {meeting_id} not found.")

    return MeetingDetail(
        meeting=MeetingOut.model_validate(meeting),
        dialogs=list(meeting.dialogs),
    )
