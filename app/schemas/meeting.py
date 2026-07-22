from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.dialog import DialogOut


class MeetingListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    meeting_identifier: str
    title: str | None
    dialog_count: int


class MeetingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    meeting_identifier: str
    title: str | None
    metadata_: dict = Field(serialization_alias="metadata")
    created_at: datetime


class MeetingDetail(BaseModel):
    meeting: MeetingOut
    dialogs: list[DialogOut]
