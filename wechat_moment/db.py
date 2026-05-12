"""Read-only decrypted database cache."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path
from typing import Any

from .config import ConfigError, key_info
from .crypto import decrypt_database, patch_wal


class DatabaseCache:
    def __init__(self, db_dir: Path, keys: dict[str, Any], cache_dir: Path | None = None):
        self.db_dir = db_dir
        self.keys = keys
        self.cache_dir = cache_dir or Path(tempfile.gettempdir()) / "wechat_moment_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.mtimes_path = self.cache_dir / "_mtimes.json"
        self._mtimes = self._load_mtimes()

    def _load_mtimes(self) -> dict[str, Any]:
        try:
            with self.mtimes_path.open(encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return {}

    def _save_mtimes(self) -> None:
        try:
            with self.mtimes_path.open("w", encoding="utf-8") as f:
                json.dump(self._mtimes, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def _cache_path(self, rel_path: str) -> Path:
        digest = hashlib.md5(rel_path.replace("\\", "/").encode()).hexdigest()[:16]
        return self.cache_dir / f"{digest}.db"

    def get(self, rel_path: str) -> Path:
        info = key_info(self.keys, rel_path)
        if not info or not info.get("enc_key"):
            raise ConfigError(f"Missing decryption key for {rel_path}. Run `wechat-cli init` first.")
        source = self.db_dir / rel_path.replace("\\", "/")
        if not source.exists():
            raise ConfigError(f"Missing WeChat database: {source}")

        wal = Path(str(source) + "-wal")
        db_mtime = source.stat().st_mtime
        wal_mtime = wal.stat().st_mtime if wal.exists() else 0
        cached = self._cache_path(rel_path)
        saved = self._mtimes.get(rel_path)
        if (
            cached.exists()
            and saved
            and saved.get("db_mtime") == db_mtime
            and saved.get("wal_mtime") == wal_mtime
        ):
            return cached

        enc_key = bytes.fromhex(info["enc_key"])
        decrypt_database(source, cached, enc_key)
        patch_wal(wal, cached, enc_key)
        self._mtimes[rel_path] = {"db_mtime": db_mtime, "wal_mtime": wal_mtime}
        self._save_mtimes()
        return cached


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.text_factory = bytes
    return conn
