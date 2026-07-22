from pathlib import Path

from app.core.config import Settings
from app.db.models import Dialog, Meeting
from app.db.seed import _collect_unique_meetings, import_if_empty

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_collect_unique_meetings_dedupes_by_meeting_id():
    meetings = _collect_unique_meetings(FIXTURES_DIR)

    assert set(meetings.keys()) == {"M001", "M002"}
    assert len(meetings["M001"]) == 2
    assert len(meetings["M002"]) == 3


def test_import_if_empty_inserts_deduped_meetings_and_dialogs(db_session):
    settings = Settings(dataset_path=str(FIXTURES_DIR))

    import_if_empty(db_session, settings)

    meetings = db_session.query(Meeting).order_by(Meeting.meeting_identifier).all()
    assert [m.meeting_identifier for m in meetings] == ["M001", "M002"]

    dialogs = db_session.query(Dialog).all()
    assert len(dialogs) == 5  # 2 turns for M001 + 3 turns for M002, duplicate d2 skipped


def test_import_if_empty_skips_when_data_already_present(db_session):
    settings = Settings(dataset_path=str(FIXTURES_DIR))

    import_if_empty(db_session, settings)
    import_if_empty(db_session, settings)

    assert db_session.query(Meeting).count() == 2
