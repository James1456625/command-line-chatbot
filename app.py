import json
from pathlib import Path
from typing import Any, Iterable

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from fastapi.staticfiles import StaticFiles
from openai import APITimeoutError
from agent import run_agent
from llm import call_llm
from store import ChatStore, get_store


class SessionCreateRequest(BaseModel):
    title: str | None = Field(default=None, description="新会话标题")


class ChatRequest(BaseModel):
    session_id: str | None = Field(default=None, description="会话 ID")
    message: str | None = Field(default=None, description="用户消息")
    content: str | None = Field(default=None, description="用户消息别名")
    user_input: str | None = Field(default=None, description="用户消息别名")


app = FastAPI(title="Chatbot App", version="1.0.0")
store: ChatStore = get_store()


def generate_reply(messages: list[dict[str, str]], stream: bool = False) -> Any:
    return call_llm(messages, stream=stream)


def _extract_message(payload: ChatRequest | None = None, message: str | None = None) -> str:
    text = message or (payload.message if payload else None) or (payload.content if payload else None) or (payload.user_input if payload else None)
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="message is required")
    return text.strip()


DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


@app.get("/")
def read_index() -> FileResponse:
    return FileResponse(DIST / "index.html" if (DIST / "index.html").exists() else Path(__file__).with_name("index.html"))


@app.get("/sessions")
def list_sessions() -> list[dict[str, Any]]:
    return store.list_sessions()


@app.post("/sessions")
def create_session(payload: SessionCreateRequest) -> dict[str, Any]:
    session = store.create_session(payload.title)
    return session


@app.get("/sessions/{session_id}/messages")
def get_messages(session_id: str, keyword: str | None = Query(default=None, description="按消息内容关键词筛选")) -> list[dict[str, Any]]:
    return store.get_messages(session_id, keyword=keyword)


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str) -> dict[str, Any]:
    deleted = store.delete_session(session_id)
    return {"deleted": deleted, "session_id": session_id}


@app.post("/sessions/{session_id}/clear")
def clear_session(session_id: str) -> dict[str, Any]:
    if store.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail="session not found")
    store.clear_session(session_id)
    return {"session_id": session_id, "cleared": True}


@app.post("/chat")
def chat(payload: ChatRequest) -> dict[str, Any]:
    message = _extract_message(payload)
    session_id = payload.session_id

    if not session_id or store.get_session(session_id) is None:
        session = store.create_session(title="新会话")
        session_id = session["id"]

    # 先取得历史作为模型上下文，不先写入用户消息
    history = store.get_messages(session_id)
    context = [{"role": item["role"], "content": item["content"]} for item in history]
    context.append({"role": "user", "content": message})

    reply = generate_reply(context, stream=False)
    store.add_turn(session_id, message, reply)

    return {
        "session_id": session_id,
        "reply": reply,
        "messages": store.get_messages(session_id),
    }


@app.get("/chat/stream")
async def chat_stream(session_id: str | None = Query(default=None), message: str | None = Query(default=None)) -> StreamingResponse:
    if not message or not message.strip():
        raise HTTPException(status_code=400, detail="message is required")

    if not session_id or store.get_session(session_id) is None:
        session = store.create_session(title="新会话")
        session_id = session["id"]

    text = message.strip()
    history = store.get_messages(session_id)
    context = [{"role": item["role"], "content": item["content"]} for item in history]
    context.append({"role": "user", "content": text})

    async def _generate() -> Iterable[str]:
        chunks: list[str] = []
        for token in generate_reply(context, stream=True):
            chunks.append(str(token))
            payload = json.dumps({"type": "token", "text": str(token)}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
        reply = "".join(chunks)
        store.add_turn(session_id, text, reply)
        yield f"data: {json.dumps({'type': 'done', 'reply': reply}, ensure_ascii=False)}\n\n"

    return StreamingResponse(_generate(), media_type="text/event-stream")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/agent")
def agent(payload: ChatRequest):
    question = _extract_message(payload)
    session_id = payload.session_id
    if session_id and not store.get_session(session_id):
        raise HTTPException(404, "会话不存在")
    history = store.get_messages(session_id) if session_id else []
    try:
        reply, steps, sources = run_agent(history, question)
    except APITimeoutError:
        raise HTTPException(503, "模型响应超时，请稍后重试")
    except Exception:
        raise HTTPException(502, "模型未返回有效回复，请检查服务配置后重试")
    if not session_id:
        session_id = store.create_session(question[:30])["id"]
    store.add_turn(session_id, question, reply)
    return {"session_id": session_id, "reply": reply, "steps": steps, "sources": sources}


# Preserve the original endpoints and expose the same API under /api for the SPA.
from fastapi.routing import APIRoute

for route in list(app.routes):
    if isinstance(route, APIRoute) and route.path != "/":
        app.add_api_route("/api" + route.path, route.endpoint, methods=route.methods,
                          include_in_schema=False)

if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def frontend_page(path: str):
    if path == "api" or path.startswith("api/") or not (DIST / "index.html").is_file():
        raise HTTPException(404, "页面不存在")
    return FileResponse(DIST / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)
