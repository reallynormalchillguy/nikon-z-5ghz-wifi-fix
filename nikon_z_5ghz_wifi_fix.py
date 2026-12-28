#!/usr/bin/env python3
"""Fix 5 GHz Wi-Fi on imported Nikon Z cameras. Double-click to open.

Shows which Wi-Fi channels the camera may use, and changes its Wi-Fi region to
the place where you use it. Checking only reads. Regions are offered only
for cameras on which the change has been tested. On the others, owners who have
looked into it can choose the value by hand, after three warnings. No firmware
is modified.

Needs Python 3.10+. The first time, it offers to download its USB component,
nzlang by Vladislav Sorokin (MIT), into its own folder.

https://github.com/reallynormalchillguy/nikon-z-5ghz-wifi-fix        GPL-3.0-or-later
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.metadata
import json
import locale
import os
import platform
import queue
import re
import subprocess
import sys
import threading
import time
import webbrowser
from dataclasses import dataclass
from pathlib import Path

__version__ = "0.6.4b1"
PROJECT = "https://github.com/reallynormalchillguy/nikon-z-5ghz-wifi-fix"
FOLDER = Path.home() / ".nikon-z-5ghz-wifi-fix"
NZLANG = "1.1.3"  # exact on purpose: we use internal functions of this version
MIN_BATTERY = 30
READ_WAITS = (0, 0.5, 1.5)  # seconds before each attempt to read the value after a change


# ---------------------------------------------------------------- cameras ----

# Model and firmware on which the change has worked on a real camera.
TESTED = {("ZR", "2.00"), ("Z5", "1.50")}

# Changes that somebody has actually made on a real camera: model, firmware, new index.
TRIED = {("ZR", "2.00", 6), ("Z5", "1.50", 10)}

# The regions in Nikon's manual for each tested model, and the Wi-Fi index with those
# channels. "Europe" is not the same index on every model: never copy them between
# models. docs/TECHNICAL.md has what is known about the others.
REGIONS = {
    "ZR": {"europe": 6, "asia": 16, "north_america": 22, "americas": 24, "georgia": 10},
    # Nikon keeps 5 GHz off in Europe on the Z5. Index 10 was chosen for its channels, and a
    # real camera finds 5 GHz networks with it. Asia and Africa have no index with 5 GHz here.
    "Z5": {"europe": 10, "north_america": 22, "americas": 24},
}

# Regions where Nikon does not offer 5 GHz on that model. The tool warns before the change.
NOT_OFFERED = {("Z5", "europe")}

# Firmware in which the table below was read directly.
ANALYSED = {("Z5", "1.50"), ("Z8", "3.12")}

# How to write the names of the known models.
MODELS = {
    "Z5": "Z5",
    "Z6": "Z6",
    "Z7": "Z7",
    "Z6II": "Z6 II",
    "Z7II": "Z7 II",
    "Z30": "Z30",
    "Z50": "Z50",
    "ZFC": "Z fc",
    "Z8": "Z8",
    "Z9": "Z9",
    "ZF": "Z f",
    "Z5II": "Z5 II",
    "Z6III": "Z6 III",
    "Z50II": "Z50 II",
    "ZR": "ZR",
}
_USB_NAMES = {"Z52": "Z5II", "Z62": "Z6II", "Z72": "Z7II", "Z63": "Z6III", "Z502": "Z50II"}

# Wi-Fi indexes, 2.4 GHz channels, 5 GHz channels and maximum width of each index in MHz.
# Index 4 also has 149-165 in the Z5, but not in the Z8: only what they share is listed.
# Details in docs/TECHNICAL.md.
_ALL = (20, 40, 80)
_RULES = (
    (range(1, 5), "1-13", "36-64, 100-140", (20, 40, 80, 20)),
    (range(5, 7), "1-13", "36-64, 100-140, 149-165", (40, 80)),
    (range(7, 8), "1-11", "", (20,)),
    (range(8, 11), "1-11", "36-64", _ALL),
    (range(14, 17), "1-11", "149-161", _ALL),
    (range(17, 20), "1-11", "36-64, 100-132, 149-161", _ALL),
    (range(20, 23), "1-11", "36-64, 100-116, 132-140, 149-165", _ALL),
    (range(23, 25), "1-11", "36-64, 149-161", (20, 40)),
    (range(25, 26), "1-13", "36-64, 149-165", (80,)),
    # From here on, only seen in the Z8.
    (range(29, 32), "1-11", "36-48, 100-116, 132-140, 149-165", _ALL),
    (range(32, 35), "1-11", "52-64, 100-116, 132-140, 149-165", _ALL),
    (range(35, 38), "1-11", "100-116, 132-140, 149-165", _ALL),
    (range(38, 40), "1-11", "36-48, 149-161", (20, 40)),
    (range(40, 42), "1-11", "52-64, 149-161", (20, 40)),
    (range(42, 45), "1-11", "52-64", _ALL),
    (range(45, 48), "1-11", "36-48", _ALL),
    (range(48, 51), "1-13", "52-64, 100-140, 149-165", _ALL),
    (range(51, 54), "1-13", "100-140, 149-165", _ALL),
)
# What can be chosen by hand: every value whose channels are known.
KNOWN_VALUES = {
    index: (width, low, high)
    for ids, low, high, widths in _RULES
    for index, width in zip(ids, widths)  # noqa: B905
}
CHANNEL_GROUPS = (range(36, 65, 4), range(100, 145, 4), range(149, 166, 4))


def normalise_model(name: str | None) -> str:
    text = re.sub(r"[\s_\-]", "", (name or "").upper().replace("NIKON", ""))
    return _USB_NAMES.get(text, text)


def normalise_firmware(version: str | None) -> str:
    match = re.search(r"(\d+)\.(\d+)", version or "")
    return f"{int(match[1])}.{match[2]}" if match else ""


def is_nikon_z(model: str) -> bool:
    """Known or not: a future Nikon Z can be read, and changed by hand."""
    return re.fullmatch(r"Z(R|F|FC|\d{1,3}I{0,3})", model) is not None


def model_name(model: str) -> str:
    return MODELS.get(model, model)


def rules_for(index: int) -> tuple[str, str] | None:
    return KNOWN_VALUES[index][1:] if index in KNOWN_VALUES else None


def expand(ranges: str) -> set[int]:
    """'36-64, 149-161' -> the 5 GHz channels it contains."""
    spans = [tuple(map(int, part.split("-"))) for part in ranges.split(",") if part.strip()]
    return {ch for group in CHANNEL_GROUPS for ch in group if any(a <= ch <= b for a, b in spans)}


def region_of(model: str, index: int) -> str | None:
    """The region of this model with the same channels as the index."""
    rules = rules_for(index)
    if rules is None:
        return None
    return next((n for n, i in REGIONS.get(model, {}).items() if rules_for(i) == rules), None)


# ----------------------------------------------------------------- backup ----
# The original value stays on this computer. The serial number is never stored:
# the file name uses a short hash of it.


def backup_path(model: str, serial: str | None) -> Path | None:
    serial = (serial or "").strip("\x00 \t\r\n")
    if not serial.strip("0"):
        return None  # hidden serial: two cameras could be mixed up
    tag = hashlib.sha256(f"{model}:{serial}".encode()).hexdigest()[:12]
    return FOLDER / f"{model}-{tag}.json"


def save_backup(path: Path, region: int, index: int) -> None:
    """An existing backup is never overwritten."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as handle:
            json.dump({"region": region, "wifi_index": index}, handle)
    except FileExistsError:
        pass


def load_backup(path: Path, region: int) -> int | None:
    """The original Wi-Fi index, or None if the copy is missing or not valid."""
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        index = saved["wifi_index"]
        valid = saved["region"] == region and type(index) is int and 0 <= index <= 255
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return index if valid else None


# ---------------------------------------------------------- USB component ----


def _component_folder() -> Path:
    return FOLDER / f"nzlang-{NZLANG}"


def component_ready() -> bool:
    folder = str(_component_folder())
    if os.path.isdir(folder) and folder not in sys.path:
        sys.path.insert(0, folder)
    importlib.invalidate_caches()
    try:
        if importlib.metadata.version("nzlang") != NZLANG:
            return False
        importlib.metadata.version("comtypes" if sys.platform == "win32" else "pyusb")
    except importlib.metadata.PackageNotFoundError:
        return False
    return True


def install_component() -> None:
    extra = (
        ["comtypes>=1.4,<2"]
        if sys.platform == "win32"
        else ["pyusb>=1.2,<2", "libusb-package>=1.0"]
    )
    command = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "--no-input",
        "--no-deps",
        "--upgrade",
        "--target",
        str(_component_folder()),
        f"nzlang=={NZLANG}",
        *extra,
    ]
    if sys.platform == "win32":
        extra_args = {"creationflags": subprocess.CREATE_NO_WINDOW}
    else:
        extra_args = {}
    done = subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        **extra_args,
    )
    if done.returncode or not component_ready():
        lines = (done.stderr or done.stdout or "pip").strip().splitlines()
        raise Problem("install_failed", detail=lines[-1][:300] if lines else "pip")


# ------------------------------------------------------------------ camera ----
# Service orders used here:
#   0xF001 / 0xF002  enter / leave service mode
#   0xF006           read [sales region, Wi-Fi index]
#   0xF005           change the Wi-Fi index, and nothing else

OK = 0x2001


class Problem(Exception):
    """A known problem. Nothing was written to the camera."""

    def __init__(self, key: str, **values):
        super().__init__(key)
        self.key, self.values = key, values


def _order(code: int, *args: int) -> list[int]:
    return [code, *args, *([0] * (4 - len(args)))]


class _Camera:
    info: dict

    def read_region(self) -> tuple[int, int]:
        rc, params, data = self._read(0x94FF, _order(0xF006))
        if rc != OK or not params or params[0] != OK or len(data) < 2:
            raise RuntimeError(f"unexpected answer to 0xF006 (rc={rc:#x}, {params})")
        return data[0], data[1]

    def set_wifi_index(self, index: int) -> tuple[bool, str]:
        """Send the change once. Never retried."""
        rc, params = self._send(0x94FD, _order(0xF005, index))
        return rc == OK and bool(params) and params[0] == OK, f"rc={rc:#x}, {params}"

    def battery(self) -> int | None:
        try:
            data = self._read(0x1015, [0x5001])[2]
        except Exception:  # only a courtesy check
            return None
        return data[0] if data else None


class WindowsCamera(_Camera):
    """Uses the normal Windows driver, so no Zadig is needed."""

    def __init__(self):
        import comtypes
        from nzlang import wpd, z50data

        try:
            comtypes.CoInitialize()
        except OSError:
            pass
        nikons = [d for d in wpd.WpdCamera.devices() if "vid_04b0" in d.lower()]
        if not nikons:
            raise Problem("no_camera")
        if len(nikons) > 1:
            raise Problem("many_cameras")
        self._wpd = wpd
        self._cam = wpd.WpdCamera(nikons[0])
        self.info = z50data.parse_device_info(self._cam.read(0x1001, [])[0])

    def _read(self, opcode, params):
        data, (rc, out) = self._cam.read(opcode, params)
        return rc, out, data

    def _send(self, opcode, params):
        return self._cam.send(opcode, params)

    def enter_service(self):
        self._wpd._enter_service(self._cam)

    def leave_service(self):
        self._wpd._exit_service(self._cam)

    def close(self):
        self._cam.dev.Close()


class LibusbCamera(_Camera):
    """Linux and macOS."""

    def __init__(self):
        from nzlang import unlock

        nikons = list(
            unlock.usb.core.find(find_all=True, idVendor=unlock.NIKON_VID, backend=unlock.backend())
            or ()
        )
        if not nikons:
            raise Problem("no_camera")
        if len(nikons) > 1:
            raise Problem("many_cameras")
        device, ep_out, ep_in = unlock.find_camera()
        if device is None:
            raise RuntimeError("the camera is in use, or this user may not open it")
        self._unlock = unlock
        self._cam = unlock.Camera(device, ep_out, ep_in)
        self._cam.drain()
        self._cam.open_session()
        self.info = unlock.device_info(self._cam)

    def _read(self, opcode, params):
        return self._cam.command(opcode, params)

    def _send(self, opcode, params):
        rc, out, _ = self._cam.command(opcode, params)
        return rc, out

    def enter_service(self):
        self._unlock.enter_service(self._cam)

    def leave_service(self):
        self._unlock.exit_service(self._cam)

    def close(self):
        self._cam.close_session()


def connect() -> _Camera:
    return WindowsCamera() if sys.platform == "win32" else LibusbCamera()


# ----------------------------------------------------------- check / change ----


@dataclass(frozen=True)
class Status:
    model: str
    firmware: str
    region: int
    index: int
    original: int | None = None  # saved the first time this tool changed the camera

    @property
    def rules(self) -> tuple[str, str] | None:
        return rules_for(self.index)

    @property
    def tested(self) -> bool:
        return (self.model, self.firmware) in TESTED

    @property
    def region_name(self) -> str | None:
        return region_of(self.model, self.index)

    @property
    def confirmed(self) -> bool:
        """Is the channel table backed by this exact model and firmware?"""
        return (self.model, self.firmware) in TESTED | ANALYSED

    @property
    def can_undo(self) -> bool:
        return self.original is not None and self.original != self.index

    def report(self) -> str:
        return "\n".join(
            (
                "```",
                f"model:        {self.model}",
                f"firmware:     {self.firmware}",
                f"region:       {self.region}",
                f"wifi_index:   {self.index}",
                f"first_index:  {self.index if self.original is None else self.original}",
                f"tool:         {__version__}",
                f"system:       {platform.system()}",
                "bought in:    (country, please fill in)",
                "5 GHz works:  (yes / no, please fill in)",
                "```",
            )
        )


def _with_camera(work):
    camera = connect()
    try:
        name = camera.info.get("model")
        model = normalise_model(name)
        if not is_nikon_z(model):
            raise Problem("unknown_model", model=name)
        camera.enter_service()
        try:
            return work(camera, model, normalise_firmware(camera.info.get("version")))
        finally:
            camera.leave_service()
    finally:
        camera.close()


def _read_status(camera, model, firmware) -> tuple[Status, Path | None]:
    region, index = camera.read_region()
    path = backup_path(model, camera.info.get("serial"))
    original = load_backup(path, region) if path else None
    return Status(model, firmware, region, index, original), path


def check() -> Status:
    """Read the camera. Never writes."""
    return _with_camera(lambda *args: _read_status(*args)[0])


def _read_index(read) -> int | None:
    """The Wi-Fi index, or None if it cannot be read. Only reads, so it can be repeated."""
    for wait in READ_WAITS:
        time.sleep(wait)
        try:
            return read()[1]
        except Exception:  # the camera may still be busy saving the change
            continue
    return None


def _region_again(path: Path) -> tuple[int, int]:
    """Read with a new connection, making sure that it is still the same camera."""

    def work(camera, model, firmware):
        if backup_path(model, camera.info.get("serial")) != path:
            raise Problem("no_camera")
        return camera.read_region()

    return _with_camera(work)


def change(target: int | None, by_hand: bool = False) -> tuple[str, str]:
    """Write once, after repeating every check on the camera connected now.

    target is the index of one of the model's REGIONS, or None to go back to the original.
    With by_hand, it can be any of KNOWN_VALUES, on any Nikon Z.
    Returns ("changed" | "rejected" | "unsure", detail). "changed" means that the camera has
    been read again and has the new value; detail is then empty, or what went wrong on the way.
    """

    wanted = []  # the camera's backup file and the value we asked for, once it has been sent

    def work(camera, model, firmware):
        status, path = _read_status(camera, model, firmware)
        if target is not None and not by_hand and not status.tested:
            raise Problem("not_tested")
        if path is None:
            raise Problem("no_serial")
        if target is None:
            if not status.can_undo:
                raise Problem("no_backup")
            new = status.original
        else:
            allowed = KNOWN_VALUES if by_hand else REGIONS[model].values()
            if target not in allowed or target == status.index:
                raise Problem("not_expected", index=status.index)
            if path.exists() and status.original is None:
                raise Problem("no_backup")
            new = target
        level = camera.battery()
        if level is not None and level < MIN_BATTERY:
            raise Problem("low_battery", level=level, minimum=MIN_BATTERY)
        if target is not None:
            save_backup(path, status.region, status.index)
        wanted[:] = path, new
        try:
            accepted, detail = camera.set_wifi_index(new)
        except Exception as exc:  # the order may have reached the camera
            accepted, detail = None, str(exc) or type(exc).__name__
        # The answer alone is not enough: a Z5 changed its value and still gave an error.
        # What counts is the value that the camera has now.
        now = _read_index(camera.read_region)
        if now == new:
            return "changed", "" if accepted else detail
        if now is not None and accepted is False:
            return "rejected", detail
        return "unsure", detail

    # Leaving service mode can also fail once the change is done; keep the result.
    result = []

    def once(camera, model, firmware):
        result.append(work(camera, model, firmware))
        return result[0]

    try:
        kind, detail = _with_camera(once)
    except Problem:
        raise
    except Exception:
        if not result:
            raise
        kind, detail = result[0]
    if kind == "unsure" and wanted:
        # The connection may have failed after the change. Look again with a new one.
        now = _read_index(lambda: _region_again(wanted[0]))
        if now == wanted[1]:
            return "changed", detail
    return kind, detail


# ------------------------------------------------------------------- texts ----

EN = {
    "language": "Español",
    "dark": "Dark mode",
    "light": "Light mode",
    "check": "Check camera",
    "check_again": "Check again",
    "start_title": "Connect your Nikon",
    "start_body": "Connect one camera by USB and switch it on.\n"
    "Close NX Studio and any other program that uses the camera.\n"
    "Checking only reads the camera. It changes nothing.",
    "install_title": "One download, the first time only",
    "install_body": "To talk to the camera, this tool needs a small free component called nzlang. "
    "It is saved in this tool's own folder, inside your user folder.",
    "install": "Download component",
    "installing": "Downloading the component…",
    "reading": "Reading the camera…",
    "writing": "Changing the Wi-Fi region…",
    "writing_body": "Do not unplug the cable or switch the camera off.",
    "row_camera": "Your camera now",
    "row_new": "With this region",
    "band_low": "2.4 GHz channels",
    "band_high": "5 GHz channels",
    "undecoded": "This camera's Wi-Fi value is not decoded yet",
    "adds": "Adds 5 GHz channels {channels}",
    "loses": "Loses 5 GHz channels {channels}",
    "same": "Same 5 GHz channels",
    "none": "none",
    "presumed": "Channels taken from other Nikon models, not confirmed on this one.",
    "details": "Nikon {model}   Firmware {firmware}   Wi-Fi index {index}",
    "choose_title": "Where do you use the camera?",
    "choose_body": "Choose the place where you use it now. Each one allows different Wi-Fi channels.",
    "europe": "Europe, UK, Turkey, Israel, India",
    "asia": "Asia, Middle East, most of Africa",
    "north_america": "USA, Canada, Mexico, Australia, New Zealand",
    "americas": "Rest of the Americas",
    "georgia": "Georgia, Azerbaijan, Algeria, Egypt, Morocco",
    "current": "{region} (now)",
    "change": "Change region",
    "untested_title": "This camera has not been tested",
    "untested_body": "That is why the tool does not change its region. If you have looked into which "
    "value your camera needs, you can choose it yourself.\n"
    "You can also help by posting its report on GitHub. It has no serial number.",
    "by_hand": "Choose the value by hand",
    "gate_title": "Before you choose a value by hand",
    "gate_body": "Read the three warnings and tick them to continue.",
    "gate_1": "It can go wrong. The camera could lose its Wi-Fi, stop working properly or need a "
    "repair, and the warranty may not cover it.",
    "gate_2": "I have looked into which value my camera needs, and its channels are allowed where I "
    "use it. The tool cannot check that for me.",
    "gate_3": "If the camera stops switching on or answering over USB, I will not be able to go back "
    "to the original value.",
    "continue": "Continue",
    "by_hand_title": "Choose the value by hand",
    "value_now": "Current value: {index}",
    "value": "Value",
    "change_value": "Change value",
    "undo": "Go back to the original region",
    "copy": "Copy report",
    "copied": "Report copied",
    "open_github": "Open GitHub",
    "confirm_title": "Before you change it",
    "confirm_region": "New region: {region}",
    "confirm_untried": "Nobody has reported this exact change on a real camera yet. The camera "
    "should accept it, but you would be the first.",
    "confirm_not_offered": "Nikon does not offer 5 GHz on this model in this region, so it may not "
    "be allowed there. Check it before you continue.",
    "confirm_body": "This is a beta, with no guarantee. You use it at your own risk.\n"
    "It changes one internal setting and may affect your warranty.\n"
    "Use only channels that are allowed where you are.\n"
    "Charge the battery, and leave the cable alone until it finishes.",
    "confirm_value": "New value: {index}   5 GHz channels: {channels}",
    "confirm_value_body": "Charge the battery, and leave the cable alone until it finishes.",
    "accept": "I use the camera in this region and accept the risk",
    "undo_title": "Go back to the original region?",
    "undo_body": "The camera will return to the value it had before you first used this tool. Leave "
    "the cable alone until it finishes.",
    "back": "Cancel",
    "changed_title": "Changed. Now restart the camera",
    "changed_body": "Switch the camera off and on again, then check it once more. After that, look "
    "for your 5 GHz network on the camera.",
    "changed_note": "The camera has the new value, although it did not confirm it in the usual "
    "way. If you post a report, include this: {detail}",
    "rejected_title": "The camera did not confirm the change",
    "unsure_title": "The connection failed during the change",
    "uncertain_body": "It may or may not have been applied. Do not try the change again. Switch the "
    "camera off and on, check it, and report what you see on GitHub.\n\n{detail}",
    "problem_title": "The camera could not be checked",
    "nothing_changed": "Nothing was changed.",
    "no_camera": "No Nikon found. Check the cable, switch the camera on and half-press the shutter "
    "to wake it.",
    "many_cameras": "More than one Nikon is connected. Leave only one.",
    "unknown_model": "'{model}' is not a Nikon Z, so the tool has done nothing.",
    "not_tested": "The region change has not been tested on this camera.",
    "not_expected": "The camera's Wi-Fi index is {index}, so this change does not apply.",
    "no_serial": "The camera hides its serial number, so its original value cannot be saved safely.",
    "no_backup": "There is no valid copy of this camera's original value on this computer.",
    "low_battery": "The battery is at {level}%. Charge it to at least {minimum}%.",
    "install_failed": "The component could not be downloaded. Check your internet connection.\n\n{detail}",
    "unexpected": "Make sure the camera is on and awake, and that no other program is using "
    "it.\n\n{detail}",
    "broken_title": "The window has failed",
    "broken_body": "Close the program, open it again and check the camera to see its current value. "
    "Please report this text on GitHub:\n\n{detail}",
    "wait": "The camera is being changed. Wait until it finishes before closing.",
}

ES = {
    "language": "English",
    "dark": "Modo oscuro",
    "light": "Modo claro",
    "check": "Comprobar cámara",
    "check_again": "Comprobar otra vez",
    "start_title": "Conecta tu Nikon",
    "start_body": "Conecta una sola cámara por USB y enciéndela.\n"
    "Cierra NX Studio y cualquier otro programa que use la cámara.\n"
    "Comprobar solo lee la cámara. No cambia nada.",
    "install_title": "Una descarga, solo la primera vez",
    "install_body": "Para hablar con la cámara hace falta un componente pequeño y gratuito llamado "
    "nzlang. Se guarda en una carpeta propia, dentro de tu carpeta de usuario.",
    "install": "Descargar componente",
    "installing": "Descargando el componente…",
    "reading": "Leyendo la cámara…",
    "writing": "Cambiando la región Wi-Fi…",
    "writing_body": "No desconectes el cable ni apagues la cámara.",
    "row_camera": "Tu cámara ahora",
    "row_new": "Con esta región",
    "band_low": "Canales de 2,4 GHz",
    "band_high": "Canales de 5 GHz",
    "undecoded": "El valor Wi-Fi de esta cámara aún no está descifrado",
    "adds": "Añade los canales de 5 GHz {channels}",
    "loses": "Pierde los canales de 5 GHz {channels}",
    "same": "Los mismos canales de 5 GHz",
    "none": "ninguno",
    "presumed": "Canales sacados de otros modelos de Nikon, sin confirmar en este.",
    "details": "Nikon {model}   Firmware {firmware}   Índice Wi-Fi {index}",
    "choose_title": "¿Dónde usas la cámara?",
    "choose_body": "Elige el lugar donde la usas ahora. Cada uno permite unos canales Wi-Fi distintos.",
    "europe": "Europa, Reino Unido, Turquía, Israel, India",
    "asia": "Asia, Oriente Medio, casi toda África",
    "north_america": "EE. UU., Canadá, México, Australia, Nueva Zelanda",
    "americas": "Resto de América",
    "georgia": "Georgia, Azerbaiyán, Argelia, Egipto, Marruecos",
    "current": "{region} (ahora)",
    "change": "Cambiar región",
    "untested_title": "Esta cámara no está probada",
    "untested_body": "Por eso la herramienta no le cambia la región. Si has investigado cuál es el "
    "valor de tu cámara, puedes ponerlo tú mismo.\n"
    "También puedes ayudar publicando su informe en GitHub. No lleva número de serie.",
    "by_hand": "Elegir el valor a mano",
    "gate_title": "Antes de elegir un valor a mano",
    "gate_body": "Lee los tres avisos y márcalos para continuar.",
    "gate_1": "Puede salir mal. La cámara podría quedarse sin Wi-Fi, dejar de funcionar bien o "
    "necesitar una reparación, y puede que la garantía no la cubra.",
    "gate_2": "He investigado qué valor necesita mi cámara, y sus canales están permitidos donde la "
    "uso. La herramienta no puede comprobarlo por mí.",
    "gate_3": "Si la cámara deja de encenderse o de responder por USB, no podré volver al valor "
    "original.",
    "continue": "Continuar",
    "by_hand_title": "Elegir el valor a mano",
    "value_now": "Valor actual: {index}",
    "value": "Valor",
    "change_value": "Cambiar valor",
    "undo": "Volver a la región original",
    "copy": "Copiar informe",
    "copied": "Informe copiado",
    "open_github": "Abrir GitHub",
    "confirm_title": "Antes de cambiarla",
    "confirm_region": "Región nueva: {region}",
    "confirm_untried": "Nadie ha contado todavía este cambio exacto en una cámara real. La cámara "
    "debería aceptarlo, pero serías la primera persona.",
    "confirm_not_offered": "Nikon no ofrece 5 GHz en este modelo en esta región, así que puede que "
    "no esté permitido. Compruébalo antes de seguir.",
    "confirm_body": "Es una beta sin ninguna garantía. La usas bajo tu responsabilidad.\n"
    "Cambia un ajuste interno y puede afectar a la garantía.\n"
    "Usa solo canales permitidos donde estás.\n"
    "Carga la batería y no toques el cable hasta que termine.",
    "confirm_value": "Valor nuevo: {index}   Canales de 5 GHz: {channels}",
    "confirm_value_body": "Carga la batería y no toques el cable hasta que termine.",
    "accept": "Uso la cámara en esta región y acepto el riesgo",
    "undo_title": "¿Volver a la región original?",
    "undo_body": "La cámara recuperará el valor que tenía antes de usar esta herramienta por primera "
    "vez. No toques el cable hasta que termine.",
    "back": "Cancelar",
    "changed_title": "Cambiada. Ahora reinicia la cámara",
    "changed_body": "Apaga la cámara, enciéndela y compruébala otra vez. Después, busca tu red de "
    "5 GHz en la cámara.",
    "changed_note": "La cámara tiene el valor nuevo, aunque no lo confirmó de la forma habitual. "
    "Si publicas un informe, incluye esto: {detail}",
    "rejected_title": "La cámara no confirmó el cambio",
    "unsure_title": "La conexión falló durante el cambio",
    "uncertain_body": "Puede que se haya aplicado o puede que no. No repitas el cambio. Apaga la "
    "cámara, enciéndela, compruébala y cuenta en GitHub lo que ves.\n\n{detail}",
    "problem_title": "No se ha podido comprobar la cámara",
    "nothing_changed": "No se ha cambiado nada.",
    "no_camera": "No se encuentra ninguna Nikon. Revisa el cable, enciende la cámara y pulsa el "
    "disparador a medias para despertarla.",
    "many_cameras": "Hay más de una Nikon conectada. Deja solo una.",
    "unknown_model": "'{model}' no es una Nikon Z, así que la herramienta no ha hecho nada.",
    "not_tested": "El cambio de región no se ha probado en esta cámara.",
    "not_expected": "El índice Wi-Fi de la cámara es {index}, así que este cambio no procede.",
    "no_serial": "La cámara oculta su número de serie y no se puede guardar su valor original con "
    "seguridad.",
    "no_backup": "En este ordenador no hay una copia válida del valor original de esta cámara.",
    "low_battery": "La batería está al {level}%. Cárgala al menos al {minimum}%.",
    "install_failed": "No se ha podido descargar el componente. Revisa tu conexión a internet."
    "\n\n{detail}",
    "unexpected": "Comprueba que la cámara esté encendida y despierta, y que ningún otro programa "
    "la esté usando.\n\n{detail}",
    "broken_title": "La ventana ha fallado",
    "broken_body": "Cierra el programa, ábrelo otra vez y comprueba la cámara para ver su valor actual. "
    "Por favor, publica este texto en GitHub:\n\n{detail}",
    "wait": "Se está cambiando la cámara. Espera a que termine antes de cerrar.",
}


def system_is_spanish() -> bool:
    try:
        name = locale.getlocale()[0] or os.environ.get("LANG", "")
    except ValueError:
        name = ""
    return name.lower().startswith(("es", "spanish"))


# ------------------------------------------------------------------ window ----

LIGHT = {
    "ink": "#16243A",
    "soft": "#55657C",
    "paper": "#FFFFFF",
    "line": "#D5DDE7",
    "signal": "#0B6E8A",
    "signal_over": "#085468",
    "on_signal": "#FFFFFF",
    "warn": "#B3362B",
    "off": "#8FA3B5",
    "on_off": "#F2F5F8",
}
DARK = {
    "ink": "#E6EDF5",
    "soft": "#9FB1C5",
    "paper": "#1C2736",
    "line": "#43546A",
    "signal": "#58B9D6",
    "signal_over": "#86D0E5",
    "on_signal": "#0F1A27",
    "warn": "#FF9283",
    "off": "#3A4A5E",
    "on_off": "#9FB1C5",
}


def system_is_dark() -> bool:
    try:
        if sys.platform == "win32":
            import winreg

            path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            done = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True, text=True
            )
            return done.stdout.strip() == "Dark"
    except OSError:
        pass
    return False


class Worker:
    """One thread for all camera work: Windows ties the connection to its thread."""

    def __init__(self):
        self.jobs, self.results = queue.Queue(), queue.Queue()
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            work, done = self.jobs.get()
            try:
                result = work()
            except BaseException as exc:
                result = exc
            self.results.put((done, result))


class App:
    WIDTH = 612

    def __init__(self, root, spanish: bool | None = None, dark: bool | None = None):
        import tkinter as tk
        from tkinter import font

        self.tk, self.root = tk, root
        self.text = ES if (system_is_spanish() if spanish is None else spanish) else EN
        self.color = DARK if (system_is_dark() if dark is None else dark) else LIGHT
        self.worker, self.changing, self.status = Worker(), False, None
        self.choice, self.value = None, None  # region, or value chosen by hand
        self.scale = max(1.0, root.winfo_fpixels("1i") / 96)
        families = set(font.families(root))
        family = next(
            (f for f in ("Segoe UI", "Helvetica Neue", "Inter", "DejaVu Sans") if f in families),
            "TkDefaultFont",
        )
        fixed = next(
            (f for f in ("Consolas", "Menlo", "DejaVu Sans Mono") if f in families), "TkFixedFont"
        )
        self.fonts = {
            "title": font.Font(root, family=family, size=17, weight="bold"),
            "body": font.Font(root, family=family, size=10),
            "strong": font.Font(root, family=family, size=10, weight="bold"),
            "small": font.Font(root, family=family, size=9),
            "list": font.Font(root, family=fixed, size=10),
        }
        root.title("Nikon Z 5 GHz Wi-Fi fix")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.report_callback_exception = self.screen_failed
        self.page = tk.Frame(root, padx=self.px(32), pady=self.px(24))
        self.page.pack(fill="both", expand=True)
        self.paint_window()
        self.show(self.start)
        self.poll()

    # -- building blocks --
    def px(self, value: float) -> int:
        return round(value * self.scale)

    def t(self, key, **values) -> str:
        return self.text[key].format(**values)

    def show(self, screen, *args):
        """Draw a screen, and remember it so the language can change in place."""
        self.current = (screen, args)
        for child in self.page.winfo_children():
            child.destroy()
        # keeps every screen equally wide
        self.tk.Frame(self.page, bg=self.color["paper"], width=self.px(self.WIDTH), height=1).pack()
        screen(*args)
        self.fit()
        self.root.after(200, self.fit)  # Windows may still be resizing it

    def fit(self):
        """The window follows its content, even if the system fixed its size before."""
        root = self.root
        root.geometry("")
        root.update_idletasks()
        needed = root.winfo_reqwidth(), root.winfo_reqheight()
        if (root.winfo_width(), root.winfo_height()) != needed and root.winfo_ismapped():
            root.geometry("{}x{}".format(*needed))

    def screen_failed(self, kind, error, trace):
        """Tk hides errors by default, which would leave half a screen."""
        if self.current[0] != self.broken:
            self.show(self.broken, f"{kind.__name__}: {error}")

    def broken(self, detail):
        self.heading(self.t("broken_title"), self.t("broken_body", detail=detail))
        self.footer()

    def paint_window(self):
        self.root.configure(bg=self.color["paper"])
        self.page.configure(bg=self.color["paper"])
        if sys.platform == "win32":  # dark title bar, where Windows supports it
            import ctypes

            try:
                self.root.update_idletasks()
                dark = ctypes.c_int(self.color is DARK)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    ctypes.c_void_p(ctypes.windll.user32.GetParent(self.root.winfo_id())),
                    20,
                    ctypes.byref(dark),
                    ctypes.sizeof(dark),
                )
            except (AttributeError, OSError):
                pass

    def label(self, text, font="body", color=None, pady=(0, 0)):
        item = self.tk.Label(
            self.page,
            text=text,
            font=self.fonts[font],
            fg=color or self.color["ink"],
            bg=self.color["paper"],
            justify="left",
            anchor="w",
            bd=0,
            padx=0,
            wraplength=self.px(self.WIDTH),
        )
        item.pack(fill="x", pady=tuple(self.px(p) for p in pady))
        return item

    def heading(self, title, body):
        self.label(title, "title")
        for number, line in enumerate(body.split("\n")):
            self.label(line, pady=(10 if number == 0 else 4, 0))

    def buttons(self, *items):
        """Each item is (text, command, is_main)."""
        row = self.tk.Frame(self.page, bg=self.color["paper"])
        row.pack(fill="x", pady=(self.px(24), 0))
        made = []
        for text, command, main in items:
            button = self.tk.Button(
                row,
                text=text,
                command=command,
                font=self.fonts["strong"],
                cursor="hand2",
                fg=self.color["on_signal"] if main else self.color["signal"],
                bg=self.color["signal"] if main else self.color["paper"],
                activeforeground=self.color["on_signal"] if main else self.color["signal_over"],
                activebackground=self.color["signal_over"] if main else self.color["paper"],
                disabledforeground=self.color["on_off"] if main else self.color["soft"],
                relief="flat",
                bd=0,
                padx=self.px(18 if main else 10),
                pady=self.px(9),
                highlightthickness=2,
                highlightbackground=self.color["paper"],
                highlightcolor=self.color["ink"],
            )
            button.pack(side="left", padx=(0, self.px(8)))
            button.bind("<Return>", lambda event: event.widget.invoke())
            made.append(button)
        made[0].focus_set()
        return made

    def accept_buttons(self, texts, action, back):
        """The main button stays off until every box is ticked."""
        ticks = [self.tk.BooleanVar(self.root, False) for _ in texts]

        def toggle():
            ready = all(tick.get() for tick in ticks)
            made[0].configure(
                state="normal" if ready else "disabled",
                bg=self.color["signal" if ready else "off"],
            )

        boxes = []
        for number, (text, tick) in enumerate(zip(texts, ticks)):  # noqa: B905
            box = self.tk.Checkbutton(
                self.page,
                text=text,
                variable=tick,
                command=toggle,
                anchor="w",
                justify="left",
                wraplength=self.px(self.WIDTH - 40),
                font=self.fonts["strong"],
                fg=self.color["ink"],
                bg=self.color["paper"],
                activebackground=self.color["paper"],
                selectcolor=self.color["paper"],
                activeforeground=self.color["ink"],
                highlightthickness=2,
                highlightbackground=self.color["paper"],
                highlightcolor=self.color["ink"],
                bd=0,
                cursor="hand2",
            )
            box.pack(fill="x", pady=(self.px(10 if number else 20), 0))
            boxes.append(box)
        made = self.buttons((*action, True), (self.t("back"), back, False))
        toggle()
        boxes[0].focus_set()

    def links(self, *items):
        """A second row, for less common actions. Each item is (text, command)."""
        row = self.tk.Frame(self.page, bg=self.color["paper"])
        row.pack(fill="x", pady=(self.px(14), 0))
        made = [self.link(row, *item) for item in items]
        for button in made:
            button.pack(side="left", padx=(0, self.px(20)))
        return made

    def link(self, row, text, command):
        return self.tk.Button(
            row,
            text=text,
            command=command,
            font=self.fonts["small"],
            fg=self.color["signal"],
            bg=self.color["paper"],
            activebackground=self.color["paper"],
            activeforeground=self.color["signal_over"],
            relief="flat",
            bd=0,
            padx=0,
            cursor="hand2",
            highlightthickness=2,
            highlightbackground=self.color["paper"],
            highlightcolor=self.color["ink"],
        )

    def footer(self):
        self.tk.Frame(self.page, bg=self.color["line"], height=1).pack(
            fill="x", pady=(self.px(24), self.px(8))
        )
        row = self.tk.Frame(self.page, bg=self.color["paper"])
        row.pack(fill="x")
        self.tk.Label(
            row,
            text=f"Beta {__version__}",
            font=self.fonts["small"],
            fg=self.color["soft"],
            bg=self.color["paper"],
            bd=0,
            padx=0,
        ).pack(side="left")
        for text, command in (
            (self.t("language"), self.switch_language),
            (self.t("light" if self.color is DARK else "dark"), self.switch_theme),
        ):
            self.link(row, text, command).pack(side="right", padx=(self.px(16), 0))

    def channel_table(self, status, two_rows=False):
        """Writes the channels. With two rows, returns a function to preview an index.

        The second row stays hidden until that function is called with an index.
        """
        if status.rules is None:
            self.label(self.t("undecoded"), "strong", pady=(20, 6))
            return lambda index: None
        paper, ink = self.color["paper"], self.color["ink"]
        table = self.tk.Frame(self.page, bg=paper)
        table.pack(fill="x", pady=(self.px(20), 0))
        table.columnconfigure(0, minsize=self.px(150))  # columns stay put

        def cell(row, column, text, font, color):
            item = self.tk.Label(
                table, text=text, font=self.fonts[font], fg=color, bg=paper, bd=0, padx=0
            )
            item.grid(
                row=row, column=column, sticky="w", padx=(0, self.px(28)), pady=(0, self.px(6))
            )
            return item

        cell(0, 1, self.t("band_low"), "small", self.color["soft"])
        cell(0, 2, self.t("band_high"), "small", self.color["soft"])
        low, high = status.rules
        cell(1, 0, self.t("row_camera"), "body", ink)
        cell(1, 1, low, "strong", ink)
        cell(1, 2, high or self.t("none"), "strong", ink)
        if not two_rows:
            return None
        new_name = cell(2, 0, self.t("row_new"), "body", ink)
        new_low = cell(2, 1, "", "strong", self.color["signal"])
        new_high = cell(2, 2, "", "strong", self.color["signal"])
        new_row = (new_name, new_low, new_high)
        line = self.tk.Frame(table, bg=paper)
        gained, lost = (
            self.tk.Label(line, font=self.fonts["strong"], fg=color, bg=paper, bd=0, padx=0)
            for color in (self.color["signal"], self.color["warn"])
        )

        def preview(index):
            for item in (*new_row, line):
                item.grid_remove()
            if index is None:
                return
            for item in new_row:
                item.grid()
            line.grid(row=3, column=0, columnspan=3, sticky="w", pady=(self.px(2), 0))
            low, high = rules_for(index)
            new_low.configure(text=low)
            new_high.configure(text=high)
            now, new = expand(status.rules[1]), expand(high)
            added, gone = new - now, now - new
            gained.pack_forget()
            lost.pack_forget()
            if added or not gone:
                text = self.t("adds", channels=describe(added)) if added else self.t("same")
                gained.configure(text=text, fg=self.color["signal" if added else "soft"])
                gained.pack(side="left", padx=(0, self.px(20)))
            if gone:
                lost.configure(text=self.t("loses", channels=describe(gone)))
                lost.pack(side="left")

        preview(None)
        return preview

    # -- screens --
    def start(self):
        if not component_ready():
            self.heading(self.t("install_title"), self.t("install_body"))
            self.buttons((self.t("install"), self.do_install, True))
        else:
            self.heading(self.t("start_title"), self.t("start_body"))
            self.buttons((self.t("check"), self.do_check, True))
        self.footer()

    def busy(self, title_key, body_key=None):
        self.label(self.t(title_key), "title")
        if body_key:
            self.label(self.t(body_key), pady=(10, 0))

    def result(self, status):
        if status.tested:
            self.choose(status)
        else:
            self.heading(self.t("untested_title"), self.t("untested_body"))
            self.channel_table(status)
            self.camera_details(status)
            items = [(self.t("by_hand"), lambda: self.show(self.gate, status), True)]
            if status.can_undo:
                items.append((self.t("undo"), lambda: self.show(self.confirm_undo), False))
            self.buttons(*items, (self.t("check_again"), self.do_check, False))
            links = self.links(
                (self.t("copy"), lambda: self.copy(status, links[0])),
                (
                    self.t("open_github"),
                    lambda: webbrowser.open(f"{PROJECT}/issues/new?template=camera-report.md"),
                ),
            )
        self.footer()

    def camera_details(self, status):
        self.label(
            self.t(
                "details",
                model=model_name(status.model),
                firmware=status.firmware,
                index=status.index,
            ),
            "small",
            self.color["soft"],
            pady=(8, 0),
        )
        if status.rules and not status.confirmed:
            self.label(self.t("presumed"), "small", self.color["soft"], pady=(2, 0))

    def choose(self, status):
        self.heading(self.t("choose_title"), self.t("choose_body"))
        current, regions = status.region_name, REGIONS[status.model]
        chosen = self.tk.StringVar(self.root, self.choice or "")
        options = self.tk.Frame(self.page, bg=self.color["paper"])
        options.pack(fill="x", pady=(self.px(14), 0))

        def update():
            """Compare only when a region other than the current one is chosen."""
            self.choice = chosen.get() or None
            is_new = self.choice is not None and self.choice != current
            preview(regions[self.choice] if is_new else None)
            made[0].configure(
                state="normal" if is_new else "disabled",
                bg=self.color["signal" if is_new else "off"],
            )
            (radios[self.choice] if self.choice else self.page).focus_set()
            self.root.after_idle(self.fit)  # the comparison needs more room

        radios = {}
        for name in regions:
            text = self.t(name)
            option = self.tk.Radiobutton(
                options,
                text=self.t("current", region=text) if name == current else text,
                value=name,
                variable=chosen,
                command=update,
                anchor="w",
                font=self.fonts["body"],
                fg=self.color["ink"],
                bg=self.color["paper"],
                activebackground=self.color["paper"],
                activeforeground=self.color["ink"],
                selectcolor=self.color["paper"],
                highlightthickness=2,
                highlightbackground=self.color["paper"],
                highlightcolor=self.color["ink"],
                bd=0,
                cursor="hand2",
                tristatevalue="-",
            )
            option.pack(fill="x")
            radios[name] = option
        preview = self.channel_table(status, two_rows=True)
        self.camera_details(status)
        items = [(self.t("change"), lambda: self.show(self.confirm, chosen.get()), True)]
        if status.can_undo:
            items.append((self.t("undo"), lambda: self.show(self.confirm_undo), False))
        made = self.buttons(*items, (self.t("check_again"), self.do_check, False))
        links = self.links(
            (self.t("by_hand"), lambda: self.show(self.gate, status)),
            (self.t("copy"), lambda: self.copy(status, links[1])),
        )
        update()

    def gate(self, status):
        self.heading(self.t("gate_title"), self.t("gate_body"))
        self.accept_buttons(
            [self.t("gate_1"), self.t("gate_2"), self.t("gate_3")],
            (self.t("continue"), lambda: self.show(self.by_hand, status)),
            lambda: self.show(self.result, status),
        )
        self.footer()

    def by_hand(self, status):
        known = list(KNOWN_VALUES)
        self.heading(self.t("by_hand_title"), self.t("value_now", index=status.index))
        columns = "{:>5}   {:>3}   {:<7}   {}"
        titles = columns.format(self.t("value"), "MHz", "2.4 GHz", "5 GHz")
        self.label(titles, "list", self.color["soft"], pady=(14, 2)).configure(padx=self.px(6))
        frame = self.tk.Frame(self.page, bg=self.color["paper"])
        frame.pack(fill="x")
        values = self.tk.Listbox(
            frame,
            height=9,
            font=self.fonts["list"],
            fg=self.color["ink"],
            bg=self.color["paper"],
            selectforeground=self.color["on_signal"],
            selectbackground=self.color["signal"],
            exportselection=False,
            activestyle="none",
            relief="flat",
            bd=self.px(4),
            highlightthickness=1,
            highlightbackground=self.color["line"],
            highlightcolor=self.color["ink"],
        )
        for index, (width, low, high) in KNOWN_VALUES.items():
            text = columns.format(index, width, low, high or self.t("none"))
            values.insert("end", self.t("current", region=text) if index == status.index else text)
        bar = self.tk.Scrollbar(frame, command=values.yview)
        values.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        values.pack(side="left", fill="x", expand=True)
        made = self.buttons(
            (self.t("change_value"), lambda: self.show(self.confirm_value, self.value), True),
            (self.t("back"), lambda: self.show(self.result, status), False),
        )

        def update(event=None):
            picked = values.curselection()
            self.value = known[picked[0]] if picked else None
            is_new = self.value is not None and self.value != status.index
            made[0].configure(
                state="normal" if is_new else "disabled",
                bg=self.color["signal" if is_new else "off"],
            )

        shown = status.index if self.value is None else self.value
        if self.value is not None:
            values.selection_set(known.index(self.value))
        if shown in KNOWN_VALUES:
            values.yview(max(0, known.index(shown) - 4))
        values.bind("<<ListboxSelect>>", update)
        update()
        values.focus_set()
        self.footer()

    def confirm_value(self, value):
        """The warnings were accepted before choosing the value."""
        channels = rules_for(value)[1] or self.t("none")
        self.label(self.t("confirm_title"), "title")
        text = self.t("confirm_value", index=value, channels=channels)
        self.label(text, "strong", pady=(10, 4))
        self.label(self.t("confirm_value_body"), pady=(4, 0))
        made = self.buttons(
            (self.t("change_value"), lambda: self.do_change(value, True), True),
            (self.t("back"), lambda: self.show(self.by_hand, self.status), False),
        )
        made[1].focus_set()
        self.footer()

    def confirm(self, region):
        status = self.status
        target = REGIONS[status.model][region]
        self.label(self.t("confirm_title"), "title")
        self.label(self.t("confirm_region", region=self.t(region)), "strong", pady=(10, 4))
        for line in self.t("confirm_body").split("\n"):
            self.label(line, pady=(4, 0))
        if (status.model, status.firmware, target) not in TRIED:
            self.label(self.t("confirm_untried"), "strong", self.color["warn"], pady=(12, 0))
        if (status.model, region) in NOT_OFFERED:
            self.label(self.t("confirm_not_offered"), "strong", self.color["warn"], pady=(12, 0))
        self.accept_buttons(
            [self.t("accept")],
            (self.t("change"), lambda: self.do_change(target)),
            lambda: self.show(self.result, status),
        )
        self.footer()

    def confirm_undo(self):
        self.heading(self.t("undo_title"), self.t("undo_body"))
        made = self.buttons(
            (self.t("undo"), lambda: self.do_change(None), True),
            (self.t("back"), lambda: self.show(self.result, self.status), False),
        )
        made[1].focus_set()
        self.footer()

    def changed(self, kind, detail):
        if kind == "changed":
            self.heading(self.t("changed_title"), self.t("changed_body"))
            if detail:
                note = self.t("changed_note", detail=detail)
                self.label(note, "small", self.color["soft"], pady=(10, 0))
        else:
            self.heading(self.t(f"{kind}_title"), self.t("uncertain_body", detail=detail))
        self.buttons((self.t("check_again"), self.do_check, True))
        self.footer()

    def problem(self, key, values):
        self.label(self.t("problem_title"), "title")
        self.label(self.t(key, **values), pady=(10, 0))
        if key != "install_failed":
            self.label(self.t("nothing_changed"), pady=(10, 0))
        retry = (
            ("install", self.do_install)
            if key == "install_failed"
            else ("check_again", self.do_check)
        )
        self.buttons((self.t(retry[0]), retry[1], True))
        self.footer()

    # -- actions --
    def run(self, work, done):
        self.worker.jobs.put((work, done))

    def poll(self):
        try:
            while True:
                done, result = self.worker.results.get_nowait()
                self.changing = False
                if isinstance(result, Problem):
                    self.show(self.problem, result.key, result.values)
                elif isinstance(result, BaseException):
                    self.show(
                        self.problem, "unexpected", {"detail": str(result) or type(result).__name__}
                    )
                else:
                    done(result)
        except queue.Empty:
            pass
        finally:  # one broken screen must not freeze the window
            self.timer = self.root.after(80, self.poll)

    def do_install(self):
        self.show(self.busy, "installing")
        self.run(install_component, lambda _: self.show(self.start))

    def do_check(self):
        self.status = None
        self.show(self.busy, "reading")

        def done(status):
            self.status, self.choice, self.value = status, None, None
            self.show(self.result, status)

        self.run(check, done)

    def do_change(self, target, by_hand=False):
        self.changing = True
        self.show(self.busy, "writing", "writing_body")
        self.run(lambda: change(target, by_hand), lambda result: self.show(self.changed, *result))

    def copy(self, status, button):
        self.root.clipboard_clear()
        self.root.clipboard_append(status.report())
        button.configure(text=self.t("copied"))

    def switch_language(self):
        self.text = EN if self.text is ES else ES
        self.redraw()

    def switch_theme(self):
        self.color = LIGHT if self.color is DARK else DARK
        self.paint_window()
        self.redraw()

    def redraw(self):
        screen, args = self.current
        self.show(screen, *args)

    def close(self):
        if self.changing:
            from tkinter import messagebox

            messagebox.showwarning(self.root.title(), self.t("wait"))
            return
        self.root.after_cancel(self.timer)
        self.root.destroy()


def describe(channels: set[int]) -> str:
    """{36, 40, 44, 48} -> '36-48', group by group."""
    parts = []
    for group in CHANNEL_GROUPS:
        run = []
        for channel in [*group, None]:
            if channel in channels:
                run.append(channel)
            elif run:
                parts.append(f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0]))
                run = []
    return ", ".join(parts)


def without_console() -> bool:
    """On Windows, reopen without the black console window. True if reopened."""
    program = Path(sys.executable)
    if sys.platform != "win32" or program.name.lower() != "python.exe":
        return False
    windowed = program.with_name("pythonw.exe")
    if not windowed.exists():
        return False
    try:
        subprocess.Popen([str(windowed), os.path.abspath(__file__)], close_fds=True)
    except OSError:
        return False
    return True


def main():
    if without_console():
        return
    try:
        import tkinter as tk
    except ImportError:
        sys.exit(
            "Python was installed without its window toolkit (tkinter).\n"
            "Windows and macOS: install Python from python.org. "
            "Debian and Ubuntu: sudo apt install python3-tk"
        )
    if sys.platform == "win32":
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
