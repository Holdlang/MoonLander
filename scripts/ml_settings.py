"""User settings for MoonLander (install defaults)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from ml_common import TemplateError, read_text, write_text

DEFAULT_SETTINGS: dict[str, Any] = {
    "default_agent": "",
    "scope": "project",
    "link": False,
}

VALID_SCOPES = ("project", "user")


def settings_path() -> Path:
    env = os.environ.get("MOONLANDER_SETTINGS")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".moonlander" / "settings.json"


def load_settings(path: Path | str | None = None) -> dict[str, Any]:
    p = Path(path) if path else settings_path()
    data: dict[str, Any] = dict(DEFAULT_SETTINGS)
    if p.is_file():
        try:
            raw = json.loads(read_text(p))
        except (OSError, json.JSONDecodeError) as exc:
            raise TemplateError(f"cannot read settings {p}: {exc}") from exc
        if not isinstance(raw, dict):
            raise TemplateError(f"settings file must contain a JSON object: {p}")
        for key in DEFAULT_SETTINGS:
            if key in raw:
                data[key] = raw[key]
    if data.get("scope") not in VALID_SCOPES:
        data["scope"] = DEFAULT_SETTINGS["scope"]
    data["link"] = bool(data.get("link"))
    data["default_agent"] = str(data.get("default_agent") or "")
    return data


def save_settings(data: dict[str, Any], path: Path | str | None = None) -> Path:
    p = Path(path) if path else settings_path()
    out = {key: data.get(key, DEFAULT_SETTINGS[key]) for key in DEFAULT_SETTINGS}
    write_text(p, json.dumps(out, indent=2) + "\n")
    return p


def _parse_bool(value: str) -> bool:
    low = value.strip().lower()
    if low in ("1", "true", "yes", "on"):
        return True
    if low in ("0", "false", "no", "off"):
        return False
    raise TemplateError(f"expected true/false, got {value!r}")


def update_settings(pairs: list[str], path: Path | str | None = None) -> tuple[Path, dict[str, Any]]:
    data = load_settings(path)
    for pair in pairs:
        if "=" not in pair:
            raise TemplateError(f"expected key=value, got {pair!r}")
        key, value = pair.split("=", 1)
        key = key.strip()
        value = value.strip()
        if key not in DEFAULT_SETTINGS:
            raise TemplateError(
                f"unknown setting {key!r}; available: {', '.join(DEFAULT_SETTINGS)}"
            )
        if key == "scope":
            if value not in VALID_SCOPES:
                raise TemplateError(f"scope must be one of {', '.join(VALID_SCOPES)}")
            data[key] = value
        elif key == "link":
            data[key] = _parse_bool(value)
        else:
            data[key] = value
    p = save_settings(data, path)
    return p, data


def reset_settings(path: Path | str | None = None) -> tuple[Path, dict[str, Any]]:
    data = dict(DEFAULT_SETTINGS)
    p = save_settings(data, path)
    return p, data
