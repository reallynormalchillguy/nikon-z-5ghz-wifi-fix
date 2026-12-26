"""Remembers the original value of each camera, on this computer only.

The serial number is never stored: the file name uses a short hash of it.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

FOLDER = Path.home() / ".nikon-z-5ghz-wifi-fix"


def path_for(model: str, serial: str | None) -> Path | None:
    serial = (serial or "").strip("\x00 \t\r\n")
    if not serial.strip("0"):
        return None  # hidden serial: we could not tell two cameras apart
    tag = hashlib.sha256(f"{model}:{serial}".encode()).hexdigest()[:12]
    return FOLDER / f"{model}-{tag}.json"


def save(path: Path, region: int, index: int) -> None:
    """Write the original value. An existing backup is never overwritten."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as handle:
            json.dump({"region": region, "wifi_index": index}, handle)
    except FileExistsError:
        pass


def load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {"region": int(data["region"]), "wifi_index": int(data["wifi_index"])}
