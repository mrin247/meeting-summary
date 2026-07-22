import json
import logging
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import Dialog, Meeting

logger = logging.getLogger("app.seed")

MISED_BASE_URL = "https://raw.githubusercontent.com/google-research-datasets/MISeD/main/mised"
MISED_FILES = ("train.jsonl", "test.jsonl", "validation.jsonl")


def _ensure_dataset_present(dataset_path: Path) -> None:
    dataset_path.mkdir(parents=True, exist_ok=True)
    existing = list(dataset_path.glob("*.jsonl"))
    if existing:
        logger.info("Dataset already present at %s (%d files), skipping download.", dataset_path, len(existing))
        return

    logger.info("Dataset directory %s is empty, downloading MISeD splits...", dataset_path)
    with httpx.Client(timeout=120.0, follow_redirects=True) as client:
        for filename in MISED_FILES:
            url = f"{MISED_BASE_URL}/{filename}"
            logger.info("Downloading %s", url)
            response = client.get(url)
            response.raise_for_status()
            (dataset_path / filename).write_bytes(response.content)
    logger.info("Dataset download complete.")


def _collect_unique_meetings(dataset_path: Path) -> dict[str, list[dict]]:
    meetings: dict[str, list[dict]] = {}
    duplicate_count = 0

    for jsonl_file in sorted(dataset_path.glob("*.jsonl")):
        with jsonl_file.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                meeting = record.get("meeting", {})
                meeting_id = meeting.get("meetingId")
                segments = meeting.get("transcriptSegments")
                if not meeting_id or segments is None:
                    continue
                if meeting_id in meetings:
                    duplicate_count += 1
                    continue
                meetings[meeting_id] = segments

    logger.info(
        "Parsed dataset: %d unique meetings, %d duplicate meetingId records skipped.",
        len(meetings),
        duplicate_count,
    )
    return meetings


def import_if_empty(db: Session, settings: Settings) -> None:
    existing_count = db.query(Meeting).count()
    if existing_count > 0:
        logger.info("Meetings table already has %d rows, skipping import.", existing_count)
        return

    dataset_path = Path(settings.dataset_path)
    _ensure_dataset_present(dataset_path)

    meetings_by_id = _collect_unique_meetings(dataset_path)
    if not meetings_by_id:
        logger.warning("No meetings found in dataset at %s; nothing to import.", dataset_path)
        return

    dialog_total = 0
    try:
        for meeting_identifier, segments in meetings_by_id.items():
            meeting = Meeting(
                meeting_identifier=meeting_identifier,
                title=None,
                metadata_={"source": "mised", "segment_count": len(segments)},
            )
            db.add(meeting)
            db.flush()

            for turn_number, segment in enumerate(segments):
                db.add(
                    Dialog(
                        dialog_identifier=f"{meeting_identifier}::{turn_number}",
                        meeting_id=meeting.id,
                        speaker=segment.get("speakerName", ""),
                        text=segment.get("text", ""),
                        turn_number=turn_number,
                        start_time=None,
                        end_time=None,
                    )
                )
                dialog_total += 1

        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Dataset import failed, rolled back transaction.")
        raise

    logger.info("Import complete: %d meetings, %d dialogs inserted.", len(meetings_by_id), dialog_total)
