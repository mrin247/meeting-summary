from app.db.models import Dialog, Meeting


def _seed_meeting(db_session, identifier: str, turns: list[tuple[str, str]]) -> Meeting:
    meeting = Meeting(meeting_identifier=identifier, title=None, metadata_={"source": "test"})
    db_session.add(meeting)
    db_session.flush()
    for i, (speaker, text) in enumerate(turns):
        db_session.add(
            Dialog(
                dialog_identifier=f"{identifier}::{i}",
                meeting_id=meeting.id,
                speaker=speaker,
                text=text,
                turn_number=i,
            )
        )
    db_session.commit()
    return meeting


def test_list_meetings_paginated(client, db_session):
    _seed_meeting(db_session, "A1", [("PM", "hi"), ("Dev", "hello")])
    _seed_meeting(db_session, "A2", [("PM", "hey")])

    response = client.get("/meetings", params={"page": 1, "limit": 20})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["page"] == 1
    assert body["limit"] == 20
    by_identifier = {item["meeting_identifier"]: item for item in body["items"]}
    assert by_identifier["A1"]["dialog_count"] == 2
    assert by_identifier["A2"]["dialog_count"] == 1


def test_get_meeting_returns_dialogs_ordered_by_turn(client, db_session):
    meeting = _seed_meeting(db_session, "B1", [("PM", "first"), ("Dev", "second"), ("PM", "third")])

    response = client.get(f"/meeting/{meeting.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["meeting"]["meeting_identifier"] == "B1"
    assert [d["text"] for d in body["dialogs"]] == ["first", "second", "third"]


def test_get_meeting_404_when_missing(client):
    response = client.get("/meeting/999999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Meeting 999999 not found."}
