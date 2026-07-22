from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.db.models import Dialog
from app.schemas.common import Page, paginate
from app.schemas.dialog import DialogOut


def list_dialogs(
    db: Session,
    page: int,
    limit: int,
    meeting_id: int | None = None,
    speaker: str | None = None,
) -> Page[DialogOut]:
    filters = []
    if meeting_id is not None:
        filters.append(Dialog.meeting_id == meeting_id)
    if speaker is not None:
        filters.append(Dialog.speaker == speaker)

    total = db.scalar(select(func.count()).select_from(Dialog).where(*filters)) or 0

    rows = (
        db.execute(
            select(Dialog)
            .where(*filters)
            .order_by(Dialog.meeting_id, Dialog.turn_number)
            .offset((page - 1) * limit)
            .limit(limit)
        )
        .scalars()
        .all()
    )

    items = [DialogOut.model_validate(dialog) for dialog in rows]
    return paginate(items, page, limit, total)


def get_dialog(db: Session, dialog_id: int) -> DialogOut:
    dialog = db.get(Dialog, dialog_id)
    if dialog is None:
        raise NotFoundError(f"Dialog {dialog_id} not found.")
    return DialogOut.model_validate(dialog)
