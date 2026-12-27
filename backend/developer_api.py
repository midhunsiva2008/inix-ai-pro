"""OpenAI-compatible (/v1) and Gemini-compatible (/v1beta) Developer API for INIX AI Pro."""

from __future__ import annotations

import hashlib
import json
import math
import os
import secrets
import time
import uuid
from typing import Any, Iterator

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from backend.auth import RateLimiter, hash_session_token
from backend.chat_engine import generate_conversational_reply
from backend.database import DatabaseUnavailableError, MongoAtlasDB
from backend.engine import InixEngine
from backend.image_gen import generate_ai_image
from backend.vision import analyze_and_prepare_photo

PUBLIC_MODELS: list[dict[str, Any]] = [
    {
        "id": "inix-pro-1",
        "object": "model",
        "created": 1766700000,
        "owned_by": "inix-ai",
        "display_name": "INIX Pro 1",
        "description": "Balanced casual conversation, math, coding Q&A, PyTorch routing & optional Gemini Vision.",
        "capabilities": ["chat", "streaming", "vision", "system_prompt"],
    },
    {
        "id": "inix-vision-1",
        "object": "model",
        "created": 1766700000,
        "owned_by": "inix-ai",
        "display_name": "INIX Vision 1",
        "description": "Multimodal image analysis (dominant colors, tone, lighting, orientation, optional Gemini Vision).",
        "capabilities": ["chat", "vision", "streaming"],
    },
    {
        "id": "inix-pytorch-cpu",
        "object": "model",
        "created": 1766700000,
        "owned_by": "inix-ai",
        "display_name": "INIX PyTorch CPU",
        "description": "Direct access to the custom 198K-parameter causal Transformer trained with PyTorch.",
        "capabilities": ["chat", "embeddings", "streaming"],
    },
    {
        "id": "inix-image-1",
        "object": "model",
        "created": 1766700000,
        "owned_by": "inix-ai",
        "display_name": "INIX Image 1",
        "description": "Free AI photo & artwork generation from text prompts (OpenAI /v1/images/generations).",
        "capabilities": ["image_generation"],
    },
]
MODEL_IDS = {m["id"] for m in PUBLIC_MODELS}


def _estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, int(math.ceil(len(text.split()) * 1.3)))


def _openai_error(status: int, message: str, err_type: str = "invalid_request_error", code: str = "bad_request") -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"message": message, "type": err_type, "code": code}},
    )


def _generate_api_key() -> tuple[str, str, str]:
    raw = "inix-sk-" + secrets.token_urlsafe(28)
    key_hash = hash_session_token(raw)
    prefix = raw[:14] + "..." + raw[-4:]
    return raw, key_hash, prefix


def _compute_embedding(text: str, engine: InixEngine, dims: int = 96) -> list[float]:
    """Compute a normalized vector using the PyTorch token embedding layer (or deterministic fallback)."""
    if engine.ready and engine.tokenizer is not None and engine.model is not None:
        import torch

        ids = engine.tokenizer.encode(text) or [engine.tokenizer.unk_id]
        with torch.no_grad():
            t = torch.tensor([ids[: engine.model.max_seq_len]], dtype=torch.long)
            vec = engine.model.token_embedding(t).mean(dim=1)[0].tolist()
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [round(float(v / norm), 6) for v in vec]

    # Deterministic fallback embedding if model unavailable
    vec = [0.0] * dims
    for word in text.lower().split():
        h = hashlib.sha256(word.encode("utf-8")).digest()
        for i in range(0, min(len(h), dims)):
            vec[i] += (h[i] - 127.5) / 127.5
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def _extract_api_key(request: Request, query_key: str | None = None) -> str | None:
    auth = request.headers.get("authorization", "").strip()
    if auth.lower().startswith("bearer "):
        candidate = auth[7:].strip()
        if candidate.startswith("inix-sk-"):
            return candidate
    for header in ("x-api-key", "x-goog-api-key"):
        val = request.headers.get(header, "").strip()
        if val:
            return val
    if query_key and query_key.strip():
        return query_key.strip()
    return None


def _parse_openai_messages(messages: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]], str | None]:
    """Extract latest user prompt, history, and optional base64 image from OpenAI messages."""
    history: list[dict[str, Any]] = []
    image_data_url: str | None = None
    last_user_text = ""

    for msg in messages:
        role = str(msg.get("role", "user")).lower()
        content = msg.get("content", "")
        text_parts: list[str] = []

        if isinstance(content, str):
            text_parts.append(content)
        elif isinstance(content, list):
            for part in content:
                if not isinstance(part, dict):
                    continue
                p_type = part.get("type")
                if p_type == "text":
                    text_parts.append(str(part.get("text", "")))
                elif p_type == "image_url":
                    url_obj = part.get("image_url", {})
                    url_str = url_obj.get("url", "") if isinstance(url_obj, dict) else str(url_obj)
                    if url_str.startswith("data:image/"):
                        image_data_url = url_str

        joined = " ".join(t.strip() for t in text_parts if t.strip()).strip()
        if role in {"user", "assistant"} and joined:
            history.append({"role": role, "content": joined})
        if role == "user":
            last_user_text = joined

    # Exclude the latest user message from history passed to generator
    if history and history[-1]["role"] == "user":
        history = history[:-1]

    return last_user_text, history[-12:], image_data_url


def _parse_gemini_contents(contents: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]], str | None]:
    """Extract latest user prompt, history, and optional inline image from Gemini contents."""
    history: list[dict[str, Any]] = []
    image_data_url: str | None = None
    last_user_text = ""

    for item in contents:
        role_raw = str(item.get("role", "user")).lower()
        role = "assistant" if role_raw == "model" else "user"
        parts = item.get("parts") or []
        text_parts: list[str] = []
        for part in parts:
            if not isinstance(part, dict):
                continue
            if "text" in part:
                text_parts.append(str(part["text"]))
            inline = part.get("inline_data") or part.get("inlineData")
            if isinstance(inline, dict) and inline.get("data"):
                mime = inline.get("mime_type") or inline.get("mimeType") or "image/jpeg"
                image_data_url = f"data:{mime};base64,{inline['data']}"
        joined = " ".join(t.strip() for t in text_parts if t.strip()).strip()
        if joined:
            history.append({"role": role, "content": joined})
        if role == "user":
            last_user_text = joined

    if history and history[-1]["role"] == "user":
        history = history[:-1]

    return last_user_text, history[-12:], image_data_url


class CreateKeyRequest(BaseModel):
    name: str = Field(default="My App Key", min_length=1, max_length=60)


class EmbeddingRequest(BaseModel):
    input: str | list[str]
    model: str = Field(default="inix-pytorch-cpu")


def build_developer_router(db: MongoAtlasDB, engine: InixEngine, get_current_user: Any) -> APIRouter:
    router = APIRouter()
    api_limiter = RateLimiter(max_requests=60, window_seconds=60)

    def _auth_api_key(request: Request, key_query: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
        raw_key = _extract_api_key(request, key_query)
        if not raw_key:
            raise HTTPException(
                status_code=401,
                detail="Missing API key. Pass Authorization: Bearer inix-sk-... or x-goog-api-key header.",
            )
        try:
            found = db.get_api_key_owner(hash_session_token(raw_key))
        except DatabaseUnavailableError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if not found:
            raise HTTPException(status_code=401, detail="Invalid or revoked API key.")
        key_info, user = found
        api_limiter.check(f"key:{key_info['id']}")
        return key_info, user

    # ===== Developer Key Management (Session Auth) =====

    @router.get("/api/developer/keys", tags=["Developer API"])
    def list_keys(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        try:
            keys = db.list_api_keys(current_user["id"])
        except DatabaseUnavailableError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"keys": keys, "models": PUBLIC_MODELS}

    @router.post("/api/developer/keys", status_code=201, tags=["Developer API"])
    def create_key(
        payload: CreateKeyRequest,
        current_user: dict[str, Any] = Depends(get_current_user),
    ) -> dict[str, Any]:
        raw_key, key_hash, prefix = _generate_api_key()
        try:
            meta = db.create_api_key(current_user["id"], payload.name, key_hash, prefix)
        except DatabaseUnavailableError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {
            "key": meta,
            "api_key": raw_key,
            "warning": "Copy this API key now — for security, it will not be shown again.",
        }

    @router.delete("/api/developer/keys/{key_id}", tags=["Developer API"])
    def delete_key(
        key_id: str,
        current_user: dict[str, Any] = Depends(get_current_user),
    ) -> dict[str, Any]:
        try:
            if not db.revoke_api_key(key_id, current_user["id"]):
                raise HTTPException(status_code=404, detail="API key not found.")
        except DatabaseUnavailableError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"ok": True}

    @router.get("/api/developer/usage", tags=["Developer API"])
    def usage_summary(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        try:
            return db.get_api_usage_summary(current_user["id"])
        except DatabaseUnavailableError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    # ===== OpenAI-Compatible API (/v1) =====

    @router.get("/v1/models", tags=["OpenAI-Compatible API"])
    def openai_list_models(request: Request, key: str | None = Query(default=None)) -> Any:
        try:
            _auth_api_key(request, key)
        except HTTPException as exc:
            return _openai_error(exc.status_code, str(exc.detail), "authentication_error", "invalid_api_key")
        return {"object": "list", "data": PUBLIC_MODELS}

    @router.get("/v1/models/{model_id}", tags=["OpenAI-Compatible API"])
    def openai_get_model(model_id: str, request: Request, key: str | None = Query(default=None)) -> Any:
        try:
            _auth_api_key(request, key)
        except HTTPException as exc:
            return _openai_error(exc.status_code, str(exc.detail), "authentication_error", "invalid_api_key")
        for m in PUBLIC_MODELS:
            if m["id"] == model_id:
                return m
        return _openai_error(404, f"The model '{model_id}' does not exist.", "invalid_request_error", "model_not_found")

    @router.post("/v1/chat/completions", tags=["OpenAI-Compatible API"])
    async def openai_chat_completions(request: Request, key: str | None = Query(default=None)) -> Any:
        try:
            key_info, user = _auth_api_key(request, key)
        except HTTPException as exc:
            return _openai_error(
                exc.status_code,
                str(exc.detail),
                "rate_limit_error" if exc.status_code == 429 else "authentication_error",
                "rate_limit_exceeded" if exc.status_code == 429 else "invalid_api_key",
            )

        try:
            body = await request.json()
        except Exception:
            return _openai_error(400, "Invalid JSON body.")

        model_id = str(body.get("model", "inix-pro-1")).strip() or "inix-pro-1"
        if model_id not in MODEL_IDS:
            model_id = "inix-pro-1"
        messages = body.get("messages")
        if not isinstance(messages, list) or not messages:
            return _openai_error(400, "'messages' must be a non-empty array.")

        stream = bool(body.get("stream", False))
        prompt, history, image_url = _parse_openai_messages(messages)
        if not prompt and not image_url:
            return _openai_error(400, "No user message text or image provided.")

        start = time.perf_counter()
        photo_doc = None
        photo_b64 = None
        if image_url:
            try:
                meta = analyze_and_prepare_photo(image_url, filename="api_image.jpg", source="upload", user_note=prompt)
                photo_doc = meta
                photo_b64 = meta.get("display_b64")
            except ValueError as exc:
                return _openai_error(400, str(exc))

        if model_id == "inix-pytorch-cpu" and not image_url and engine.ready:
            answer, _ = engine.generate_reply(prompt)
        else:
            answer, _ = generate_conversational_reply(
                message=prompt,
                engine=engine,
                user_name=user.get("name"),
                history=history,
                photo_doc=photo_doc,
                photo_b64=photo_b64,
            )

        latency_ms = (time.perf_counter() - start) * 1000
        prompt_tokens = _estimate_tokens(" ".join(m["content"] for m in history) + " " + prompt)
        completion_tokens = _estimate_tokens(answer)
        total_tokens = prompt_tokens + completion_tokens
        completion_id = f"chatcmpl-{uuid.uuid4().hex[:24]}"
        created = int(time.time())

        try:
            db.record_api_usage(
                key_id=key_info["id"],
                user_id=user["id"],
                endpoint="/v1/chat/completions",
                model=model_id,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=latency_ms,
            )
        except Exception:
            pass

        if stream:
            def event_stream() -> Iterator[str]:
                first_chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": model_id,
                    "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}],
                }
                yield f"data: {json.dumps(first_chunk)}\n\n"
                words = answer.split(" ")
                for idx, word in enumerate(words):
                    token = word if idx == 0 else " " + word
                    chunk = {
                        "id": completion_id,
                        "object": "chat.completion.chunk",
                        "created": created,
                        "model": model_id,
                        "choices": [{"index": 0, "delta": {"content": token}, "finish_reason": None}],
                    }
                    yield f"data: {json.dumps(chunk)}\n\n"
                end_chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": model_id,
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                }
                yield f"data: {json.dumps(end_chunk)}\n\n"
                yield "data: [DONE]\n\n"

            return StreamingResponse(event_stream(), media_type="text/event-stream")

        return {
            "id": completion_id,
            "object": "chat.completion",
            "created": created,
            "model": model_id,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": answer},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
            },
        }

    @router.post("/v1/embeddings", tags=["OpenAI-Compatible API"])
    async def openai_embeddings(
        payload: EmbeddingRequest,
        request: Request,
        key: str | None = Query(default=None),
    ) -> Any:
        try:
            key_info, user = _auth_api_key(request, key)
        except HTTPException as exc:
            return _openai_error(exc.status_code, str(exc.detail), "authentication_error", "invalid_api_key")

        start = time.perf_counter()
        inputs = [payload.input] if isinstance(payload.input, str) else list(payload.input)
        data = []
        prompt_tokens = 0
        for idx, text in enumerate(inputs[:32]):
            prompt_tokens += _estimate_tokens(text)
            data.append(
                {
                    "object": "embedding",
                    "embedding": _compute_embedding(text, engine),
                    "index": idx,
                }
            )
        latency_ms = (time.perf_counter() - start) * 1000
        try:
            db.record_api_usage(
                key_id=key_info["id"],
                user_id=user["id"],
                endpoint="/v1/embeddings",
                model="inix-pytorch-cpu",
                prompt_tokens=prompt_tokens,
                completion_tokens=0,
                latency_ms=latency_ms,
            )
        except Exception:
            pass
        return {
            "object": "list",
            "data": data,
            "model": "inix-pytorch-cpu",
            "usage": {"prompt_tokens": prompt_tokens, "total_tokens": prompt_tokens},
        }

    @router.post("/v1/images/generations", tags=["OpenAI-Compatible API"])
    async def openai_images_generations(
        request: Request,
        key: str | None = Query(default=None),
    ) -> Any:
        try:
            key_info, user = _auth_api_key(request, key)
        except HTTPException as exc:
            return _openai_error(exc.status_code, str(exc.detail), "authentication_error", "invalid_api_key")

        try:
            body = await request.json()
        except Exception:
            return _openai_error(400, "Invalid JSON body.")

        prompt = str(body.get("prompt", "")).strip()
        if not prompt:
            return _openai_error(400, "'prompt' is required.")
        size = str(body.get("size", "768x768"))

        start = time.perf_counter()
        try:
            meta, provider = generate_ai_image(prompt, size=size)
            saved = db.save_photo(user["id"], meta)
        except Exception as exc:
            return _openai_error(500, f"Image generation failed: {type(exc).__name__}")

        latency_ms = (time.perf_counter() - start) * 1000
        try:
            db.record_api_usage(
                key_id=key_info["id"],
                user_id=user["id"],
                endpoint="/v1/images/generations",
                model="inix-image-1",
                prompt_tokens=_estimate_tokens(prompt),
                completion_tokens=0,
                latency_ms=latency_ms,
            )
        except Exception:
            pass

        return {
            "created": int(time.time()),
            "provider": provider,
            "data": [
                {
                    "b64_json": meta["display_b64"],
                    "revised_prompt": prompt,
                    "photo_id": saved["id"],
                    "mime_type": "image/jpeg",
                }
            ],
        }

    # ===== Gemini-Compatible API (/v1beta) =====

    @router.get("/v1beta/models", tags=["Gemini-Compatible API"])
    def gemini_list_models(request: Request, key: str | None = Query(default=None)) -> Any:
        try:
            _auth_api_key(request, key)
        except HTTPException as exc:
            return JSONResponse(status_code=exc.status_code, content={"error": {"code": exc.status_code, "message": str(exc.detail), "status": "UNAUTHENTICATED"}})
        return {
            "models": [
                {
                    "name": f"models/{m['id']}",
                    "version": "1.0",
                    "displayName": m["display_name"],
                    "description": m["description"],
                    "supportedGenerationMethods": ["generateContent"],
                }
                for m in PUBLIC_MODELS
            ]
        }

    @router.post("/v1beta/models/{model_action:path}", tags=["Gemini-Compatible API"])
    async def gemini_generate_content(
        model_action: str,
        request: Request,
        key: str | None = Query(default=None),
    ) -> Any:
        if not model_action.endswith(":generateContent"):
            return JSONResponse(status_code=404, content={"error": {"code": 404, "message": "Endpoint must end with :generateContent", "status": "NOT_FOUND"}})
        model_id = model_action[: -len(":generateContent")] or "inix-pro-1"
        if model_id not in MODEL_IDS:
            model_id = "inix-pro-1"

        try:
            key_info, user = _auth_api_key(request, key)
        except HTTPException as exc:
            return JSONResponse(status_code=exc.status_code, content={"error": {"code": exc.status_code, "message": str(exc.detail), "status": "UNAUTHENTICATED"}})

        try:
            body = await request.json()
        except Exception:
            return JSONResponse(status_code=400, content={"error": {"code": 400, "message": "Invalid JSON body.", "status": "INVALID_ARGUMENT"}})

        contents = body.get("contents")
        if not isinstance(contents, list) or not contents:
            return JSONResponse(status_code=400, content={"error": {"code": 400, "message": "'contents' must be a non-empty list.", "status": "INVALID_ARGUMENT"}})

        prompt, history, image_url = _parse_gemini_contents(contents)
        if not prompt and not image_url:
            return JSONResponse(status_code=400, content={"error": {"code": 400, "message": "No text or inline image provided.", "status": "INVALID_ARGUMENT"}})

        start = time.perf_counter()
        photo_doc = None
        photo_b64 = None
        if image_url:
            try:
                meta = analyze_and_prepare_photo(image_url, filename="gemini_api_image.jpg", source="upload", user_note=prompt)
                photo_doc = meta
                photo_b64 = meta.get("display_b64")
            except ValueError as exc:
                return JSONResponse(status_code=400, content={"error": {"code": 400, "message": str(exc), "status": "INVALID_ARGUMENT"}})

        if model_id == "inix-pytorch-cpu" and not image_url and engine.ready:
            answer, _ = engine.generate_reply(prompt)
        else:
            answer, _ = generate_conversational_reply(
                message=prompt,
                engine=engine,
                user_name=user.get("name"),
                history=history,
                photo_doc=photo_doc,
                photo_b64=photo_b64,
            )

        latency_ms = (time.perf_counter() - start) * 1000
        prompt_tokens = _estimate_tokens(" ".join(m["content"] for m in history) + " " + prompt)
        completion_tokens = _estimate_tokens(answer)
        total_tokens = prompt_tokens + completion_tokens

        try:
            db.record_api_usage(
                key_id=key_info["id"],
                user_id=user["id"],
                endpoint=f"/v1beta/models/{model_id}:generateContent",
                model=model_id,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=latency_ms,
            )
        except Exception:
            pass

        return {
            "candidates": [
                {
                    "content": {"role": "model", "parts": [{"text": answer}]},
                    "finishReason": "STOP",
                    "index": 0,
                }
            ],
            "usageMetadata": {
                "promptTokenCount": prompt_tokens,
                "candidatesTokenCount": completion_tokens,
                "totalTokenCount": total_tokens,
            },
            "modelVersion": model_id,
        }

    return router
