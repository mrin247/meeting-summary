from pydantic import BaseModel


class SummaryResponse(BaseModel):
    summary: str
    decisions: list[str]
    action_items: list[str]
    open_questions: list[str]
