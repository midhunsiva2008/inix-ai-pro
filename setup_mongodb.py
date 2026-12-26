"""Interactive helper to connect INIX AI Pro to your Free MongoDB Atlas cluster."""

from __future__ import annotations

import getpass
from pathlib import Path

from backend.database import MongoAtlasDB

ENV_PATH = Path(__file__).resolve().parent / ".env"


def main() -> None:
    print("=== INIX AI Pro · MongoDB Atlas Setup ===")
    print("Paste your MongoDB Atlas connection string (input is hidden for security).")
    print("Example: mongodb+srv://<user>:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority\n")

    uri = getpass.getpass("MONGODB_URI: ").strip()
    if not uri:
        print("Aborted: empty connection string.")
        return

    db_name = input("Database name [inix_ai_pro]: ").strip() or "inix_ai_pro"

    print("\nTesting connection and creating indexes...")
    db = MongoAtlasDB(uri=uri, db_name=db_name)
    if not db.connected:
        print(f"FAILED: {db.last_error}")
        print("Check your username, password, and Atlas Network Access (allow 0.0.0.0/0).")
        return

    env_content = (
        f"MONGODB_URI={uri}\n"
        f"MONGODB_DB={db_name}\n"
        "INIX_SESSION_DAYS=14\n"
        "INIX_ALLOWED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5500,http://localhost:5500\n"
        "PORT=8000\n"
    )
    ENV_PATH.write_text(env_content, encoding="utf-8")
    print(f"SUCCESS: Connected to MongoDB database '{db_name}'!")
    print(f"Saved configuration to {ENV_PATH} (gitignored).")
    print("Indexes created for: users, sessions (TTL), conversations, messages.")


if __name__ == "__main__":
    main()
