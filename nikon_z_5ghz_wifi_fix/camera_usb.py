"""USB connection to the camera, on top of nzlang (MIT, Vladislav Sorokin).

Service orders used here:
  0xF001 / 0xF002  enter / leave service mode
  0xF006           read [sales region, Wi-Fi index]
  0xF005           change the Wi-Fi index, and nothing else
"""
from __future__ import annotations

import sys

OK = 0x2001
_READ, _SEND = 0x94FF, 0x94FD
_GET_REGION, _SET_WIFI = 0xF006, 0xF005


class CameraError(RuntimeError):
    """Something went wrong while talking to the camera."""


def _order(code: int, *args: int) -> list[int]:
    return [code, *args, *([0] * (4 - len(args)))]


class _Base:
    info: dict

    def read_region(self) -> tuple[int, int]:
        rc, params, data = self._read(_READ, _order(_GET_REGION))
        if rc != OK or not params or params[0] != OK or len(data) < 2:
            raise CameraError(f"unexpected answer to 0xF006 (rc={rc:#x}, {params})")
        return data[0], data[1]

    def set_wifi_index(self, index: int) -> tuple[bool, str]:
        """Send the change once. Never retries."""
        rc, params = self._send(_SEND, _order(_SET_WIFI, index))
        accepted = rc == OK and bool(params) and params[0] == OK
        return accepted, f"rc={rc:#x}, {[hex(p) for p in params]}"

    def battery(self) -> int | None:
        try:
            _, _, data = self._read(0x1015, [0x5001])
        except Exception:  # the battery level is only a courtesy check
            return None
        return data[0] if data else None


class WindowsCamera(_Base):
    """Uses the normal Windows driver, so no Zadig is needed."""

    def __init__(self):
        import comtypes
        from nzlang import wpd, z50data
        try:
            comtypes.CoInitialize()
        except OSError:
            pass
        self._wpd = wpd
        self._cam = wpd.WpdCamera()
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


class LibusbCamera(_Base):
    """Linux and macOS."""

    def __init__(self):
        from nzlang import unlock
        found = list(unlock.usb.core.find(
            find_all=True, idVendor=unlock.NIKON_VID, backend=unlock.backend()) or ())
        if len(found) > 1:
            raise CameraError("more than one Nikon is connected")
        device, ep_out, ep_in = unlock.find_camera()
        if device is None:
            raise CameraError("no Nikon camera found over USB")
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


def connect() -> _Base:
    return WindowsCamera() if sys.platform == "win32" else LibusbCamera()
