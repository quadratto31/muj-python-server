import asyncio
import json
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect


class ConnectionManager:
    def __init__(self) -> None:
        self.active: List[Dict[str, Any]] = []
        self.loop: Optional[asyncio.AbstractEventLoop] = None

    async def connect(self, ws: WebSocket, username: str) -> None:
        await ws.accept()
        self.loop = asyncio.get_running_loop()
        self.active.append({"ws": ws, "username": username})

    def disconnect(self, ws: WebSocket) -> None:
        self.active = [c for c in self.active if c["ws"] is not ws]

    async def broadcast(self, event_type: str, payload: Dict[str, Any]) -> None:
        msg = json.dumps({"type": event_type, "data": payload}, ensure_ascii=False, default=str)
        dead: List[WebSocket] = []
        for conn in list(self.active):
            try:
                await conn["ws"].send_text(msg)
            except Exception:
                dead.append(conn["ws"])
        for d in dead:
            self.disconnect(d)

    def emit_from_sync(self, event_type: str, payload: Dict[str, Any]) -> None:
        if self.loop and self.loop.is_running() and self.active:
            try:
                asyncio.run_coroutine_threadsafe(self.broadcast(event_type, payload), self.loop)
            except Exception:
                pass


WS_MANAGER = ConnectionManager()


def register_realtime(app, ctx: Dict[str, Any]) -> ConnectionManager:
    router = APIRouter()
    verify_session = ctx["verify_session"]
    STATE = ctx["STATE"]
    save_state = ctx["save_state"]
    now_iso = ctx["now_iso"]

    @router.websocket("/ws/live")
    async def ws_live(websocket: WebSocket):
        token = websocket.cookies.get("vg_session") or websocket.query_params.get("token", "")
        sess = verify_session(token) if token else None
        username = sess["username"] if sess else "guest"
        await WS_MANAGER.connect(websocket, username)
        await websocket.send_text(json.dumps({
            "type": "hello",
            "data": {"node_id": ctx["NODE_ID"], "username": username, "online_count": len(WS_MANAGER.active)},
        }))
        await WS_MANAGER.broadcast("presence", {"online_count": len(WS_MANAGER.active), "users": sorted({c["username"] for c in WS_MANAGER.active})})

        try:
            while True:
                raw = await websocket.receive_text()
                try:
                    msg = json.loads(raw)
                except Exception:
                    continue
                mtype = msg.get("type")
                data = msg.get("data") or {}

                if mtype == "chat" and username != "guest":
                    txt = str(data.get("text") or "").strip()
                    if txt:
                        entry = {"id": f"m_{len(STATE.get('chat_messages', []))+1}", "sender": username, "text": txt, "at": now_iso()}
                        STATE.setdefault("chat_messages", []).append(entry)
                        STATE["chat_messages"] = STATE["chat_messages"][-100:]
                        save_state(STATE, sync_hf=False)
                        await WS_MANAGER.broadcast("chat", entry)

                elif mtype == "doc_edit" and username != "guest":
                    doc_id = data.get("id")
                    for d in STATE.get("docs_notes", []):
                        if d["id"] == doc_id:
                            d["title"] = str(data.get("title", d["title"]))
                            d["content"] = str(data.get("content", d["content"]))
                            d["updated_at"] = now_iso()
                            break
                    await WS_MANAGER.broadcast("doc_edit", {"id": doc_id, "title": data.get("title"), "content": data.get("content"), "editor": username})

                elif mtype == "ping":
                    await websocket.send_text(json.dumps({"type": "pong", "data": {"online_count": len(WS_MANAGER.active)}}))

        except WebSocketDisconnect:
            WS_MANAGER.disconnect(websocket)
            await WS_MANAGER.broadcast("presence", {"online_count": len(WS_MANAGER.active), "users": sorted({c["username"] for c in WS_MANAGER.active})})

    app.include_router(router)
    return WS_MANAGER
