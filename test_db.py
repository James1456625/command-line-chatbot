import os

import pytest

from store import ChatStore


@pytest.fixture
def temp_db_path(tmp_path, monkeypatch):
    db_path = tmp_path / "chat.db"
    monkeypatch.setenv("CHAT_DB_PATH", str(db_path))
    return str(db_path)


def test_db_creates_tables_and_persists_messages(temp_db_path):
    store = ChatStore(temp_db_path)
    session = store.create_session(title="测试会话")

    store.add_message(session["id"], "user", "你好")
    store.add_message(session["id"], "assistant", "你好呀")

    messages = store.get_messages(session["id"])
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert [m["content"] for m in messages] == ["你好", "你好呀"]

    reopened = ChatStore(temp_db_path)
    assert reopened.get_session(session["id"])["title"] == "测试会话"
    assert reopened.get_messages(session["id"])[-1]["content"] == "你好呀"


def test_sessions_are_isolated_and_clearable(temp_db_path):
    store = ChatStore(temp_db_path)
    s1 = store.create_session(title="会话 1")
    s2 = store.create_session(title="会话 2")

    store.add_message(s1["id"], "user", "第一轮")
    store.add_message(s2["id"], "user", "第二轮")

    assert [m["content"] for m in store.get_messages(s1["id"])] == ["第一轮"]
    assert [m["content"] for m in store.get_messages(s2["id"])] == ["第二轮"]

    store.clear_session(s1["id"])
    assert store.get_messages(s1["id"]) == []
    assert store.get_messages(s2["id"]) == [{"role": "user", "content": "第二轮"}]

    store.delete_session(s2["id"])
    assert store.get_session(s2["id"]) is None
    assert store.get_messages(s2["id"]) == []


def test_list_sessions_keeps_order_and_history(temp_db_path):
    store = ChatStore(temp_db_path)
    first = store.create_session(title="A")
    second = store.create_session(title="B")

    store.add_message(first["id"], "user", "A1")
    store.add_message(first["id"], "assistant", "A2")
    store.add_message(second["id"], "user", "B1")

    sessions = store.list_sessions()
    ids = [s["id"] for s in sessions]
    assert ids[0] == first["id"]
    assert ids[1] == second["id"]
    assert [m["content"] for m in store.get_messages(first["id"])] == ["A1", "A2"]


def test_orm_persistence_reopened_store(temp_db_path):
    store = ChatStore(temp_db_path)
    session = store.create_session(title="持久化测试")
    store.add_turn(session["id"], "你好", "你好呀")

    reopened = ChatStore(temp_db_path)
    assert reopened.get_session(session["id"])["title"] == "持久化测试"
    assert [m["content"] for m in reopened.get_messages(session["id"])] == ["你好", "你好呀"]


def test_keyword_query_is_scoped_to_session(temp_db_path):
    store = ChatStore(temp_db_path)
    first = store.create_session(title="会话一")
    second = store.create_session(title="会话二")

    store.add_messages(first["id"], [("user", "苹果很好吃"), ("assistant", "我喜欢橙子")])
    store.add_message(second["id"], "user", "苹果在另一个会话")

    assert [m["content"] for m in store.get_messages(first["id"])] == ["苹果很好吃", "我喜欢橙子"]
    assert [m["content"] for m in store.get_messages(first["id"], keyword="苹果")] == ["苹果很好吃"]
    assert store.get_messages(first["id"], keyword="另一个") == []


def test_add_turn_rolls_back_all_messages_on_write_failure(temp_db_path):
    store = ChatStore(temp_db_path)
    session = store.create_session(title="事务测试")

    from sqlalchemy import event
    from store import MessageModel

    def fail_assistant(mapper, connection, target):
        if target.role == "assistant":
            raise RuntimeError("模拟写入失败")

    event.listen(MessageModel, "before_insert", fail_assistant)
    try:
        with pytest.raises(RuntimeError, match="模拟写入失败"):
            store.add_turn(session["id"], "用户消息", "机器人回复")
    finally:
        event.remove(MessageModel, "before_insert", fail_assistant)

    assert store.get_messages(session["id"]) == []
