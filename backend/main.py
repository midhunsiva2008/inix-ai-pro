"""FastAPI server for INIX AI Pro (Claude-style UI, Camera, Photo Search, Casual Chat & MongoDB Atlas)."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.auth import (
    RateLimiter,
    clear_session_cookie,
    client_ip,
    extract_token,
    generate_session_token,
    hash_password,
    hash_session_token,
    normalize_email,
    pick_avatar_color,
    public_user,
    set_session_cookie,
    validate_email,
    validate_name,
    validate_password,
    verify_password,
)
from backend.chat_engine import (
    detect_photo_search_query,
    generate_conversational_reply,
)
from backend.database import (
    DatabaseUnavailableError,
    DuplicateEmailError,
    MongoAtlasDB,
)
from backend.developer_api import build_developer_router
from backend.engine import InixEngine
from backend.image_gen import detect_image_gen_prompt, generate_ai_image
from backend.vision import LANGUAGE_NAMES, analyze_and_prepare_photo, probe_ai_providers

FRONTEND_DIR = ROOT_DIR / "frontend"
MAX_MESSAGE_LENGTH = 2000
SESSION_TTL_DAYS = max(1, int(os.getenv("INIX_SESSION_DAYS", "14")))

app = FastAPI(
    title="INIX AI Pro API",
    description=(
        "Claude-inspired AI chatbot with live camera capture, photo analysis & search, "
        "casual conversation, PyTorch CPU engine, and MongoDB Atlas persistence."
    ),
    version="2.0.0",
)

_default_origins = "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:8001,http://localhost:8001,http://127.0.0.1:5500,http://localhost:5500"
allowed_origins = [
    origin.strip()
    for origin in os.getenv("INIX_ALLOWED_ORIGINS", _default_origins).split(",")
    if origin.strip() and origin.strip() != "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "x-api-key", "x-goog-api-key"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next: Any) -> Response:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    path = request.url.path.lower()
    if path.startswith("/app") and (
        path.endswith("/") or path.endswith(".html") or path.endswith(".css") or path.endswith(".js")
    ):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response


login_limiter = RateLimiter(max_requests=20, window_seconds=60)
register_limiter = RateLimiter(max_requests=10, window_seconds=60)

engine = InixEngine()
db = MongoAtlasDB()


# --- Schemas ---


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New chat", max_length=80)


class ConversationRenameRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=80)


class PhotoUploadRequest(BaseModel):
    image_data_url: str = Field(..., min_length=32)
    filename: str = Field(default="photo.jpg", max_length=120)
    source: str = Field(default="upload", max_length=16)
    note: str = Field(default="", max_length=300)


class PhotoGenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=500)
    size: str = Field(default="768x768", max_length=16)


class ChatRequest(BaseModel):
    message: str = Field(default="", max_length=MAX_MESSAGE_LENGTH)
    conversation_id: str | None = Field(default=None, max_length=64)
    image_data_url: str | None = Field(default=None)
    image_filename: str = Field(default="photo.jpg", max_length=120)
    image_source: str = Field(default="upload", max_length=16)
    photo_id: str | None = Field(default=None, max_length=64)
    language: str = Field(default="en-US", max_length=16)


def _auto_title(message: str, has_photo: bool = False) -> str:
    cleaned = " ".join(message.strip().split())
    if not cleaned and has_photo:
        return "Photo analysis"
    return cleaned if len(cleaned) <= 44 else cleaned[:41].rstrip() + "..."


def _compact_photo_ref(photo: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": photo["id"],
        "filename": photo["filename"],
        "source": photo["source"],
        "orientation": photo["orientation"],
        "lighting": photo["lighting"],
        "tone": photo["tone"],
        "dominant_colors": photo["dominant_colors"],
        "tags": photo["tags"],
        "caption": photo["caption"],
        "width": photo["width"],
        "height": photo["height"],
        "thumb_data_url": photo.get("thumb_data_url"),
    }


def get_current_user(request: Request) -> dict[str, Any]:
    token = extract_token(request)
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        user = db.get_session_user(hash_session_token(token))
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if not user:
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")
    return user


if FRONTEND_DIR.exists():
    app.mount("/app", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


@app.get("/")
def root(request: Request) -> Any:
    accept = request.headers.get("accept", "")
    if "text/html" in accept and "application/json" not in accept:
        return RedirectResponse(url="/app/")
    return {
        "name": "INIX AI Pro",
        "version": "2.0.0",
        "status": "online" if engine.ready else "degraded",
        "vision_cloud_enabled": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "database": db.status(),
        "ui_url": "/app/",
        "login_url": "/app/login.html",
        "developers_url": "/app/developers.html",
        "openai_base_url": "/v1",
        "gemini_base_url": "/v1beta",
        "docs_url": "/docs",
    }


@app.get("/developers")
def developers_redirect() -> RedirectResponse:
    return RedirectResponse(url="/app/developers.html")


@app.get("/health/ai")
def health_ai() -> dict[str, Any]:
    """Safe diagnostic check showing which AI providers are reachable from this server."""
    return probe_ai_providers()


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "healthy" if engine.ready else "unhealthy",
        "model_loaded": engine.ready,
        "model": engine.model_name,
        "vision_cloud_enabled": bool(os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GROQ_API_KEY", "").strip()),
        "image_gen_enabled": True,
        "languages": LANGUAGE_NAMES,
        "metadata": engine.metadata,
        "database": db.status(),
        "error": engine.load_error,
    }


# --- Auth ---


@app.post("/api/auth/register", status_code=201)
def register(payload: RegisterRequest, request: Request, response: Response) -> dict[str, Any]:
    register_limiter.check(f"reg:{client_ip(request)}")
    try:
        name = validate_name(payload.name)
        email = validate_email(payload.email)
        password = validate_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        user = db.create_user(
            name=name,
            email=email,
            password_hash=hash_password(password),
            avatar_color=pick_avatar_color(email),
        )
        token = generate_session_token()
        db.create_session(user["id"], hash_session_token(token), ttl_days=SESSION_TTL_DAYS)
    except DuplicateEmailError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    set_session_cookie(response, request, token, ttl_days=SESSION_TTL_DAYS)
    return {"user": public_user(user), "token": token, "database": db.status()}


@app.post("/api/auth/login")
def login(payload: LoginRequest, request: Request, response: Response) -> dict[str, Any]:
    login_limiter.check(f"login:{client_ip(request)}")
    email = normalize_email(payload.email)
    try:
        user = db.get_user_by_email(email)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    try:
        db.update_last_login(user["id"])
        token = generate_session_token()
        db.create_session(user["id"], hash_session_token(token), ttl_days=SESSION_TTL_DAYS)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    set_session_cookie(response, request, token, ttl_days=SESSION_TTL_DAYS)
    return {"user": public_user(user), "token": token, "database": db.status()}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response) -> dict[str, Any]:
    token = extract_token(request)
    if token:
        try:
            db.delete_session(hash_session_token(token))
        except DatabaseUnavailableError:
            pass
    clear_session_cookie(response)
    return {"ok": True}


@app.get("/api/auth/me")
def me(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    try:
        stats = db.get_user_stats(current_user["id"])
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "user": public_user(current_user),
        "stats": stats,
        "database": db.status(),
        "model": {
            "name": engine.model_name,
            "vision_cloud_enabled": bool(os.getenv("GEMINI_API_KEY", "").strip()),
            **engine.metadata,
        },
    }


# --- Conversations ---


@app.get("/api/conversations")
def list_conversations(
    q: str | None = Query(default=None, max_length=100),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        return {"conversations": db.list_conversations(current_user["id"], search=q)}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/api/conversations", status_code=201)
def create_conversation(
    payload: ConversationCreateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        return {"conversation": db.create_conversation(current_user["id"], title=payload.title)}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/conversations/{conversation_id}")
def get_conversation_detail(
    conversation_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        conv = db.get_conversation(conversation_id, current_user["id"])
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        return {
            "conversation": conv,
            "messages": db.list_messages(conversation_id, current_user["id"]),
        }
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.patch("/api/conversations/{conversation_id}")
def rename_conversation(
    conversation_id: str,
    payload: ConversationRenameRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    clean_title = " ".join(payload.title.strip().split())
    if not clean_title:
        raise HTTPException(status_code=400, detail="Title cannot be empty.")
    try:
        conv = db.rename_conversation(conversation_id, current_user["id"], clean_title)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"conversation": conv}


@app.delete("/api/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        if not db.delete_conversation(conversation_id, current_user["id"]):
            raise HTTPException(status_code=404, detail="Conversation not found.")
        return {"ok": True}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.delete("/api/conversations")
def clear_all_conversations(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        return {"ok": True, "deleted": db.delete_all_conversations(current_user["id"])}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# --- Photos (Camera & Photo Search) ---


@app.get("/api/photos")
def list_photos(
    q: str | None = Query(default=None, max_length=120),
    source: str | None = Query(default=None, max_length=16),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        items = db.list_photos(current_user["id"], search=q, source=source)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"photos": items}


@app.post("/api/photos", status_code=201)
def upload_photo(
    payload: PhotoUploadRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        meta = analyze_and_prepare_photo(
            data_url=payload.image_data_url,
            filename=payload.filename,
            source=payload.source,
            user_note=payload.note,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    try:
        saved = db.save_photo(current_user["id"], meta)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"photo": saved}


@app.get("/api/photos/{photo_id}")
def get_photo_detail(
    photo_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        photo = db.get_photo(photo_id, current_user["id"], include_full=True)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found.")
    return {"photo": photo}


@app.post("/api/images/generate", status_code=201)
def generate_image_endpoint(
    payload: PhotoGenerateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        meta, provider = generate_ai_image(payload.prompt, size=payload.size)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    try:
        saved = db.save_photo(current_user["id"], meta)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {
        "photo": {**saved, "image_data_url": meta["image_data_url"], "prompt": meta.get("prompt", payload.prompt)},
        "provider": provider,
    }


@app.delete("/api/photos/{photo_id}")
def delete_photo(
    photo_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        if not db.delete_photo(photo_id, current_user["id"]):
            raise HTTPException(status_code=404, detail="Photo not found.")
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"ok": True}


# --- Chat (Casual + Camera/Photo + Photo Search + PyTorch) ---


@app.post("/api/chat")
def persistent_chat(
    payload: ChatRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    message = payload.message.strip()
    has_image = bool(payload.image_data_url)
    has_photo_ref = bool(payload.photo_id)
    if not message and not has_image and not has_photo_ref:
        raise HTTPException(status_code=400, detail="Please enter a message or attach a photo.")

    uid = current_user["id"]
    photo_saved: dict[str, Any] | None = None
    photo_b64: str | None = None
    matched_photos: list[dict[str, Any]] | None = None
    generated_photo: dict[str, Any] | None = None
    generated_provider: str | None = None
    language = (payload.language or "en-US").strip()[:16]

    try:
        # Resolve conversation
        if payload.conversation_id:
            conv = db.get_conversation(payload.conversation_id, uid)
            if not conv:
                raise HTTPException(status_code=404, detail="Conversation not found.")
            if conv["message_count"] == 0 and conv["title"] == "New chat":
                conv = (
                    db.rename_conversation(conv["id"], uid, _auto_title(message, has_image or has_photo_ref))
                    or conv
                )
        else:
            conv = db.create_conversation(
                uid, title=_auto_title(message, has_image or has_photo_ref)
            )

        history = db.list_messages(conv["id"], uid, limit=16)

        # Case A: new image uploaded or snapped via camera
        if has_image and payload.image_data_url:
            try:
                meta = analyze_and_prepare_photo(
                    data_url=payload.image_data_url,
                    filename=payload.image_filename,
                    source=payload.image_source,
                    user_note=message,
                )
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            photo_b64 = meta.get("display_b64")
            photo_saved = db.save_photo(uid, meta, conversation_id=conv["id"])

        # Case B: asking about an existing photo from the Photo Search gallery
        elif has_photo_ref and payload.photo_id:
            existing = db.get_photo(payload.photo_id, uid, include_full=True)
            if not existing:
                raise HTTPException(status_code=404, detail="Photo not found.")
            full_url = existing.get("image_data_url") or ""
            if "," in full_url:
                photo_b64 = full_url.split(",", 1)[1]
            photo_saved = existing

        # Case C: natural-language AI photo generation or photo search inside chat
        else:
            gen_prompt = detect_image_gen_prompt(message)
            if gen_prompt is not None:
                meta, generated_provider = generate_ai_image(gen_prompt, size="768x768")
                saved_gen = db.save_photo(uid, meta, conversation_id=conv["id"])
                generated_photo = {**saved_gen, "prompt": gen_prompt}
                matched_photos = [_compact_photo_ref(saved_gen)]
            else:
                search_q = detect_photo_search_query(message)
                if search_q is not None:
                    found = db.list_photos(uid, search=search_q, limit=12)
                    matched_photos = [_compact_photo_ref(p) for p in found]

        user_photo_ref = _compact_photo_ref(photo_saved) if photo_saved else None
        display_user_text = message or ("Explain this photo" if user_photo_ref else "")

        user_msg = db.add_message(
            conv["id"],
            uid,
            "user",
            display_user_text,
            photo=user_photo_ref,
        )

        answer, pipeline = generate_conversational_reply(
            message=message,
            engine=engine,
            user_name=current_user.get("name"),
            history=history,
            photo_doc=photo_saved,
            photo_b64=photo_b64,
            matched_photos=matched_photos if generated_photo is None else None,
            language=language,
            generated_photo=generated_photo,
            generated_provider=generated_provider,
        )

        assistant_msg = db.add_message(
            conv["id"],
            uid,
            "assistant",
            answer,
            model=engine.model_name,
            pipeline=pipeline,
            matched_photos=matched_photos,
        )
        updated_conv = db.get_conversation(conv["id"], uid) or conv
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {
        "conversation": updated_conv,
        "user_message": user_msg,
        "assistant_message": assistant_msg,
        "photo": user_photo_ref,
        "matched_photos": matched_photos,
        "model": engine.model_name,
        "pipeline": pipeline,
    }


# --- Mount OpenAI-compatible (/v1) & Gemini-compatible (/v1beta) Developer API ---
app.include_router(build_developer_router(db=db, engine=engine, get_current_user=get_current_user))
