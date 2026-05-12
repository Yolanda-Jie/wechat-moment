"""Load wechat-cli configuration and key files."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


STATE_DIR = Path.home() / ".wechat-cli"
DEFAULT_CONFIG = STATE_DIR / "config.json"
SNS_DB_KEY = "sns/sns.db"


@dataclass(frozen=True)
class WeChatConfig:
    db_dir: Path
    keys_file: Path
    decrypted_dir: Path


class ConfigError(RuntimeError):
    """Raised when wechat-cli has not been initialized or config is invalid."""


def _load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError as exc:
        raise ConfigError(f"Missing {path}. Run `wechat-cli init` first.") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path} must contain a JSON object.")
    return data


def load_config(config_path: str | os.PathLike[str] | None = None) -> WeChatConfig:
    path = Path(config_path).expanduser() if config_path else DEFAULT_CONFIG
    data = _load_json(path)
    state_dir = path.resolve().parent
    db_dir = Path(data.get("db_dir", "")).expanduser()
    if not db_dir:
        raise ConfigError("Missing db_dir in config.json. Run `wechat-cli init` first.")
    if not db_dir.is_absolute():
        db_dir = state_dir / db_dir
    keys_file = Path(data.get("keys_file", state_dir / "all_keys.json")).expanduser()
    if not keys_file.is_absolute():
        keys_file = state_dir / keys_file
    decrypted_dir = Path(data.get("decrypted_dir", state_dir / "decrypted")).expanduser()
    if not decrypted_dir.is_absolute():
        decrypted_dir = state_dir / decrypted_dir
    return WeChatConfig(db_dir=db_dir, keys_file=keys_file, decrypted_dir=decrypted_dir)


def load_keys(keys_file: Path) -> dict[str, Any]:
    keys = _load_json(keys_file)
    if SNS_DB_KEY not in keys or "enc_key" not in keys[SNS_DB_KEY]:
        raise ConfigError(f"Missing {SNS_DB_KEY} enc_key in {keys_file}. Run `wechat-cli init` first.")
    return keys


def key_info(keys: dict[str, Any], rel_path: str) -> dict[str, Any] | None:
    normalized = rel_path.replace("\\", "/")
    variants = (rel_path, normalized, normalized.replace("/", os.sep))
    for variant in variants:
        value = keys.get(variant)
        if isinstance(value, dict):
            return value
    return None
