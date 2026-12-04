import json

from fastapi.testclient import TestClient

import app


def test_sessions_and_chat_api(monkeypatch, tmp_path):
    db_path = tmp_path / "chat.db"
    monkeypatch.setenv("CHAT_DB_PATH", str(db_path))
    app.store = app.get_store()

    client = TestClient(app.app)

    def fake_call_llm(messages, stream=False):
        if stream:
            return iter(["你", "好", "！"])
        return "你好！"

    monkeypatch.setattr(app, "generate_reply", fake_call_llm)

    create_resp = client.post("/sessions", json={"title": "测试会话"})
    assert create_resp.status_code == 200
    session = create_resp.json()
    session_id = session["id"]

    chat_resp = client.post("/chat", json={"session_id": session_id, "message": "你好"})
    assert chat_resp.status_code == 200
    body = chat_resp.json()
    assert body["session_id"] == session_id
    assert body["reply"] == "你好！"
    assert body["messages"][-1]["content"] == "你好！"

    sessions_resp = client.get("/sessions")
    assert sessions_resp.status_code == 200
    sessions = sessions_resp.json()
    assert any(item["id"] == session_id for item in sessions)

    stream_resp = client.get("/chat/stream", params={"session_id": session_id, "message": "再见"})
    assert stream_resp.status_code == 200
    assert "text/event-stream" in stream_resp.headers["content-type"]
    text = stream_resp.text
    assert "你好！" in text or "再见" in text or "你" in text

    page = client.get("/")
    assert page.status_code == 200
    assert "<html" in page.text.lower()


def test_delete_session_removes_history(monkeypatch, tmp_path):
    db_path = tmp_path / "chat.db"
    monkeypatch.setenv("CHAT_DB_PATH", str(db_path))
    app.store = app.get_store()

    client = TestClient(app.app)

    def fake_call_llm(messages, stream=False):
        return "ok"

    monkeypatch.setattr(app, "generate_reply", fake_call_llm)

    session = client.post("/sessions", json={"title": "删除测试"}).json()
    client.post("/chat", json={"session_id": session["id"], "message": "Hi"})

    del_resp = client.delete(f"/sessions/{session['id']}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    history_resp = client.get(f"/sessions/{session['id']}/messages")
    assert history_resp.status_code == 200
    assert history_resp.json() == []


def test_message_keyword_query_api(monkeypatch, tmp_path):
    db_path = tmp_path / "chat.db"
    monkeypatch.setenv("CHAT_DB_PATH", str(db_path))
    app.store = app.get_store()
    client = TestClient(app.app)

    first = client.post("/sessions", json={"title": "一"}).json()
    second = client.post("/sessions", json={"title": "二"}).json()

    app.store.add_messages(first["id"], [("user", "橙子"), ("assistant", "苹果")])
    app.store.add_message(second["id"], "user", "橙子在另一个会话")

    full = client.get(f"/sessions/{first['id']}/messages")
    matched = client.get(f"/sessions/{first['id']}/messages", params={"keyword": "橙子"})

    assert full.status_code == 200
    assert [m["content"] for m in full.json()] == ["橙子", "苹果"]
    assert matched.status_code == 200
    assert [m["content"] for m in matched.json()] == ["橙子"]
