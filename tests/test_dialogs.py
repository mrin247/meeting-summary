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


def test_list_dialogs_filters_by_speaker(client, db_session):
    _seed_meeting(db_session, "C1", [("PM", "one"), ("Dev", "two"), ("PM", "three")])

    response = client.get("/dialogs", params={"speaker": "PM", "page": 1, "limit": 10})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert all(item["speaker"] == "PM" for item in body["items"])


def test_list_dialogs_filters_by_meeting_id(client, db_session):
    m1 = _seed_meeting(db_session, "D1", [("PM", "one")])
    _seed_meeting(db_session, "D2", [("PM", "two"), ("PM", "three")])

    response = client.get("/dialogs", params={"meeting_id": m1.id, "page": 1, "limit": 10})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["text"] == "one"


def test_get_dialog_404_when_missing(client):
    response = client.get("/dialog/999999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Dialog 999999 not found."}


def test_get_dialog_returns_single_item(client, db_session):
    meeting = _seed_meeting(db_session, "D3", [("PM", "only turn")])
    dialog = meeting.dialogs[0]

    response = client.get(f"/dialog/{dialog.id}")

    assert response.status_code == 200
    assert response.json()["text"] == "only turn"
