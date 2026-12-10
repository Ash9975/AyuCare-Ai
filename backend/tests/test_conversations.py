"""Conversation management: rename, delete, clear, and ownership.

These endpoints are what the chat sidebar's Rename / Delete / Clear buttons
talk to, so they are tested the way the UI uses them: create -> rename ->
verify everywhere -> delete -> verify it is gone, plus the isolation checks that
stop one account from touching another's history.
"""
from __future__ import annotations

from backend.main import _conversation_title


def _create(api, title="My first chat"):
    res = api.post("/api/ai/conversations", {"title": title, "language": "en"})
    assert res.status_code == 201, res.data[:300]
    return api.json(res)["conversation"]


def _list_ids(api):
    res = api.get("/api/ai/conversations?limit=50")
    assert res.status_code == 200, res.data[:300]
    return [c["id"] for c in api.json(res)["conversations"]]


def decode(response) -> dict:
    """Parse a Flask test response body (ApiClient.json is bound to a client)."""
    import json
    return json.loads(response.data.decode("utf-8") or "{}")


def _list_titles(api):
    res = api.get("/api/ai/conversations?limit=50")
    assert res.status_code == 200
    return {c["id"]: c["title"] for c in api.json(res)["conversations"]}


# --- rename -----------------------------------------------------------------

def test_rename_updates_the_list(user_api):
    conv = _create(user_api)

    res = user_api.patch(f"/api/ai/conversations/{conv['id']}", {"title": "Sleep advice"})
    assert res.status_code == 200, res.data[:300]
    assert api_title(user_api, res) == "Sleep advice"

    # The sidebar list is a different endpoint from the detail endpoint; both
    # must agree or the sidebar reverts on the next refresh.
    assert _list_titles(user_api)[conv["id"]] == "Sleep advice"


def api_title(api, res):
    return api.json(res)["conversation"]["title"]


def test_rename_is_visible_from_the_detail_endpoint(user_api):
    conv = _create(user_api, "Old title")
    user_api.patch(f"/api/ai/conversations/{conv['id']}", {"title": "New title"})

    res = user_api.get(f"/api/ai/conversations/{conv['id']}?messages=true")
    assert res.status_code == 200
    assert decode(res)["conversation"]["title"] == "New title"


def test_rename_trims_and_rejects_blank(user_api):
    conv = _create(user_api)

    res = user_api.patch(f"/api/ai/conversations/{conv['id']}", {"title": "   Padded   "})
    assert res.status_code == 200
    assert api_title(user_api, res) == "Padded"

    res = user_api.patch(f"/api/ai/conversations/{conv['id']}", {"title": "   "})
    assert res.status_code == 400

    res = user_api.patch(f"/api/ai/conversations/{conv['id']}", {})
    assert res.status_code == 400


def test_rename_requires_auth(api):
    conv_id = 1
    assert api.patch(f"/api/ai/conversations/{conv_id}", {"title": "x"}).status_code == 401
    assert api.delete(f"/api/ai/conversations/{conv_id}").status_code == 401


def test_rename_unknown_conversation_is_404(user_api):
    assert user_api.patch("/api/ai/conversations/999999", {"title": "x"}).status_code == 404


# --- delete -----------------------------------------------------------------

def test_delete_removes_it_from_the_list_and_detail(user_api):
    conv = _create(user_api)
    keep = _create(user_api, "Kept chat")
    assert conv["id"] in _list_ids(user_api)

    res = user_api.delete(f"/api/ai/conversations/{conv['id']}")
    assert res.status_code == 200, res.data[:300]
    assert decode(res) == {"deleted": True, "id": conv["id"]}

    assert conv["id"] not in _list_ids(user_api)
    assert keep["id"] in _list_ids(user_api)
    assert user_api.get(f"/api/ai/conversations/{conv['id']}").status_code == 404
    assert user_api.delete(f"/api/ai/conversations/{conv['id']}").status_code == 404


def test_delete_removes_persisted_messages(user_api):
    from backend.database import SessionLocal
    from backend.models import Conversation, Message

    conv = _create(user_api)
    db = SessionLocal()
    try:
        db.add(Message(conversation_id=conv["id"], role="user", content="hello"))
        db.add(Message(conversation_id=conv["id"], role="assistant", content="hi"))
        db.commit()
        count = db.query(Message).filter(Message.conversation_id == conv["id"]).count()
        assert count == 2
    finally:
        db.close()

    assert user_api.delete(f"/api/ai/conversations/{conv['id']}").status_code == 200

    db = SessionLocal()
    try:
        left = db.query(Message).filter(Message.conversation_id == conv["id"]).count()
        assert left == 0, "messages must not outlive their conversation"
        assert db.query(Conversation).filter(Conversation.id == conv["id"]).first() is None
    finally:
        db.close()


# --- clear ------------------------------------------------------------------

def test_clear_messages_keeps_the_conversation(user_api):
    from backend.database import SessionLocal
    from backend.models import Message

    conv = _create(user_api)
    db = SessionLocal()
    try:
        db.add(Message(conversation_id=conv["id"], role="user", content="hello"))
        db.commit()
    finally:
        db.close()

    res = user_api.delete(f"/api/ai/conversations/{conv['id']}/messages")
    assert res.status_code == 200, res.data[:300]
    assert decode(res)["conversation"]["message_count"] == 0

    assert conv["id"] in _list_ids(user_api)

    db = SessionLocal()
    try:
        left = db.query(Message).filter(Message.conversation_id == conv["id"]).count()
        assert left == 0
    finally:
        db.close()


def test_clear_unknown_conversation_is_404(user_api):
    assert user_api.delete("/api/ai/conversations/999999/messages").status_code == 404


# --- ownership --------------------------------------------------------------

def test_other_user_cannot_rename(user_api, other_user_api):
    conv = _create(user_api)

    res = other_user_api.patch(f"/api/ai/conversations/{conv['id']}", {"title": "hijacked"})
    assert res.status_code == 404, "a foreign conversation must look like a missing one"

    assert _list_titles(user_api)[conv["id"]] == "My first chat"


def test_other_user_cannot_read(user_api, other_user_api):
    conv = _create(user_api)
    res = other_user_api.get(f"/api/ai/conversations/{conv['id']}?messages=true")
    assert res.status_code == 404


def test_other_user_cannot_delete(user_api, other_user_api):
    conv = _create(user_api)

    assert other_user_api.delete(f"/api/ai/conversations/{conv['id']}").status_code == 404
    assert conv["id"] in _list_ids(user_api), "the owner's chat must still exist"


def test_other_user_cannot_clear(user_api, other_user_api):
    conv = _create(user_api)
    assert other_user_api.delete(f"/api/ai/conversations/{conv['id']}/messages").status_code == 404


def test_conversation_lists_are_isolated(user_api, other_user_api):
    mine = _create(user_api, "Only mine")
    theirs = _create(other_user_api, "Only theirs")

    assert mine["id"] not in _list_ids(other_user_api)
    assert theirs["id"] not in _list_ids(user_api)


# --- title derivation -------------------------------------------------------

def test_conversation_title_from_first_message():
    assert _conversation_title("How can I sleep better?") == "How can I sleep better?"
    assert _conversation_title("  spaced   out \n words ") == "spaced out words"
    assert _conversation_title("") == "New conversation"
    assert _conversation_title(None) == "New conversation"


def test_conversation_title_truncates_on_a_word_boundary():
    long = "what should I eat today if I am feeling low on energy and also a bit bloated after lunch"
    title = _conversation_title(long)
    assert len(title) <= 61  # 60 chars + ellipsis
    assert title.endswith("…")
    # Never chopped mid-word: the visible part ends at a space.
    assert not title[:-1].endswith(" ")


def test_conversation_title_handles_one_huge_unbroken_word():
    title = _conversation_title("a" * 400)
    assert len(title) <= 61
    assert title.endswith("…")
