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
        "created_at": _iso(doc.get("created_at")),
    }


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
        }
