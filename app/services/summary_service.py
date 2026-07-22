import json
import logging

from openai import APIError, APIStatusError, APITimeoutError, OpenAI, RateLimitError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import NotFoundError, UpstreamServiceError
from app.db.models import Dialog, Meeting
from app.schemas.summary import SummaryResponse

logger = logging.getLogger("app.summary")

SYSTEM_PROMPT = (
    "You are an assistant that summarizes meeting transcripts for busy stakeholders. "
    "Given a transcript of speaker turns, produce a concise executive summary, the key "
    "decisions made, concrete action items (with an owner if the transcript names one), "
    "and any open questions left unresolved. "
    'Respond ONLY with a JSON object of the exact shape: {"summary": string, '
    '"decisions": string[], "action_items": string[], "open_questions": string[]}. '
    "If a section has nothing to report, return an empty list for it."
)


def _build_transcript(dialogs: list[Dialog]) -> str:
    return "\n".join(f"{dialog.speaker}: {dialog.text}" for dialog in dialogs)


def summarize_meeting(db: Session, meeting_id: int, settings: Settings) -> SummaryResponse:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise NotFoundError(f"Meeting {meeting_id} not found.")

    dialogs = (
        db.execute(
            select(Dialog).where(Dialog.meeting_id == meeting_id).order_by(Dialog.turn_number)
        )
        .scalars()
        .all()
    )
    transcript = _build_transcript(dialogs)

    client = OpenAI(api_key=settings.openai_api_key)

    logger.info("Requesting summary for meeting_id=%s from model=%s", meeting_id, settings.openai_model)
    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Meeting transcript:\n\n{transcript}"},
            ],
        )
    except RateLimitError as exc:
        logger.error("OpenAI rate limit hit for meeting_id=%s: %s", meeting_id, exc)
        raise UpstreamServiceError("OpenAI rate limit exceeded, please retry later.", status_code=429) from exc
    except APITimeoutError as exc:
        logger.error("OpenAI request timed out for meeting_id=%s: %s", meeting_id, exc)
        raise UpstreamServiceError("OpenAI request timed out.", status_code=504) from exc
    except APIStatusError as exc:
        logger.error("OpenAI returned an error status for meeting_id=%s: %s", meeting_id, exc)
        raise UpstreamServiceError(f"OpenAI API error: {exc}", status_code=502) from exc
    except APIError as exc:
        logger.error("OpenAI request failed for meeting_id=%s: %s", meeting_id, exc)
        raise UpstreamServiceError(f"OpenAI request failed: {exc}", status_code=502) from exc

    content = response.choices[0].message.content or "{}"
    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        logger.error("Failed to parse OpenAI response as JSON for meeting_id=%s: %s", meeting_id, content)
        raise UpstreamServiceError("OpenAI returned a malformed response.", status_code=502) from exc

    return SummaryResponse(
        summary=payload.get("summary", ""),
        decisions=payload.get("decisions", []),
        action_items=payload.get("action_items", []),
        open_questions=payload.get("open_questions", []),
    )
