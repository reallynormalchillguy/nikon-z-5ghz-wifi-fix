"""What we know about each camera, and the rules for changing it. No USB here.

To add a camera to FIXES, the change must have been tested on a real one:
see CONTRIBUTING.md. Never add an entry because it "should" work.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Fix:
    model: str
    firmware: str
    old: int
    new: int


# Changes tested on a real camera. Nothing else is ever written.
FIXES = (
    Fix("ZR", "2.00", old=16, new=6),
)

# Firmware in which the index table below was read directly.
ANALYSED = {("Z5", "1.50"), ("Z8", "3.12")}

# Cameras this tool agrees to talk to (reading only, unless listed in FIXES).
KNOWN_MODELS = frozenset({
    "Z5", "Z6", "Z7", "Z6II", "Z7II", "Z30", "Z50", "ZFC",
    "Z8", "Z9", "ZF", "Z5II", "Z6III", "Z50II", "ZR",
})

# Cameras for which Nikon lists no 5 GHz Wi-Fi in Europe.
NO_5GHZ_IN_EUROPE = frozenset({"Z5", "Z30", "ZFC"})

# Names some cameras report over USB.
_ALIASES = {"Z52": "Z5II", "Z62": "Z6II", "Z72": "Z7II", "Z63": "Z6III", "Z502": "Z50II"}

NONE_5GHZ = "-"
_RULES = (
    (range(1, 4), "1-13", "36-64, 100-140"),
    (range(4, 7), "1-13", "36-64, 100-140, 149-165"),
    (range(7, 8), "1-11", NONE_5GHZ),
    (range(8, 11), "1-11", "36-64"),
    (range(14, 17), "1-11", "149-161"),
    (range(17, 20), "1-11", "36-64, 100-132, 149-161"),
    (range(20, 23), "1-11", "36-64, 100-116, 132-140, 149-165"),
    (range(23, 25), "1-11", "36-64, 149-161"),
    (range(25, 26), "1-13", "36-64, 149-165"),
)


def normalise_model(name: str | None) -> str:
    text = re.sub(r"[\s_\-]", "", (name or "").upper().replace("NIKON", ""))
    return _ALIASES.get(text, text)


def normalise_firmware(version: str | None) -> str:
    match = re.search(r"(\d+)\.(\d+)", version or "")
    return f"{int(match[1])}.{match[2]}" if match else ""


def channels(index: int) -> tuple[str, str] | None:
    """(2.4 GHz channels, 5 GHz channels) for a Wi-Fi index, or None if unknown."""
    for indexes, low, high in _RULES:
        if index in indexes:
            return low, high
    return None


def find_fix(model: str, firmware: str) -> Fix | None:
    return next((f for f in FIXES if (f.model, f.firmware) == (model, firmware)), None)


def rules_confirmed(model: str, firmware: str) -> bool:
    """Is the meaning of the index backed by this exact model and firmware?"""
    return (model, firmware) in ANALYSED or find_fix(model, firmware) is not None
