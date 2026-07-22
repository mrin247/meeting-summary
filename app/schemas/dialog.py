from pydantic import BaseModel, ConfigDict


class DialogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dialog_identifier: str
    meeting_id: int
    speaker: str
    text: str
    turn_number: int
    start_time: float | None
    end_time: float | None
