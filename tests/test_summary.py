import json
from types import SimpleNamespace

import pytest
from openai import APITimeoutError, RateLimitError

from app.db.models import Dialog, Meeting
from app.services import summary_service


def _seed_meeting(db_session) -> Meeting:
    meeting = Meeting(meeting_identifier="S1", title=None, metadata_={"source": "test"})
    db_session.add(meeting)
    db_session.flush()
    db_session.add(Dialog(dialog_identifier="S1::0", meeting_id=meeting.id, speaker="PM", text="Let's ship it.", turn_number=0))
    db_session.commit()
    return meeting


class _FakeCompletions:
    def __init__(self, content=None, exc=None):
        self._content = content
        self._exc = exc

    def create(self, **kwargs):
        if self._exc:
            raise self._exc
        message = SimpleNamespace(content=self._content)
        choice = SimpleNamespace(message=message)
        return SimpleNamespace(choices=[choice])


class _FakeClient:
    def __init__(self, content=None, exc=None):
        self.chat = SimpleNamespace(completions=_FakeCompletions(content=content, exc=exc))


def _install_fake_openai(monkeypatch, content=None, exc=None):
    monkeypatch.setattr(
        summary_service,
        "OpenAI",
        lambda api_key=None: _FakeClient(content=content, exc=exc),
    )


def test_summarize_meeting_success(monkeypatch, client, db_session):
    meeting = _seed_meeting(db_session)
    payload = {
        "summary": "Team agreed to ship the feature.",
        "decisions": ["Ship the feature this week."],
        "action_items": ["PM to notify stakeholders."],
        "open_questions": [],
    }
    _install_fake_openai(monkeypatch, content=json.dumps(payload))

    response = client.post(f"/meeting/{meeting.id}/summary")

    assert response.status_code == 200
    assert response.json() == payload


def test_summarize_meeting_404_when_missing(client):
    response = client.post("/meeting/999999/summary")

    assert response.status_code == 404


def test_summarize_meeting_rate_limit_maps_to_429(monkeypatch, client, db_session):
    meeting = _seed_meeting(db_session)
    fake_response = SimpleNamespace(request=SimpleNamespace(), status_code=429, headers={})
    exc = RateLimitError("rate limited", response=fake_response, body=None)
    _install_fake_openai(monkeypatch, exc=exc)

    response = client.post(f"/meeting/{meeting.id}/summary")

    assert response.status_code == 429


def test_summarize_meeting_timeout_maps_to_504(monkeypatch, client, db_session):
    meeting = _seed_meeting(db_session)
    exc = APITimeoutError(request=SimpleNamespace())
    _install_fake_openai(monkeypatch, exc=exc)

    response = client.post(f"/meeting/{meeting.id}/summary")

    assert response.status_code == 504
