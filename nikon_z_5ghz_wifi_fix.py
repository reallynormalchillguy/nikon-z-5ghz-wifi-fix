#!/usr/bin/env python3
"""Fix 5 GHz Wi-Fi on imported Nikon Z cameras. Double-click to open.

Shows which Wi-Fi channels the camera may use, and changes its Wi-Fi region to
the place where you use it. Checking only reads. Cameras on which nobody has
tried the change yet can be changed too, after a clear warning. If there is no
list of regions for a camera, its owner can choose the value by hand. No
firmware is modified.

Needs Python 3.10+. The first time, it offers to download its USB component,
nzlang by Vladislav Sorokin (MIT), into its own folder.

https://github.com/reallynormalchillguy/nikon-z-5ghz-wifi-fix        MIT licence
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
import webbrowser
from dataclasses import dataclass
from pathlib import Path

__version__ = "0.5.0b1"
PROJECT = "https://github.com/reallynormalchillguy/nikon-z-5ghz-wifi-fix"
FOLDER = Path.home() / ".nikon-z-5ghz-wifi-fix"
NZLANG = "1.1.3"  # exact on purpose: we use internal functions of this version
MIN_BATTERY = 30


# ---------------------------------------------------------------- cameras ----

# Model and firmware on which the change has worked on a real camera.
TESTED = {("ZR", "2.00")}

# Changes that somebody has actually made on a real camera: model, firmware, new index.
TRIED = {("ZR", "2.00", 6)}

# The regions in Nikon's manual for each model, and the Wi-Fi index with those channels.
# They differ: "Europe" is 6 on a ZR and 10 on a Z f. Never copy them between models.
# Models that are missing here are only read. Sources in docs/TECHNICAL.md.
_ZR = {"europe": 6, "asia": 16, "north_america": 22, "americas": 24, "georgia": 10}
_ZF = {"europe_only": 10, "asia_africa_oceania": 7, "usa": 22, "americas": 24, "georgia_only": 16}
_Z5 = {"all_but_americas": 7, "usa": 22, "americas": 24}
REGIONS = {
    "ZR": _ZR,
    "Z5II": _ZR,
    "Z6III": {"europe": 6, "asia": 16, "north_america": 22, "americas": 24, "ukraine": 10},
    "Z50II": {
        "europe_north_africa": 10,
        "asia": 16,
        "india": 6,
        "north_america": 22,
        "americas": 24,
    },
    "Z8": {
        "europe_turkey_israel": 6,
        "asia_z8": 16,
        "usa": 31,
        "americas": 39,
        "australia": 22,
        "ukraine_russia": 10,
        "india": 25,
        "africa_z8": 7,
    },
    "ZF": _ZF,
    "Z9": _ZF,
    "Z6II": _ZF,
    "Z7II": _ZF,
    "Z5": _Z5,
    "ZFC": _Z5,
}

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

# Wi-Fi index: (2.4 GHz channels, 5 GHz channels). Details in docs/TECHNICAL.md.
_RULES = (
    (range(1, 4), "1-13", "36-64, 100-140"),
    (range(4, 7), "1-13", "36-64, 100-140, 149-165"),
    (range(7, 8), "1-11", ""),
    (range(8, 11), "1-11", "36-64"),
    (range(14, 17), "1-11", "149-161"),
    (range(17, 20), "1-11", "36-64, 100-132, 149-161"),
    (range(20, 23), "1-11", "36-64, 100-116, 132-140, 149-165"),
    (range(23, 25), "1-11", "36-64, 149-161"),
    (range(25, 26), "1-13", "36-64, 149-165"),
    # From here on, only seen in the Z8.
    (range(29, 32), "1-11", "36-48, 100-116, 132-140, 149-165"),
    (range(32, 35), "1-11", "52-64, 100-116, 132-140, 149-165"),
    (range(35, 38), "1-11", "100-116, 132-140, 149-165"),
    (range(38, 40), "1-11", "36-48, 149-161"),
    (range(40, 42), "1-11", "52-64, 149-161"),
    (range(42, 45), "1-11", "52-64"),
    (range(45, 48), "1-11", "36-48"),
    (range(48, 51), "1-13", "52-64, 100-140, 149-165"),
    (range(51, 54), "1-13", "100-140, 149-165"),
)
# What can be chosen by hand: every value whose channels are known.
KNOWN_VALUES = tuple(index for ids, _, _ in _RULES for index in ids)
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
    return next(((low, high) for ids, low, high in _RULES if index in ids), None)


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
    def writable(self) -> bool:
        """Can the tool suggest regions? If not, the value can still be chosen by hand.

        The value the camera had at first must be one that Nikon's manual explains.
        If it is not, the list of regions may not apply to this camera.
        """
        first = self.index if self.original is None else self.original
        return self.rules is not None and region_of(self.model, first) is not None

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


def change(target: int | None, by_hand: bool = False) -> tuple[str, str]:
    """Write once, after repeating every check on the camera connected now.

    target is the index of one of the model's REGIONS, or None to go back to the original.
    With by_hand, it can be any of KNOWN_VALUES, on any Nikon Z.
    Returns ("changed" | "rejected" | "unsure", detail).
    """

    def work(camera, model, firmware):
        status, path = _read_status(camera, model, firmware)
        if target is not None and not by_hand and not status.writable:
            raise Problem("no_regions")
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
        try:
            accepted, detail = camera.set_wifi_index(new)
            if not accepted:
                return "rejected", detail
            return "changed", str(camera.read_region()[1])
        except Exception as exc:  # the order may have reached the camera
            return "unsure", str(exc) or type(exc).__name__

    # Leaving service mode can also fail once the change is done; keep the result.
    result = []
    try:
        return _with_camera(lambda *args: result.append(work(*args)) or result[0])
    except Problem:
        raise
    except Exception:
        if result:
            return result[0]
        raise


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
    "ukraine": "Ukraine, Algeria, Egypt, Morocco",
    "europe_north_africa": "Europe, UK, Turkey, Israel, Algeria, Egypt, Morocco",
    "india": "India",
    "europe_only": "Europe",
    "asia_africa_oceania": "Asia, Africa, Oceania",
    "usa": "USA, Canada, Mexico",
    "georgia_only": "Georgia",
    "all_but_americas": "Europe, Asia, Africa, Oceania",
    "europe_turkey_israel": "Europe, UK, Turkey, Israel",
    "ukraine_russia": "Ukraine, Russia, Belarus, Kazakhstan",
    "australia": "Australia, New Zealand, Fiji",
    "asia_z8": "Asia, except India, Taiwan, Pakistan, Bangladesh",
    "africa_z8": "Africa, Middle East, Taiwan, Pakistan, Bangladesh",
    "current": "{region} (now)",
    "untested": "Not tested on this camera yet. You can try it at your own risk.",
    "change": "Change region",
    "no_list_title": "No list of regions for this camera",
    "no_list_body": "The tool does not know which value belongs to each region on it. If you have "
    "found out, you can choose the value by hand. You can also help by posting its report on "
    "GitHub. The report has no serial number.",
    "by_hand": "Choose the value by hand",
    "by_hand_title": "Choose the value by hand",
    "by_hand_body": "Only if you have found out which value your camera needs. The best clue is the "
    "report of another camera of the same model, sold where you use yours.",
    "by_hand_note": "Values with the same channels differ in their maximum channel width. From 29 on, "
    "they have only been seen in the Z8.",
    "value": "Value",
    "row_value": "With this value",
    "change_value": "Change value",
    "undo": "Go back to the original region",
    "copy": "Copy report",
    "copied": "Report copied",
    "open_github": "Open GitHub",
    "confirm_title": "Before you change it",
    "confirm_region": "New region: {region}",
    "confirm_untried": "Nobody has reported this exact change on a real camera yet. The camera "
    "should accept it, but you would be the first.",
    "confirm_body": "This is a beta, with no guarantee. You use it at your own risk.\n"
    "It changes one internal setting and may affect your warranty.\n"
    "Use only channels that are allowed where you are.\n"
    "Charge the battery, and leave the cable alone until it finishes.",
    "confirm_untested": "Nobody has tried this on a Nikon {model} with firmware {firmware}. The camera "
    "may reject the change. If it understands the command differently, it could "
    "stop working properly and need a repair.",
    "confirm_value": "New value: {index}   5 GHz channels: {channels}",
    "confirm_by_hand": "You have chosen this value by hand, and the tool does not know whether it is "
    "right for a Nikon {model}. The camera may reject it, lose its Wi-Fi or, at worst, stop working "
    "properly and need a repair.",
    "accept_by_hand": "I have looked into this value and accept the risk",
    "accept": "I use the camera in this region and accept the risk",
    "accept_untested": "I use it in this region, and I want to try even though it is not tested",
    "undo_title": "Go back to the original region?",
    "undo_body": "The camera will return to the value it had before you first used this tool. Leave "
    "the cable alone until it finishes.",
    "back": "Cancel",
    "changed_title": "Changed. Now restart the camera",
    "changed_body": "Switch the camera off and on again, then check it once more. After that, look "
    "for your 5 GHz network on the camera.",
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
    "no_regions": "There is no list of regions for this camera.",
    "not_expected": "The camera's Wi-Fi index is {index}, so this change does not apply.",
    "no_serial": "The camera hides its serial number, so its original value cannot be saved safely.",
    "no_backup": "There is no valid copy of this camera's original value on this computer.",
    "low_battery": "The battery is at {level}%. Charge it to at least {minimum}%.",
    "install_failed": "The component could not be downloaded. Check your internet connection.\n\n{detail}",
    "unexpected": "Make sure the camera is on and awake, and that no other program is using "
    "it.\n\n{detail}",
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
    "ukraine": "Ucrania, Argelia, Egipto, Marruecos",
    "europe_north_africa": "Europa, Reino Unido, Turquía, Israel, Argelia, Egipto, Marruecos",
    "india": "India",
    "europe_only": "Europa",
    "asia_africa_oceania": "Asia, África, Oceanía",
    "usa": "EE. UU., Canadá, México",
    "georgia_only": "Georgia",
    "all_but_americas": "Europa, Asia, África, Oceanía",
    "europe_turkey_israel": "Europa, Reino Unido, Turquía, Israel",
    "ukraine_russia": "Ucrania, Rusia, Bielorrusia, Kazajistán",
    "australia": "Australia, Nueva Zelanda, Fiyi",
    "asia_z8": "Asia, menos India, Taiwán, Pakistán, Bangladés",
    "africa_z8": "África, Oriente Medio, Taiwán, Pakistán, Bangladés",
    "current": "{region} (ahora)",
    "untested": "Sin probar todavía en esta cámara. Puedes intentarlo bajo tu responsabilidad.",
    "change": "Cambiar región",
    "no_list_title": "No hay lista de regiones para esta cámara",
    "no_list_body": "La herramienta no sabe qué valor corresponde a cada región en ella. Si lo has "
    "averiguado, puedes elegir el valor a mano. También puedes ayudar publicando su informe en "
    "GitHub. El informe no lleva número de serie.",
    "by_hand": "Elegir el valor a mano",
    "by_hand_title": "Elegir el valor a mano",
    "by_hand_body": "Solo si has averiguado qué valor necesita tu cámara. La mejor pista es el "
    "informe de otra cámara del mismo modelo, vendida donde tú usas la tuya.",
    "by_hand_note": "Los valores con los mismos canales se diferencian en el ancho de canal máximo. "
    "Del 29 en adelante solo se han visto en la Z8.",
    "value": "Valor",
    "row_value": "Con este valor",
    "change_value": "Cambiar valor",
    "undo": "Volver a la región original",
    "copy": "Copiar informe",
    "copied": "Informe copiado",
    "open_github": "Abrir GitHub",
    "confirm_title": "Antes de cambiarla",
    "confirm_region": "Región nueva: {region}",
    "confirm_untried": "Nadie ha contado todavía este cambio exacto en una cámara real. La cámara "
    "debería aceptarlo, pero serías la primera persona.",
    "confirm_body": "Es una beta sin ninguna garantía. La usas bajo tu responsabilidad.\n"
    "Cambia un ajuste interno y puede afectar a la garantía.\n"
    "Usa solo canales permitidos donde estás.\n"
    "Carga la batería y no toques el cable hasta que termine.",
    "confirm_untested": "Nadie ha probado esto en una Nikon {model} con firmware {firmware}. Puede que "
    "la cámara rechace el cambio. Si entiende la orden de otra forma, podría "
    "dejar de funcionar bien y necesitar una reparación.",
    "confirm_value": "Valor nuevo: {index}   Canales de 5 GHz: {channels}",
    "confirm_by_hand": "Has elegido este valor a mano, y la herramienta no sabe si es el correcto para "
    "una Nikon {model}. La cámara puede rechazarlo, quedarse sin Wi-Fi o, en el peor caso, dejar de "
    "funcionar bien y necesitar una reparación.",
    "accept_by_hand": "He investigado este valor y acepto el riesgo",
    "accept": "Uso la cámara en esta región y acepto el riesgo",
    "accept_untested": "La uso en esta región y quiero probar aunque no esté comprobado",
    "undo_title": "¿Volver a la región original?",
    "undo_body": "La cámara recuperará el valor que tenía antes de usar esta herramienta por primera "
    "vez. No toques el cable hasta que termine.",
    "back": "Cancelar",
    "changed_title": "Cambiada. Ahora reinicia la cámara",
    "changed_body": "Apaga la cámara, enciéndela y compruébala otra vez. Después, busca tu red de "
    "5 GHz en la cámara.",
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
    "no_regions": "No hay lista de regiones para esta cámara.",
    "not_expected": "El índice Wi-Fi de la cámara es {index}, así que este cambio no procede.",
    "no_serial": "La cámara oculta su número de serie y no se puede guardar su valor original con "
    "seguridad.",
    "no_backup": "En este ordenador no hay una copia válida del valor original de esta cámara.",
    "low_battery": "La batería está al {level}%. Cárgala al menos al {minimum}%.",
    "install_failed": "No se ha podido descargar el componente. Revisa tu conexión a internet."
    "\n\n{detail}",
    "unexpected": "Comprueba que la cámara esté encendida y despierta, y que ningún otro programa "
    "la esté usando.\n\n{detail}",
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

    def channel_table(self, status, second_row=None):
        """Writes the channels. With a second row, returns a function to preview an index.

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
        if not second_row:
            return None
        new_name = cell(2, 0, self.t(second_row), "body", ink)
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
        if status.writable:
            self.choose(status)
        else:
            self.heading(self.t("no_list_title"), self.t("no_list_body"))
            self.channel_table(status)
            self.camera_details(status)
            items = [(self.t("copy"), lambda: self.copy(status, made[0]), True)]
            if status.can_undo:
                items.append((self.t("undo"), lambda: self.show(self.confirm_undo), False))
            made = self.buttons(*items, (self.t("check_again"), self.do_check, False))
            self.links(
                (self.t("by_hand"), lambda: self.show(self.by_hand, status)),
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
        preview = self.channel_table(status, second_row="row_new")
        self.camera_details(status)
        if not status.tested:
            self.label(self.t("untested"), "strong", self.color["warn"], pady=(12, 0))
        items = [(self.t("change"), lambda: self.show(self.confirm, chosen.get()), True)]
        if status.can_undo:
            items.append((self.t("undo"), lambda: self.show(self.confirm_undo), False))
        made = self.buttons(*items, (self.t("check_again"), self.do_check, False))
        links = self.links(
            (self.t("by_hand"), lambda: self.show(self.by_hand, status)),
            (self.t("copy"), lambda: self.copy(status, links[1])),
        )
        update()

    def by_hand(self, status):
        self.heading(self.t("by_hand_title"), self.t("by_hand_body"))
        columns = "{:>5}   {:<8}  {}"
        titles = columns.format(self.t("value"), "2.4 GHz", "5 GHz")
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
        for index in KNOWN_VALUES:
            low, high = rules_for(index)
            text = columns.format(index, low, high or self.t("none"))
            values.insert("end", self.t("current", region=text) if index == status.index else text)
        bar = self.tk.Scrollbar(frame, command=values.yview)
        values.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        values.pack(side="left", fill="x", expand=True)
        self.label(self.t("by_hand_note"), "small", self.color["soft"], pady=(6, 0))
        preview = self.channel_table(status, second_row="row_value")
        self.camera_details(status)
        made = self.buttons(
            (self.t("change_value"), lambda: self.show(self.confirm, None, self.value), True),
            (self.t("back"), lambda: self.show(self.result, status), False),
        )

        def update(event=None):
            picked = values.curselection()
            self.value = KNOWN_VALUES[picked[0]] if picked else None
            is_new = self.value is not None and self.value != status.index
            preview(self.value if is_new else None)
            made[0].configure(
                state="normal" if is_new else "disabled",
                bg=self.color["signal" if is_new else "off"],
            )

        shown = status.index if self.value is None else self.value
        if self.value is not None:
            values.selection_set(KNOWN_VALUES.index(self.value))
        if shown in KNOWN_VALUES:
            values.yview(max(0, KNOWN_VALUES.index(shown) - 4))
        values.bind("<<ListboxSelect>>", update)
        update()
        values.focus_set()
        self.footer()

    def confirm(self, region, value=None):
        """Either a region of the list, or a value chosen by hand."""
        status, by_hand = self.status, region is None
        target = value if by_hand else REGIONS[status.model][region]
        self.label(self.t("confirm_title"), "title")
        if by_hand:
            channels = rules_for(value)[1] or self.t("none")
            title = self.t("confirm_value", index=value, channels=channels)
        else:
            title = self.t("confirm_region", region=self.t(region))
        self.label(title, "strong", pady=(10, 4))
        for line in self.t("confirm_body").split("\n"):
            self.label(line, pady=(4, 0))
        warning, accept = None, "accept" if status.tested else "accept_untested"
        if by_hand:
            warning = self.t("confirm_by_hand", model=model_name(status.model))
            accept = "accept_by_hand"
        elif not status.tested:
            warning = self.t(
                "confirm_untested", model=model_name(status.model), firmware=status.firmware or "?"
            )
        elif (status.model, status.firmware, target) not in TRIED:
            warning = self.t("confirm_untried")
        if warning:
            self.label(warning, "strong", self.color["warn"], pady=(12, 0))
        agreed = self.tk.BooleanVar(self.root, False)

        def toggle():
            made[0].configure(
                state="normal" if agreed.get() else "disabled",
                bg=self.color["signal"] if agreed.get() else self.color["off"],
            )

        box = self.tk.Checkbutton(
            self.page,
            text=self.t(accept),
            variable=agreed,
            command=toggle,
            anchor="w",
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
        box.pack(fill="x", pady=(self.px(20), 0))
        made = self.buttons(
            (
                self.t("change_value" if by_hand else "change"),
                lambda: self.do_change(target, by_hand),
                True,
            ),
            (
                self.t("back"),
                lambda: self.show(self.by_hand if by_hand else self.result, status),
                False,
            ),
        )
        toggle()
        box.focus_set()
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
