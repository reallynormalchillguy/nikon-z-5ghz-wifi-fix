"""The whole program against a simulated camera, through both USB back ends."""
import builtins
import json
import types

import pytest

from nikon_z_5ghz_wifi_fix import backup, camera_usb, cli

OK = 0x2001


class FakeCamera:
    def __init__(self, model="ZR", version="V2.00", serial="1234567", region=7, wifi=16,
                 answer=OK, battery=90, fail_after_write=None):
        self.model, self.version, self.serial = model, version, serial
        self.region, self.wifi, self.answer = region, wifi, answer
        self.level, self.fail_after_write = battery, fail_after_write
        self.in_service, self.writes = False, []

    def handle(self, opcode, params):
        if opcode == 0x1002:
            return OK, [], b""
        if opcode == 0x1015:
            return OK, [], bytes([self.level]) if self.level is not None else b""
        order = params[0]
        if order == 0xF001:
            self.in_service = True
            return OK, [OK], b""
        if order == 0xF002:
            self.in_service = False
            return OK, [OK], b""
        assert self.in_service
        if order == 0xF006:
            assert opcode == 0x94FF
            return OK, [OK], bytes([self.region, self.wifi, 0, 0])
        assert order == 0xF005 and opcode == 0x94FD
        assert len(params) == 5 and params[2:] == [0, 0, 0]
        self.writes.append(params[1])
        if self.answer == OK:
            self.wifi = params[1]
        if self.fail_after_write:
            raise self.fail_after_write
        return OK, [self.answer], b""


def windows(fake):
    from nzlang import wpd
    cam = camera_usb.WindowsCamera.__new__(camera_usb.WindowsCamera)

    def read(opcode, params):
        rc, out, data = fake.handle(opcode, params)
        return data, (rc, out)
    cam._wpd = wpd
    cam._cam = types.SimpleNamespace(
        read=read, send=lambda o, p: fake.handle(o, p)[:2],
        dev=types.SimpleNamespace(Close=lambda: None))
    return cam


def libusb(fake):
    from nzlang import unlock
    cam = camera_usb.LibusbCamera.__new__(camera_usb.LibusbCamera)
    cam._unlock = unlock
    cam._cam = types.SimpleNamespace(
        command=lambda o, p=(), data=None: fake.handle(o, list(p)), close_session=lambda: None)
    return cam


@pytest.fixture(params=[windows, libusb])
def run(request, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(backup, "FOLDER", tmp_path / "backups")

    def go(fake, *args, typed="CHANGE"):
        def connect():
            cam = request.param(fake)
            cam.info = {"model": fake.model, "version": fake.version, "serial": fake.serial}
            return cam
        monkeypatch.setattr(camera_usb, "connect", connect)
        monkeypatch.setattr(builtins, "input", lambda prompt="": typed)
        code = cli.main(["--lang", "en", *args])
        assert not fake.in_service, "service mode was left open"
        return code, capsys.readouterr().out
    go.folder = tmp_path / "backups"
    return go


def test_diagnose_never_writes(run):
    fake = FakeCamera()
    code, out = run(fake)
    assert code == 0 and not fake.writes and not run.folder.exists()
    assert "149-161" in out and "nikon-z-5ghz-wifi-fix fix" in out


def test_fix_then_restore(run):
    fake = FakeCamera()
    assert run(fake, "fix")[0] == 0 and fake.wifi == 6
    files = list(run.folder.iterdir())
    assert json.loads(files[0].read_text()) == {"region": 7, "wifi_index": 16}
    assert "1234567" not in files[0].name + files[0].read_text()
    assert "already uses" in run(fake)[1]
    assert run(fake, "fix")[0] == 1
    assert run(fake, "restore")[0] == 0 and fake.wifi == 16
    assert run(fake, "restore")[0] == 1
    assert fake.writes == [6, 16]


def test_needs_the_exact_word(run):
    for typed in ("", "y", "change"):
        fake = FakeCamera()
        assert run(fake, "fix", typed=typed)[0] == 1 and not fake.writes


@pytest.mark.parametrize("fake", [
    FakeCamera("NIKON Z 5", "V1.50", wifi=7), FakeCamera("Z5_2", "V1.20"),
    FakeCamera(version="V2.10"), FakeCamera(version=""), FakeCamera(wifi=7), FakeCamera(wifi=30),
    FakeCamera(serial="0000000"), FakeCamera(serial=None), FakeCamera(battery=20),
    FakeCamera("D850", "V1.00")])
def test_refuses_to_write(run, fake):
    assert run(fake, "fix")[0] == 1 and not fake.writes and not run.folder.exists()


def test_unknown_battery_is_accepted(run):
    fake = FakeCamera(battery=None)
    assert run(fake, "fix")[0] == 0 and fake.wifi == 6


def test_unknown_model_never_enters_service_mode(run):
    fake = FakeCamera("D850")
    fake.handle = lambda *a: pytest.fail("the camera was contacted")
    assert run(fake)[0] == 1


def test_backup_of_another_camera_is_not_used(run):
    run(FakeCamera(serial="1111111"), "fix")
    other = FakeCamera(serial="2222222", wifi=6)
    code, out = run(other, "restore")
    assert code == 1 and "no backup" in out and not other.writes


def test_rejected_change(run):
    fake = FakeCamera(answer=0xA001)
    code, out = run(fake, "fix")
    assert code == 1 and "Do NOT try again" in out and fake.writes == [6]


@pytest.mark.parametrize("error", [OSError("cable"), KeyboardInterrupt()])
def test_connection_lost_is_not_reported_as_unchanged(run, error):
    fake = FakeCamera(fail_after_write=error)
    code, out = run(fake, "fix")
    assert code == 1 and "may or may not" in out and "Nothing was changed" not in out
    assert fake.writes == [6]


def test_report_has_no_serial(run):
    code, out = run(FakeCamera("Z5_2", "V1.20", serial="7654321", region=5))
    assert code == 0 and "wifi_index:   16" in out and "7654321" not in out
    assert "Not confirmed" in out


def test_spanish(run):
    assert run(FakeCamera(), "fix", "--lang", "es", typed="CAMBIAR")[0] == 0
