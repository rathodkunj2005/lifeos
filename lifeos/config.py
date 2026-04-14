"""Configuration management for LifeOS."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import tomli_w

CONFIG_PATH = Path.home() / ".config" / "lifeos" / "config.toml"

DEFAULT_CONFIG: dict[str, Any] = {
    "lifeos": {
        "default_module": "jobs",
        "theme": "dark",
    },
    "ai": {
        "default_provider": "codex",
        "codex_client_id": "",
    },
    "modules": {
        "jobs": {
            "enabled": True,
        },
    },
}


def load() -> dict[str, Any]:
    """Read config, return dict, create default if missing."""
    if not CONFIG_PATH.exists():
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(tomli_w.dumps(DEFAULT_CONFIG), encoding="utf-8")
        return dict(DEFAULT_CONFIG)

    with CONFIG_PATH.open("rb") as f:
        return tomllib.load(f)


def save(data: dict[str, Any]) -> None:
    """Write config back to disk."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(tomli_w.dumps(data), encoding="utf-8")


def get(key: str, default: Any = None) -> Any:
    """Dot-notation key access. e.g. get('ai.default_provider')"""
    data = load()
    parts = key.split(".")
    current: Any = data
    for part in parts:
        if not isinstance(current, dict):
            return default
        current = current.get(part)
        if current is None:
            return default
    return current
