"""MongoDB Atlas database repository for INIX AI Pro."""

from __future__ import annotations

import os
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

try:
    from bson import ObjectId
    from bson.errors import InvalidId
    from pymongo import ASCENDING, DESCENDING, MongoClient
    from pymongo.errors import DuplicateKeyError, PyMongoError

    PYMONGO_AVAILABLE = True
except ImportError:
    PYMONGO_AVAILABLE = False
    ObjectId = None  # type: ignore[assignment]
    InvalidId = Exception  # type: ignore[assignment]
    DuplicateKeyError = Exception  # type: ignore[assignment]
    PyMongoError = Exception  # type: ignore[assignment]


class DuplicateEmailError(Exception):
    """Raised when registering an email that already exists."""


class DatabaseUnavailableError(Exception):
    """Raised when MongoDB Atlas is not configured or unreachable."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime | str | None) -> str | None:
    if dt is None:
        return None
    if isinstance(dt, str):
        return dt
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _oid(raw_id: str) -> Any:
    if not PYMONGO_AVAILABLE or ObjectId is None:
        return None
    try:
        return ObjectId(raw_id)
    except (InvalidId, TypeError, ValueError):
        return None


def _doc_user(doc: dict[str, Any], include_password: bool = False) -> dict[str, Any]:
    out = {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "email": doc["email"],
        "role": doc.get("role", "user"),
        "avatar_color": doc.get("avatar_color", "#2563eb"),
        "created_at": _iso(doc.get("created_at")),
        "last_login_at": _iso(doc.get("last_login_at")),
    }
    if include_password:
        out["password_hash"] = doc["password_hash"]
    return out


def _doc_conversation(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(doc["_id"]),
        "user_id": str(doc["user_id"]),
        "title": doc.get("title", "New chat"),
        "message_count": int(doc.get("message_count", 0)),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def _doc_message(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(doc["_id"]),
        "conversation_id": str(doc["conversation_id"]),
        "role": doc["role"],
        "content": doc["content"],
        "model": doc.get("model"),
        "pipeline": doc.get("pipeline"),
        "photo": doc.get("photo"),
        "matched_photos": doc.get("matched_photos"),
        "created_at": _iso(doc.get("created_at")),
    }


def _doc_photo(doc: dict[str, Any], include_full: bool = False) -> dict[str, Any]:
    out = {
        "id": str(doc["_id"]),
        "user_id": str(doc["user_id"]),
        "conversation_id": doc.get("conversation_id"),
        "filename": doc.get("filename", "photo.jpg"),
        "source": doc.get("source", "upload"),
        "mime_type": doc.get("mime_type", "image/jpeg"),
        "width": doc.get("width", 0),
        "height": doc.get("height", 0),
        "file_size": doc.get("file_size", 0),
        "orientation": doc.get("orientation", "square"),
        "lighting": doc.get("lighting", "balanced"),
        "tone": doc.get("tone", "neutral"),
        "contrast": doc.get("contrast", "medium contrast"),
        "brightness": doc.get("brightness", 128),
        "dominant_colors": doc.get("dominant_colors", []),
        "tags": doc.get("tags", []),
        "caption": doc.get("caption", ""),
        "thumb_data_url": doc.get("thumb_data_url"),
        "created_at": _iso(doc.get("created_at")),
    }
    if include_full:
        out["image_data_url"] = doc.get("image_data_url")
    return out


class MongoAtlasDB:
    """Dedicated MongoDB Atlas (or local MongoDB) repository."""

    def __init__(self, uri: str | None = None, db_name: str | None = None) -> None:
        self.mongodb_uri = (uri if uri is not None else os.getenv("MONGODB_URI", "")).strip()
        self.db_name = (
            db_name if db_name is not None else os.getenv("MONGODB_DB", "inix_ai_pro")
        ).strip() or "inix_ai_pro"

        self._lock = threading.RLock()
        self._client: Any = None
        self._db: Any = None
        self.connected = False
        self.last_error: str | None = None
        self.connect()

    def connect(self) -> bool:
        with self._lock:
            # Reload URI dynamically if .env was populated after startup
            if not self.mongodb_uri:
                load_dotenv(ROOT_DIR / ".env", override=False)
                self.mongodb_uri = os.getenv("MONGODB_URI", "").strip()

            if not self.mongodb_uri:
                self.connected = False
                self.last_error = (
                    "MONGODB_URI is not set. Run 'python setup_mongodb.py' or add it to .env."
                )
                return False

            if not PYMONGO_AVAILABLE:
                self.connected = False
                self.last_error = (
                    "pymongo is not installed. Run: pip install -r requirements.txt"
                )
                return False

            try:
                client = MongoClient(
                    self.mongodb_uri,
                    serverSelectionTimeoutMS=6000,
                    connectTimeoutMS=6000,
                    tz_aware=True,
                )
                client.admin.command("ping")
                db = client[self.db_name]

                # Ensure idempotent indexes for auth & chat history
                db.users.create_index([("email", ASCENDING)], unique=True)
                db.sessions.create_index([("token_hash", ASCENDING)], unique=True)
                db.sessions.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
                db.conversations.create_index(
                    [("user_id", ASCENDING), ("updated_at", DESCENDING)]
                )
                db.messages.create_index(
                    [("conversation_id", ASCENDING), ("created_at", ASCENDING)]
                )
                db.messages.create_index([("user_id", ASCENDING)])
                db.photos.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
                db.photos.create_index([("user_id", ASCENDING), ("tags", ASCENDING)])
                db.api_keys.create_index([("key_hash", ASCENDING)], unique=True)
                db.api_keys.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
                db.api_usage.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
                db.api_usage.create_index([("created_at", ASCENDING)], expireAfterSeconds=2592000)

                self._client = client
                self._db = db
                self.connected = True
                self.last_error = None
                return True
            except Exception as exc:
                self._client = None
                self._db = None
                self.connected = False
                # Never leak connection strings or credentials in errors
                self.last_error = f"MongoDB Atlas connection failed: {type(exc).__name__}"
                return False

    def _db_ready(self) -> Any:
        with self._lock:
            if not self.connected or self._db is None:
                self.connect()
            if not self.connected or self._db is None:
                raise DatabaseUnavailableError(
                    self.last_error or "MongoDB Atlas is not connected."
                )
            return self._db

    def status(self) -> dict[str, Any]:
        is_atlas = self.mongodb_uri.startswith("mongodb+srv://")
        return {
            "connected": self.connected,
            "backend": "mongodb_atlas" if is_atlas else "mongodb",
            "db_name": self.db_name,
            "mongodb_configured": bool(self.mongodb_uri),
            "pymongo_available": PYMONGO_AVAILABLE,
            "error": self.last_error,
        }

    # --- Users ---

    def create_user(
        self, name: str, email: str, password_hash: str, avatar_color: str
    ) -> dict[str, Any]:
        db = self._db_ready()
        now = _utc_now()
        doc = {
            "name": name,
            "email": email,
            "password_hash": password_hash,
            "role": "user",
            "avatar_color": avatar_color,
            "created_at": now,
            "last_login_at": now,
        }
        try:
            res = db.users.insert_one(doc)
            doc["_id"] = res.inserted_id
            return _doc_user(doc)
        except DuplicateKeyError as exc:
            raise DuplicateEmailError("An account with this email already exists.") from exc
        except PyMongoError as exc:
            raise DatabaseUnavailableError(type(exc).__name__) from exc

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        db = self._db_ready()
        doc = db.users.find_one({"email": email})
        return _doc_user(doc, include_password=True) if doc else None

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        db = self._db_ready()
        oid = _oid(user_id)
        if oid is None:
            return None
        doc = db.users.find_one({"_id": oid})
        return _doc_user(doc) if doc else None

    def update_last_login(self, user_id: str) -> None:
        db = self._db_ready()
        oid = _oid(user_id)
        if oid is not None:
            db.users.update_one({"_id": oid}, {"$set": {"last_login_at": _utc_now()}})

    # --- Sessions ---

    def create_session(self, user_id: str, token_hash: str, ttl_days: int = 14) -> None:
        db = self._db_ready()
        now = _utc_now()
        db.sessions.insert_one(
            {
                "token_hash": token_hash,
                "user_id": user_id,
                "created_at": now,
                "expires_at": now + timedelta(days=ttl_days),
            }
        )

    def get_session_user(self, token_hash: str) -> dict[str, Any] | None:
        db = self._db_ready()
        session = db.sessions.find_one({"token_hash": token_hash})
        if not session:
            return None
        exp = session.get("expires_at")
        if isinstance(exp, datetime):
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= _utc_now():
                db.sessions.delete_one({"_id": session["_id"]})
                return None
        return self.get_user_by_id(str(session["user_id"]))

    def delete_session(self, token_hash: str) -> None:
        db = self._db_ready()
        db.sessions.delete_one({"token_hash": token_hash})

    # --- Conversations ---

    def create_conversation(self, user_id: str, title: str = "New chat") -> dict[str, Any]:
        db = self._db_ready()
        now = _utc_now()
        clean_title = title.strip()[:80] or "New chat"
        doc = {
            "user_id": user_id,
            "title": clean_title,
            "message_count": 0,
            "created_at": now,
            "updated_at": now,
        }
        res = db.conversations.insert_one(doc)
        doc["_id"] = res.inserted_id
        return _doc_conversation(doc)

    def list_conversations(
        self, user_id: str, search: str | None = None, limit: int = 100
    ) -> list[dict[str, Any]]:
        db = self._db_ready()
        query: dict[str, Any] = {"user_id": user_id}
        q = (search or "").strip()
        if q:
            query["title"] = {"$regex": re.escape(q), "$options": "i"}
        cursor = db.conversations.find(query).sort("updated_at", DESCENDING).limit(limit)
        return [_doc_conversation(doc) for doc in cursor]

    def get_conversation(self, conversation_id: str, user_id: str) -> dict[str, Any] | None:
        db = self._db_ready()
        oid = _oid(conversation_id)
        if oid is None:
            return None
        doc = db.conversations.find_one({"_id": oid, "user_id": user_id})
        return _doc_conversation(doc) if doc else None

    def rename_conversation(
        self, conversation_id: str, user_id: str, title: str
    ) -> dict[str, Any] | None:
        db = self._db_ready()
        oid = _oid(conversation_id)
        if oid is None:
            return None
        clean_title = " ".join(title.strip().split())[:80] or "New chat"
        res = db.conversations.update_one(
            {"_id": oid, "user_id": user_id},
            {"$set": {"title": clean_title, "updated_at": _utc_now()}},
        )
        if res.matched_count == 0:
            return None
        return self.get_conversation(conversation_id, user_id)

    def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        db = self._db_ready()
        oid = _oid(conversation_id)
        if oid is None:
            return False
        res = db.conversations.delete_one({"_id": oid, "user_id": user_id})
        if res.deleted_count == 0:
            return False
        db.messages.delete_many({"conversation_id": conversation_id, "user_id": user_id})
        return True

    def delete_all_conversations(self, user_id: str) -> int:
        db = self._db_ready()
        res = db.conversations.delete_many({"user_id": user_id})
        db.messages.delete_many({"user_id": user_id})
        return int(res.deleted_count)

    # --- Messages ---

    def add_message(
        self,
        conversation_id: str,
        user_id: str,
        role: str,
        content: str,
        model: str | None = None,
        pipeline: dict[str, Any] | None = None,
        photo: dict[str, Any] | None = None,
        matched_photos: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        db = self._db_ready()
        now = _utc_now()
        doc = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "role": role,
            "content": content,
            "model": model,
            "pipeline": pipeline,
            "photo": photo,
            "matched_photos": matched_photos,
            "created_at": now,
        }
        res = db.messages.insert_one(doc)
        doc["_id"] = res.inserted_id
        oid = _oid(conversation_id)
        if oid is not None:
            db.conversations.update_one(
                {"_id": oid, "user_id": user_id},
                {"$set": {"updated_at": now}, "$inc": {"message_count": 1}},
            )
        return _doc_message(doc)

    def list_messages(
        self, conversation_id: str, user_id: str, limit: int = 300
    ) -> list[dict[str, Any]]:
        db = self._db_ready()
        cursor = (
            db.messages.find({"conversation_id": conversation_id, "user_id": user_id})
            .sort("created_at", ASCENDING)
            .limit(limit)
        )
        return [_doc_message(doc) for doc in cursor]

    def get_user_stats(self, user_id: str) -> dict[str, int]:
        db = self._db_ready()
        return {
            "total_conversations": int(db.conversations.count_documents({"user_id": user_id})),
            "total_messages": int(db.messages.count_documents({"user_id": user_id})),
            "total_photos": int(db.photos.count_documents({"user_id": user_id})),
        }

    # --- Photos (Camera & Photo Search) ---

    def save_photo(
        self,
        user_id: str,
        meta: dict[str, Any],
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        db = self._db_ready()
        now = _utc_now()
        doc = {
            "user_id": user_id,
            "conversation_id": conversation_id,
            "filename": meta["filename"],
            "source": meta["source"],
            "mime_type": meta["mime_type"],
            "width": meta["width"],
            "height": meta["height"],
            "file_size": meta["file_size"],
            "orientation": meta["orientation"],
            "lighting": meta["lighting"],
            "tone": meta["tone"],
            "contrast": meta["contrast"],
            "brightness": meta["brightness"],
            "dominant_colors": meta["dominant_colors"],
            "tags": meta["tags"],
            "caption": meta["caption"],
            "sha256": meta["sha256"],
            "image_data_url": meta["image_data_url"],
            "thumb_data_url": meta["thumb_data_url"],
            "created_at": now,
        }
        res = db.photos.insert_one(doc)
        doc["_id"] = res.inserted_id
        return _doc_photo(doc, include_full=False)

    def list_photos(
        self,
        user_id: str,
        search: str | None = None,
        source: str | None = None,
        limit: int = 60,
    ) -> list[dict[str, Any]]:
        db = self._db_ready()
        query: dict[str, Any] = {"user_id": user_id}
        if source in {"camera", "upload", "generated"}:
            query["source"] = source

        q = (search or "").strip()
        if q:
            tokens = [t for t in re.split(r"\s+", q) if t]
            and_clauses = []
            for tok in tokens:
                rx = {"$regex": re.escape(tok), "$options": "i"}
                and_clauses.append(
                    {
                        "$or": [
                            {"filename": rx},
                            {"caption": rx},
                            {"tags": rx},
                            {"orientation": rx},
                            {"lighting": rx},
                            {"tone": rx},
                            {"source": rx},
                            {"dominant_colors.name": rx},
                        ]
                    }
                )
            if and_clauses:
                query["$and"] = and_clauses

        projection = {"image_data_url": 0}
        cursor = (
            db.photos.find(query, projection).sort("created_at", DESCENDING).limit(limit)
        )
        return [_doc_photo(doc, include_full=False) for doc in cursor]

    def get_photo(self, photo_id: str, user_id: str, include_full: bool = True) -> dict[str, Any] | None:
        db = self._db_ready()
        oid = _oid(photo_id)
        if oid is None:
            return None
        projection = None if include_full else {"image_data_url": 0}
        doc = db.photos.find_one({"_id": oid, "user_id": user_id}, projection)
        return _doc_photo(doc, include_full=include_full) if doc else None

    def delete_photo(self, photo_id: str, user_id: str) -> bool:
        db = self._db_ready()
        oid = _oid(photo_id)
        if oid is None:
            return False
        res = db.photos.delete_one({"_id": oid, "user_id": user_id})
        return res.deleted_count > 0

    # --- Developer API Keys & Usage ---

    def create_api_key(
        self, user_id: str, name: str, key_hash: str, prefix: str
    ) -> dict[str, Any]:
        db = self._db_ready()
        now = _utc_now()
        clean_name = " ".join(name.strip().split())[:60] or "Default Key"
        doc = {
            "user_id": user_id,
            "name": clean_name,
            "key_hash": key_hash,
            "prefix": prefix,
            "requests_count": 0,
            "tokens_count": 0,
            "revoked": False,
            "last_used_at": None,
            "created_at": now,
        }
        res = db.api_keys.insert_one(doc)
        return {
            "id": str(res.inserted_id),
            "name": clean_name,
            "prefix": prefix,
            "requests_count": 0,
            "tokens_count": 0,
            "revoked": False,
            "last_used_at": None,
            "created_at": _iso(now),
        }

    def list_api_keys(self, user_id: str) -> list[dict[str, Any]]:
        db = self._db_ready()
        cursor = db.api_keys.find({"user_id": user_id}, {"key_hash": 0}).sort(
            "created_at", DESCENDING
        )
        return [
            {
                "id": str(doc["_id"]),
                "name": doc.get("name", "API Key"),
                "prefix": doc.get("prefix", "inix-sk-..."),
                "requests_count": int(doc.get("requests_count", 0)),
                "tokens_count": int(doc.get("tokens_count", 0)),
                "revoked": bool(doc.get("revoked", False)),
                "last_used_at": _iso(doc.get("last_used_at")),
                "created_at": _iso(doc.get("created_at")),
            }
            for doc in cursor
        ]

    def get_api_key_owner(self, key_hash: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
        db = self._db_ready()
        doc = db.api_keys.find_one({"key_hash": key_hash, "revoked": {"$ne": True}})
        if not doc:
            return None
        user = self.get_user_by_id(str(doc["user_id"]))
        if not user:
            return None
        key_info = {
            "id": str(doc["_id"]),
            "user_id": str(doc["user_id"]),
            "name": doc.get("name", "API Key"),
            "prefix": doc.get("prefix", "inix-sk-..."),
        }
        return key_info, user

    def revoke_api_key(self, key_id: str, user_id: str) -> bool:
        db = self._db_ready()
        oid = _oid(key_id)
        if oid is None:
            return False
        res = db.api_keys.delete_one({"_id": oid, "user_id": user_id})
        return res.deleted_count > 0

    def record_api_usage(
        self,
        key_id: str,
        user_id: str,
        endpoint: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: float,
    ) -> None:
        db = self._db_ready()
        now = _utc_now()
        total = max(0, int(prompt_tokens) + int(completion_tokens))
        oid = _oid(key_id)
        if oid is not None:
            db.api_keys.update_one(
                {"_id": oid},
                {
                    "$inc": {"requests_count": 1, "tokens_count": total},
                    "$set": {"last_used_at": now},
                },
            )
        db.api_usage.insert_one(
            {
                "key_id": key_id,
                "user_id": user_id,
                "endpoint": endpoint,
                "model": model,
                "prompt_tokens": int(prompt_tokens),
                "completion_tokens": int(completion_tokens),
                "total_tokens": total,
                "latency_ms": round(float(latency_ms), 2),
                "created_at": now,
            }
        )

    def get_api_usage_summary(self, user_id: str) -> dict[str, Any]:
        db = self._db_ready()
        keys = self.list_api_keys(user_id)
        total_requests = sum(k["requests_count"] for k in keys)
        total_tokens = sum(k["tokens_count"] for k in keys)
        recent = list(
            db.api_usage.find({"user_id": user_id}, {"_id": 0, "user_id": 0})
            .sort("created_at", DESCENDING)
            .limit(15)
        )
        for item in recent:
            item["created_at"] = _iso(item.get("created_at"))
        return {
            "active_keys": len(keys),
            "total_requests": total_requests,
            "total_tokens": total_tokens,
            "recent": recent,
        }
