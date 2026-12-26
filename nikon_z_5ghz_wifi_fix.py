#!/usr/bin/env python3
"""Fix 5 GHz Wi-Fi on imported Nikon Z cameras. Double-click to open.

Checking a camera only reads it. The change is offered only for cameras on
which it has been tested (see FIXES). No firmware is modified.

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

__version__ = "0.2.0b1"
PROJECT = "https://github.com/reallynormalchillguy/nikon-z-5ghz-wifi-fix"
FOLDER = Path.home() / ".nikon-z-5ghz-wifi-fix"
NZLANG = "1.1.3"  # exact on purpose: we use internal functions of this version
MIN_BATTERY = 30


# ---------------------------------------------------------------- cameras ----

@dataclass(frozen=True)
class Fix:
    model: str
    firmware: str
    old: int
    new: int


# Changes tested on a real camera. Nothing else is ever written.
# Do not add a camera because it "should" work: see CONTRIBUTING.md.
FIXES = (
    Fix("ZR", "2.00", old=16, new=6),
)

# Firmware in which the table below was read directly.
ANALYSED = {("Z5", "1.50"), ("Z8", "3.12")}

# Cameras this tool agrees to talk to, and how to write their names.
MODELS = {
    "Z5": "Z5", "Z6": "Z6", "Z7": "Z7", "Z6II": "Z6 II", "Z7II": "Z7 II", "Z30": "Z30",
    "Z50": "Z50", "ZFC": "Z fc", "Z8": "Z8", "Z9": "Z9", "ZF": "Z f", "Z5II": "Z5 II",
    "Z6III": "Z6 III", "Z50II": "Z50 II", "ZR": "ZR",
}
_USB_NAMES = {"Z52": "Z5II", "Z62": "Z6II", "Z72": "Z7II", "Z63": "Z6III", "Z502": "Z50II"}

# Cameras for which Nikon lists no 5 GHz Wi-Fi in Europe.
NO_5GHZ_IN_EUROPE = frozenset({"Z5", "Z30", "ZFC"})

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
)
CHANNEL_GROUPS = (range(36, 65, 4), range(100, 145, 4), range(149, 166, 4))
ROUTERS_IN_EUROPE = "36-64, 100-140"


def normalise_model(name: str | None) -> str:
    text = re.sub(r"[\s_\-]", "", (name or "").upper().replace("NIKON", ""))
    return _USB_NAMES.get(text, text)


def normalise_firmware(version: str | None) -> str:
    match = re.search(r"(\d+)\.(\d+)", version or "")
    return f"{int(match[1])}.{match[2]}" if match else ""


def rules_for(index: int) -> tuple[str, str] | None:
    return next(((low, high) for ids, low, high in _RULES if index in ids), None)


def expand(ranges: str) -> set[int]:
    """'36-64, 149-161' -> the 5 GHz channels it contains."""
    spans = [tuple(map(int, part.split("-"))) for part in ranges.split(",") if part.strip()]
    return {ch for group in CHANNEL_GROUPS for ch in group if any(a <= ch <= b for a, b in spans)}


def find_fix(model: str, firmware: str) -> Fix | None:
    return next((f for f in FIXES if (f.model, f.firmware) == (model, firmware)), None)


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


def backup_matches(path: Path, region: int, index: int) -> bool:
    try:
        return json.loads(path.read_text(encoding="utf-8")) == {
            "region": region, "wifi_index": index}
    except (OSError, ValueError):
        return False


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
    extra = ["comtypes>=1.4,<2"] if sys.platform == "win32" else ["pyusb>=1.2,<2", "libusb-package>=1.0"]
    command = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
               "--no-input", "--no-deps", "--upgrade", "--target", str(_component_folder()),
               f"nzlang=={NZLANG}", *extra]
    if sys.platform == "win32":
        extra_args = {"creationflags": subprocess.CREATE_NO_WINDOW}
    else:
        extra_args = {}
    done = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, errors="replace", **extra_args)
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
        nikons = list(unlock.usb.core.find(
            find_all=True, idVendor=unlock.NIKON_VID, backend=unlock.backend()) or ())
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
    can_undo: bool = False

    @property
    def fix(self) -> Fix | None:
        return find_fix(self.model, self.firmware)

    @property
    def rules(self) -> tuple[str, str] | None:
        return rules_for(self.index)

    @property
    def confirmed(self) -> bool:
        """Is the channel table backed by this exact model and firmware?"""
        return self.fix is not None or (self.model, self.firmware) in ANALYSED

    @property
    def verdict(self) -> str:
        if self.fix and self.index == self.fix.old:
            return "needs_fix"
        if self.fix and self.index == self.fix.new:
            return "already"
        return "no_5ghz" if self.model in NO_5GHZ_IN_EUROPE else "read_only"

    def report(self) -> str:
        return "\n".join((
            "```",
            f"model:        {self.model}",
            f"firmware:     {self.firmware}",
            f"region:       {self.region}",
            f"wifi_index:   {self.index}",
            f"tool:         {__version__}",
            f"system:       {platform.system()}",
            "bought in:    (country, please fill in)",
            "5 GHz works:  (yes / no, please fill in)",
            "```"))


def _with_camera(work):
    camera = connect()
    try:
        name = camera.info.get("model")
        model = normalise_model(name)
        if model not in MODELS:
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
    fix = find_fix(model, firmware)
    undo = bool(fix and path and index == fix.new and backup_matches(path, region, fix.old))
    return Status(model, firmware, region, index, undo), path


def check() -> Status:
    """Read the camera. Never writes."""
    return _with_camera(lambda *args: _read_status(*args)[0])


def change(undo: bool = False) -> tuple[str, str]:
    """Write once, after repeating every check on the camera connected now.

    Returns ("changed" | "rejected" | "unsure", detail).
    """
    def work(camera, model, firmware):
        status, path = _read_status(camera, model, firmware)
        if status.fix is None:
            raise Problem("not_tested")
        if path is None:
            raise Problem("no_serial")
        if undo:
            if not status.can_undo:
                raise Problem("no_backup")
            new = status.fix.old
        else:
            if status.index != status.fix.old:
                raise Problem("not_expected", index=status.index)
            if path.exists() and not backup_matches(path, status.region, status.index):
                raise Problem("no_backup")
            new = status.fix.new
        level = camera.battery()
        if level is not None and level < MIN_BATTERY:
            raise Problem("low_battery", level=level, minimum=MIN_BATTERY)
        if not undo:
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
    "row_camera": "Your camera",
    "row_router": "Routers in Europe",
    "common_unknown": "Connect the camera to see its 5 GHz channels",
    "common_none": "No 5 GHz channel in common",
    "common_some": "5 GHz channels in common: {channels}",
    "common_undecoded": "This camera's Wi-Fi value is not decoded yet",
    "presumed": "Channels taken from other Nikon models, not confirmed on this one.",
    "details": "Nikon {model}   Firmware {firmware}   Wi-Fi index {index}",
    "needs_fix_title": "Your camera can't see European 5 GHz networks",
    "needs_fix_body": "It uses the Asian Wi-Fi region. It can be changed to the one Nikon lists for "
                      "Europe, and changed back later.",
    "already_title": "Your camera uses the European Wi-Fi region",
    "already_body": "There is nothing to fix. If your network does not appear, set your router's "
                    "5 GHz to a fixed channel between 36 and 48.",
    "no_5ghz_title": "This model has no 5 GHz in Europe",
    "no_5ghz_body": "Nikon lists only 2.4 GHz Wi-Fi in Europe for the {model}, so there is nothing "
                    "to fix. Use your router's 2.4 GHz network.",
    "read_only_title": "No tested fix for this camera yet",
    "read_only_body": "This tool only reads it. You can help by posting its report on GitHub. The "
                      "report has no serial number.",
    "fix": "Change to European region",
    "undo": "Go back to the original region",
    "copy": "Copy report",
    "copied": "Report copied",
    "open_github": "Open GitHub",
    "confirm_title": "Before you change it",
    "confirm_body": "This is a beta, tested on very few cameras. You use it at your own risk.\n"
                    "It changes one internal setting and may affect your warranty.\n"
                    "The European region is only for use in Europe.\n"
                    "Charge the battery, and leave the cable alone until it finishes.",
    "accept": "I have read this and accept the risk",
    "undo_title": "Go back to the original region?",
    "undo_body": "The camera will return to the value it had before, and will stop seeing most "
                 "European 5 GHz networks. Leave the cable alone until it finishes.",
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
    "unknown_model": "This tool does not know the camera '{model}', so it has done nothing.",
    "not_tested": "There is no tested change for this model and firmware.",
    "not_expected": "The Wi-Fi index is {index}, not the one expected.",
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
    "row_camera": "Tu cámara",
    "row_router": "Routers en Europa",
    "common_unknown": "Conecta la cámara para ver sus canales de 5 GHz",
    "common_none": "Ningún canal de 5 GHz en común",
    "common_some": "Canales de 5 GHz en común: {channels}",
    "common_undecoded": "El valor Wi-Fi de esta cámara aún no está descifrado",
    "presumed": "Canales sacados de otros modelos de Nikon, sin confirmar en este.",
    "details": "Nikon {model}   Firmware {firmware}   Índice Wi-Fi {index}",
    "needs_fix_title": "Tu cámara no ve las redes europeas de 5 GHz",
    "needs_fix_body": "Usa la región Wi-Fi de Asia. Se puede cambiar a la que Nikon indica para "
                      "Europa, y volver atrás más adelante.",
    "already_title": "Tu cámara usa la región Wi-Fi europea",
    "already_body": "No hay nada que arreglar. Si no aparece tu red, pon el 5 GHz del router en un "
                    "canal fijo entre 36 y 48.",
    "no_5ghz_title": "Este modelo no tiene 5 GHz en Europa",
    "no_5ghz_body": "Nikon solo indica Wi-Fi de 2,4 GHz en Europa para la {model}, así que no hay "
                    "nada que arreglar. Usa la red de 2,4 GHz de tu router.",
    "read_only_title": "Aún no hay un arreglo probado para esta cámara",
    "read_only_body": "La herramienta solo la lee. Puedes ayudar publicando su informe en GitHub. "
                      "El informe no lleva número de serie.",
    "fix": "Cambiar a la región europea",
    "undo": "Volver a la región original",
    "copy": "Copiar informe",
    "copied": "Informe copiado",
    "open_github": "Abrir GitHub",
    "confirm_title": "Antes de cambiarla",
    "confirm_body": "Es una beta probada en muy pocas cámaras. La usas bajo tu responsabilidad.\n"
                    "Cambia un ajuste interno y puede afectar a la garantía.\n"
                    "La región europea es solo para usarla en Europa.\n"
                    "Carga la batería y no toques el cable hasta que termine.",
    "accept": "Lo he leído y acepto el riesgo",
    "undo_title": "¿Volver a la región original?",
    "undo_body": "La cámara recuperará el valor que tenía y dejará de ver la mayoría de redes "
                 "europeas de 5 GHz. No toques el cable hasta que termine.",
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
    "unknown_model": "Esta herramienta no conoce la cámara '{model}' y no ha hecho nada.",
    "not_tested": "No hay un cambio probado para este modelo y firmware.",
    "not_expected": "El índice Wi-Fi es {index}, no el esperado.",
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

INK, SOFT, PAPER, LINE = "#16243A", "#55657C", "#FFFFFF", "#D5DDE7"
SIGNAL, SIGNAL_DARK, BREAK = "#0B6E8A", "#085468", "#B3362B"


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

    def __init__(self, root, spanish: bool | None = None):
        import tkinter as tk
        from tkinter import font
        self.tk, self.root = tk, root
        self.text = ES if (system_is_spanish() if spanish is None else spanish) else EN
        self.worker, self.changing, self.status = Worker(), False, None
        self.scale = max(1.0, root.winfo_fpixels("1i") / 96)
        families = set(font.families(root))
        family = next((f for f in ("Segoe UI", "Helvetica Neue", "Inter", "DejaVu Sans")
                       if f in families), "TkDefaultFont")
        self.fonts = {
            "title": font.Font(root, family=family, size=17, weight="bold"),
            "body": font.Font(root, family=family, size=10),
            "strong": font.Font(root, family=family, size=10, weight="bold"),
            "small": font.Font(root, family=family, size=9),
        }
        root.title("Nikon Z 5 GHz Wi-Fi fix")
        root.configure(bg=PAPER)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.page = tk.Frame(root, bg=PAPER, padx=self.px(32), pady=self.px(24))
        self.page.pack(fill="both", expand=True)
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
        self.tk.Frame(self.page, bg=PAPER, width=self.px(self.WIDTH), height=1).pack()
        screen(*args)

    def label(self, text, font="body", color=INK, pady=(0, 0)):
        item = self.tk.Label(self.page, text=text, font=self.fonts[font], fg=color, bg=PAPER,
                             justify="left", anchor="w", bd=0, padx=0, wraplength=self.px(self.WIDTH))
        item.pack(fill="x", pady=tuple(self.px(p) for p in pady))
        return item

    def heading(self, title, body):
        self.label(title, "title")
        for number, line in enumerate(body.split("\n")):
            self.label(line, pady=(10 if number == 0 else 4, 0))

    def buttons(self, *items):
        """Each item is (text, command, is_main)."""
        row = self.tk.Frame(self.page, bg=PAPER)
        row.pack(fill="x", pady=(self.px(24), 0))
        made = []
        for text, command, main in items:
            button = self.tk.Button(
                row, text=text, command=command, font=self.fonts["strong"], cursor="hand2",
                fg=PAPER if main else SIGNAL, bg=SIGNAL if main else PAPER,
                activeforeground=PAPER if main else SIGNAL_DARK,
                activebackground=SIGNAL_DARK if main else PAPER,
                disabledforeground="#F2F5F8" if main else SOFT,
                relief="flat", bd=0, padx=self.px(18 if main else 10), pady=self.px(9),
                highlightthickness=2, highlightbackground=PAPER, highlightcolor=INK)
            button.pack(side="left", padx=(0, self.px(8)))
            button.bind("<Return>", lambda event: event.widget.invoke())
            made.append(button)
        made[0].focus_set()
        return made

    def footer(self):
        self.tk.Frame(self.page, bg=LINE, height=1).pack(fill="x", pady=(self.px(24), self.px(8)))
        row = self.tk.Frame(self.page, bg=PAPER)
        row.pack(fill="x")
        self.tk.Label(row, text=f"Beta {__version__}", font=self.fonts["small"], fg=SOFT,
                      bg=PAPER, bd=0, padx=0).pack(side="left")
        self.tk.Button(row, text=self.t("language"), command=self.switch_language,
                       font=self.fonts["small"], fg=SIGNAL, bg=PAPER, activebackground=PAPER,
                       activeforeground=SIGNAL_DARK, relief="flat", bd=0, padx=0, cursor="hand2",
                       highlightthickness=2, highlightbackground=PAPER,
                       highlightcolor=INK).pack(side="right")

    def channel_strip(self, status=None):
        """The whole story in one picture: which channels each side can use."""
        high = status.rules[1] if status and status.rules else None
        mine = expand(high) if high is not None else set()
        theirs = expand(ROUTERS_IN_EUROPE)
        common = mine & theirs
        size, gap, group_gap = self.px(20), self.px(2), self.px(17)
        canvas = self.tk.Canvas(self.page, width=self.px(self.WIDTH), height=self.px(158),
                                bg=PAPER, highlightthickness=0)
        canvas.pack(pady=(self.px(24), 0), anchor="w")
        rows = ((self.t("row_camera"), mine, 0), (self.t("row_router"), theirs, self.px(54)))
        for name, channels, top in rows:
            canvas.create_text(0, top, text=name, anchor="nw", font=self.fonts["strong"], fill=INK)
            left = 0
            for group in CHANNEL_GROUPS:
                for channel in group:
                    on = channel in channels
                    color = SIGNAL if on else PAPER
                    canvas.create_rectangle(
                        left, top + self.px(20), left + size, top + self.px(38),
                        fill=color, outline=SIGNAL if on else LINE)
                    left += size + gap
                left += group_gap
        left, top = 0, self.px(96)
        for group in CHANNEL_GROUPS:
            width = len(group) * (size + gap) - gap
            canvas.create_text(left, top, text=str(group[0]), anchor="nw",
                               font=self.fonts["small"], fill=SOFT)
            canvas.create_text(left + width, top, text=str(group[-1]), anchor="ne",
                               font=self.fonts["small"], fill=SOFT)
            left += width + gap + group_gap
        if status is None:
            text, color = self.t("common_unknown"), SOFT
        elif high is None:
            text, color = self.t("common_undecoded"), SOFT
        elif common:
            text, color = self.t("common_some", channels=describe(common)), SIGNAL
        else:
            text, color = self.t("common_none"), BREAK
        canvas.create_text(0, self.px(128), text=text, anchor="nw", font=self.fonts["strong"],
                           fill=color)

    # -- screens --
    def start(self):
        if not component_ready():
            self.heading(self.t("install_title"), self.t("install_body"))
            self.buttons((self.t("install"), self.do_install, True))
        else:
            self.heading(self.t("start_title"), self.t("start_body"))
            self.channel_strip()
            self.buttons((self.t("check"), self.do_check, True))
        self.footer()

    def busy(self, title_key, body_key=None):
        self.label(self.t(title_key), "title")
        if body_key:
            self.label(self.t(body_key), pady=(10, 0))
        if title_key != "installing":
            self.channel_strip(self.status)

    def result(self, status):
        verdict = status.verdict
        name = MODELS[status.model]
        self.heading(self.t(f"{verdict}_title"), self.t(f"{verdict}_body", model=name))
        self.channel_strip(status)
        self.label(self.t("details", model=name, firmware=status.firmware, index=status.index),
                   "small", SOFT)
        if status.rules and not status.confirmed:
            self.label(self.t("presumed"), "small", SOFT, pady=(2, 0))
        again = (self.t("check_again"), self.do_check, False)
        if verdict == "needs_fix":
            self.buttons((self.t("fix"), lambda: self.show(self.confirm), True), again)
        elif verdict == "already":
            items = [(self.t("check_again"), self.do_check, True)]
            if status.can_undo:
                items.append((self.t("undo"), lambda: self.show(self.confirm_undo), False))
            self.buttons(*items)
        else:
            made = self.buttons(
                (self.t("copy"), lambda: self.copy(status, made[0]), True),
                (self.t("open_github"),
                 lambda: webbrowser.open(f"{PROJECT}/issues/new?template=camera-report.md"), False),
                again)
        self.footer()

    def confirm(self):
        self.heading(self.t("confirm_title"), self.t("confirm_body"))
        agreed = self.tk.BooleanVar(self.root, False)

        def toggle():
            made[0].configure(state="normal" if agreed.get() else "disabled",
                              bg=SIGNAL if agreed.get() else "#8FA3B5")
        box = self.tk.Checkbutton(
            self.page, text=self.t("accept"), variable=agreed, command=toggle, anchor="w",
            font=self.fonts["strong"], fg=INK, bg=PAPER, activebackground=PAPER, selectcolor=PAPER,
            activeforeground=INK, highlightthickness=2, highlightbackground=PAPER,
            highlightcolor=INK, bd=0, cursor="hand2")
        box.pack(fill="x", pady=(self.px(20), 0))
        made = self.buttons((self.t("fix"), lambda: self.do_change(False), True),
                            (self.t("back"), lambda: self.show(self.result, self.status), False))
        toggle()
        box.focus_set()
        self.footer()

    def confirm_undo(self):
        self.heading(self.t("undo_title"), self.t("undo_body"))
        made = self.buttons((self.t("undo"), lambda: self.do_change(True), True),
                            (self.t("back"), lambda: self.show(self.result, self.status), False))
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
        retry = ("install", self.do_install) if key == "install_failed" else ("check_again", self.do_check)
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
                    self.show(self.problem, "unexpected",
                              {"detail": str(result) or type(result).__name__})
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
            self.status = status
            self.show(self.result, status)
        self.run(check, done)

    def do_change(self, undo):
        self.changing = True
        self.show(self.busy, "writing", "writing_body")
        self.run(lambda: change(undo), lambda result: self.show(self.changed, *result))

    def copy(self, status, button):
        self.root.clipboard_clear()
        self.root.clipboard_append(status.report())
        button.configure(text=self.t("copied"))

    def switch_language(self):
        self.text = EN if self.text is ES else ES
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
        sys.exit("Python was installed without its window toolkit (tkinter).\n"
                 "Windows and macOS: install Python from python.org. "
                 "Debian and Ubuntu: sudo apt install python3-tk")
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
