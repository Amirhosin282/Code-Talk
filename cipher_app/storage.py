from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

from .core import default_mapping, validate_mapping

def _resolve_app_dir() -> Path:
    """Pick a writable data directory.

    On Android/iOS, Flet exposes a private writable folder through
    FLET_APP_STORAGE_DATA; Path.home() is not writable there.
    """
    candidates = []
    env_dir = os.environ.get("FLET_APP_STORAGE_DATA")
    if env_dir:
        candidates.append(Path(env_dir) / "code_talk")
    candidates.append(Path.home() / ".code_talk")
    candidates.append(Path(tempfile.gettempdir()) / "code_talk")
    for candidate in candidates:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            probe = candidate / ".write_test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            return candidate
        except Exception:
            continue
    return candidates[-1]


APP_DIR = _resolve_app_dir()
DATA_FILE = APP_DIR / "layouts.json"
LEGACY_DATA_FILE = Path.home() / ".cipher_layout" / "layouts.json"
FORMAT_NAME = "code-talk-layout"
FORMAT_VERSION = 1


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _initial_layouts() -> dict[str, dict[str, Any]]:
    now = _now()
    return {
        "default": {
            "id": "default",
            "name": "My First Layout",
            "mapping": default_mapping(),
            "created_at": now,
            "updated_at": now,
        }
    }


def load_all() -> dict[str, dict[str, Any]]:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    source_file = DATA_FILE if DATA_FILE.exists() else LEGACY_DATA_FILE
    if not source_file.exists():
        initial = _initial_layouts()
        try:
            save_all(initial)
        except Exception:
            pass
        return initial

    try:
        raw = json.loads(source_file.read_text(encoding="utf-8"))
        layouts = raw.get("layouts", {})
        if not isinstance(layouts, dict) or not layouts:
            raise ValueError("No layouts found")
        for layout_id, item in layouts.items():
            if not isinstance(item, dict):
                raise ValueError(f"Invalid layout: {layout_id}")
            validate_mapping(item.get("mapping", {}))
            item.setdefault("id", layout_id)
            item.setdefault("name", "Untitled Layout")
            item.setdefault("created_at", _now())
            item.setdefault("updated_at", _now())
        # Migrate legacy Cipher storage into the new Code Talk directory.
        if source_file != DATA_FILE:
            save_all(layouts)
        return layouts
    except Exception:
        # Never overwrite a malformed source file; recover with a fresh layout.
        return _initial_layouts()


def save_all(layouts: dict[str, dict[str, Any]]) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"format": FORMAT_NAME, "version": FORMAT_VERSION, "layouts": layouts}
    temp = DATA_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(DATA_FILE)


def export_layout(layout: dict[str, Any]) -> str:
    payload = {
        "format": FORMAT_NAME,
        "version": FORMAT_VERSION,
        "name": layout["name"],
        "created_at": layout.get("created_at", _now()),
        "mapping": layout["mapping"],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def parse_import(content: str) -> dict[str, Any]:
    payload = json.loads(content)
    # Accept old Cipher exports as well, so previously shared layouts still import.
    if payload.get("format") not in {FORMAT_NAME, "cipher-layout"}:
        raise ValueError("This file is not a Code Talk layout JSON file.")
    if payload.get("version") != FORMAT_VERSION:
        raise ValueError("Unsupported layout file version.")
    name = payload.get("name")
    mapping = payload.get("mapping")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("The layout name is missing.")
    validate_mapping(mapping)
    return {
        "name": name.strip(),
        "mapping": mapping,
        "created_at": payload.get("created_at", _now()),
        "updated_at": _now(),
    }
