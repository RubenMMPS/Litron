import asyncio
from datetime import datetime
import json
import os
import secrets
from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from ..push import DEFAULT_CONTACT, PushService
from ..voice import VoiceError
from . import scheduler
from ..briefing import build as build_briefing
from .hub import Hub
from .voice import MAX_AUDIO_BYTES, VoiceService

KEEPALIVE_SECONDS = 15
DEFAULT_WEB_PATH = "web/build/client"
IMMUTABLE = "public, max-age=31536000, immutable"


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    session: str | None = None
    voice: bool = False


class ConfirmRequest(BaseModel):
    allow: bool


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=8000)


class SubscriptionRequest(BaseModel):
    endpoint: str = Field(min_length=1, max_length=2000)
    keys: dict[str, str]


class EndpointRequest(BaseModel):
    endpoint: str = Field(min_length=1, max_length=2000)


class TitleRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)


def sse(event):
    return f"event: {event['type']}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"


def summarize_session(item):
    return {"id": item["id"], "title": item["title"], "turns": len(item["turns"]), "updated": item["updated"]}


def web_directory(config, base_dir):
    settings = config.get("server") or {}
    folder = Path(base_dir) / settings.get("web_path", DEFAULT_WEB_PATH)
    return folder if (folder / "index.html").is_file() else None


def mount_web(app, folder):
    root = folder.resolve()
    index = root / "index.html"

    @app.get("/{path:path}", include_in_schema=False)
    def web(path: str, request: Request):
        if path:
            target = (root / path).resolve()
            if root in target.parents and target.is_file():
                cache = IMMUTABLE if path.startswith("assets/") else "no-cache"
                return FileResponse(target, headers={"Cache-Control": cache})
        if "text/html" in request.headers.get("accept", ""):
            return FileResponse(index, headers={"Cache-Control": "no-cache"})
        raise HTTPException(404, "no encontrado")


def create_app(config, base_dir, token=None, hub=None, voice=None, push=None):
    hub = hub or Hub(config, base_dir)
    token = token or os.environ.get("LITRON_TOKEN") or ""
    settings = config.get("server") or {}
    sessions = hub.root.sessions
    voice = voice or VoiceService(config.get("voice"), base_dir, hub.root.vault)
    push = push or PushService(
        Path(base_dir) / settings.get("push_path", "push"), settings.get("push_contact", DEFAULT_CONTACT)
    )
    reminders = hub.root.resources.reminders

    def briefing_now(now=None):
        return build_briefing(hub.root.vault, hub.root.projects, reminders, now)

    briefing_schedule = None
    if settings.get("briefing_time"):
        briefing_schedule = {
            "build": briefing_now,
            "state_file": Path(base_dir) / settings.get("push_path", "push") / "briefing_last.txt",
            "at": datetime.strptime(settings["briefing_time"], "%H:%M").time(),
        }

    @asynccontextmanager
    async def lifespan(app):
        task = None
        if push.available():
            task = asyncio.create_task(
                scheduler.run(reminders, push, settings.get("reminder_check_seconds", 30), briefing_schedule)
            )
        yield
        if task:
            task.cancel()
        hub.close()

    app = FastAPI(title="Litron", lifespan=lifespan)
    app.state.hub = hub
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get("cors_origins", []),
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    def require_token(authorization: str = Header(default="")):
        scheme, _, value = authorization.partition(" ")
        valid = bool(token) and scheme.lower() == "bearer" and secrets.compare_digest(value.encode(), token.encode())
        if not valid:
            raise HTTPException(401, "token inválido", headers={"WWW-Authenticate": "Bearer"})

    router = APIRouter(dependencies=[Depends(require_token)])

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @router.get("/status")
    def status():
        names = [entry["name"] for entry in config["models"]]
        return {
            "models": names,
            "active": hub.root.resources.active_model or names[0],
            "mcp": hub.root.mcp.status,
            "busy": hub.busy(),
        }

    @router.post("/chat")
    async def chat(body: ChatRequest):
        try:
            agent = hub.open(body.session)
        except (FileNotFoundError, ValueError):
            raise HTTPException(404, "conversación no encontrada")
        loop = asyncio.get_running_loop()
        queue = asyncio.Queue()

        def push(event):
            loop.call_soon_threadsafe(queue.put_nowait, event)

        queued = hub.busy()

        async def events():
            yield sse({"type": "session", "id": agent.session_id})
            if queued:
                yield sse({"type": "queued"})
            hub.start(agent, body.message, body.voice, push)
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), KEEPALIVE_SECONDS)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
                    continue
                if event is None:
                    break
                yield sse(event)

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @router.post("/confirm/{ident}")
    def confirm(ident: str, body: ConfirmRequest):
        if not hub.answer(ident, body.allow):
            raise HTTPException(404, "confirmación no encontrada o caducada")
        return {"ok": True}

    @router.get("/sessions")
    def list_sessions():
        return [summarize_session(item) for item in sessions.list()]

    @router.get("/sessions/search")
    def search_sessions(q: str):
        return sessions.search(q)

    @router.get("/sessions/{session_id}")
    def get_session(session_id: str):
        try:
            data = sessions.load(session_id)
        except ValueError:
            data = None
        if data is None:
            raise HTTPException(404, "conversación no encontrada")
        turns = [
            {key: turn.get(key) for key in ("time", "user", "reply", "model", "tools")} for turn in data["turns"]
        ]
        return {**summarize_session(data), "summarized": bool(data["summary"]), "history": turns}

    @router.patch("/sessions/{session_id}")
    def rename_session(session_id: str, body: TitleRequest):
        try:
            data = sessions.load(session_id)
        except ValueError:
            data = None
        if data is None:
            raise HTTPException(404, "conversación no encontrada")
        sessions.set_title(session_id, body.title.strip())
        return {"ok": True}

    @router.delete("/sessions/{session_id}")
    def delete_session(session_id: str):
        try:
            deleted = sessions.delete(session_id)
        except ValueError:
            deleted = False
        if not deleted:
            raise HTTPException(404, "conversación no encontrada")
        hub.forget(session_id)
        return {"ok": True}

    @router.get("/notes")
    def list_notes():
        return hub.root.vault.list_notes()

    @router.get("/notes/{name:path}")
    def read_note(name: str):
        try:
            return {"name": name, "content": hub.root.vault.read(name)}
        except FileNotFoundError:
            raise HTTPException(404, "nota no encontrada")
        except ValueError as error:
            raise HTTPException(400, str(error))

    @router.get("/projects")
    def projects():
        return {"summary": hub.root.projects.summary()}

    @router.get("/tools")
    def tools():
        return [
            {"name": spec["function"]["name"], "description": spec["function"]["description"]}
            for spec in hub.root.tools
        ]

    @router.get("/voice/status")
    def voice_status():
        return {"available": voice.available()}

    @router.post("/voice/transcribe")
    async def voice_transcribe(request: Request):
        data = await request.body()
        if not data:
            raise HTTPException(400, "audio vacío")
        if len(data) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "audio demasiado largo")
        try:
            text = await run_in_threadpool(voice.transcribe, data)
        except VoiceError as error:
            raise HTTPException(503, str(error))
        except Exception as error:
            raise HTTPException(422, f"no pude procesar el audio: {error}")
        return {"text": text}

    @router.post("/voice/speak")
    async def voice_speak(body: SpeakRequest):
        try:
            audio = await run_in_threadpool(voice.synthesize, body.text)
        except VoiceError as error:
            raise HTTPException(503, str(error))
        if audio is None:
            return Response(status_code=204)
        return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})

    def require_push():
        if not push.available():
            raise HTTPException(503, "Faltan las librerías de notificaciones. Instálalas con: pip install -r requirements-server.txt")

    @router.get("/push/key")
    def push_key():
        require_push()
        return {"key": push.public_key()}

    @router.post("/push/subscribe")
    def push_subscribe(body: SubscriptionRequest):
        require_push()
        try:
            push.subscribe(body.model_dump())
        except ValueError as error:
            raise HTTPException(400, str(error))
        return {"ok": True}

    @router.post("/push/unsubscribe")
    def push_unsubscribe(body: EndpointRequest):
        push.unsubscribe(body.endpoint)
        return {"ok": True}

    @router.post("/push/test")
    async def push_test():
        require_push()
        if push.count() == 0:
            raise HTTPException(409, "No hay ningún dispositivo con notificaciones activadas")
        sent = await run_in_threadpool(push.send, "Litron", "Las notificaciones funcionan.")
        return {"sent": sent}

    @router.get("/briefing")
    def briefing():
        return briefing_now()

    @router.get("/reminders")
    def list_reminders():
        return [
            {"when": entry["when"].strftime("%Y-%m-%d %H:%M"), "text": entry["text"]} for entry in reminders.pending()
        ]

    app.include_router(router)
    web = web_directory(config, base_dir)
    app.state.web = web
    if web is not None:
        mount_web(app, web)
    return app
