"""The tool against a simulated camera, through both USB back ends."""
import json
import string
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import nikon_z_5ghz_wifi_fix as tool  # noqa: E402

OK = 0x2001


class FakeCamera:
    def __init__(self, model="ZR", version="V2.00", serial="1234567", region=7, wifi=16,
                 answer=OK, battery=90, fail_after_write=None, fail_on_exit=False):
        self.model, self.version, self.serial = model, version, serial
        self.region, self.wifi, self.answer, self.level = region, wifi, answer, battery
        self.fail_after_write, self.fail_on_exit = fail_after_write, fail_on_exit
        self.in_service, self.closed, self.writes = False, False, []

    def handle(self, opcode, params):
        if opcode == 0x1002:
            return OK, [], b""
        if opcode == 0x1015:
            return OK, [], b"" if self.level is None else bytes([self.level])
        order = params[0]
        if order in (0xF001, 0xF002):
            self.in_service = order == 0xF001
            if order == 0xF002 and self.fail_on_exit:
                raise RuntimeError("exit failed")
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
    camera = tool.WindowsCamera.__new__(tool.WindowsCamera)

    def read(opcode, params):
        rc, out, data = fake.handle(opcode, params)
        return data, (rc, out)
    camera._wpd = wpd
    camera._cam = types.SimpleNamespace(
        read=read, send=lambda o, p: fake.handle(o, p)[:2],
        dev=types.SimpleNamespace(Close=lambda: setattr(fake, "closed", True)))
    return camera


def libusb(fake):
    from nzlang import unlock
    camera = tool.LibusbCamera.__new__(tool.LibusbCamera)
    camera._unlock = unlock
    camera._cam = types.SimpleNamespace(
        command=lambda o, p=(), data=None: fake.handle(o, list(p)),
        close_session=lambda: setattr(fake, "closed", True))
    return camera


@pytest.fixture(params=[windows, libusb])
def plug(request, monkeypatch, tmp_path):
    monkeypatch.setattr(tool, "FOLDER", tmp_path / "backups")

    def connect(fake):
        def open_camera():
            camera = request.param(fake)
            camera.info = {"model": fake.model, "version": fake.version, "serial": fake.serial}
            return camera
        monkeypatch.setattr(tool, "connect", open_camera)
        return fake
    return connect


def problem(call, *args):
    with pytest.raises(tool.Problem) as caught:
        call(*args)
    return caught.value.key


def test_only_the_tested_camera_can_be_changed():
    assert [(f.model, f.firmware, f.old, f.new) for f in tool.FIXES] == [("ZR", "2.00", 16, 6)]


@pytest.mark.parametrize("raw,expected", [
    ("ZR", "ZR"), ("NIKON Z 5", "Z5"), ("Z5_2", "Z5II"), ("Z 6_3", "Z6III"), ("Z50_2", "Z50II"),
    ("Z fc", "ZFC"), ("Z f", "ZF"), (None, "")])
def test_model_names(raw, expected):
    assert tool.normalise_model(raw) == expected


@pytest.mark.parametrize("raw,expected", [
    ("V2.00", "2.00"), ("02.00", "2.00"), ("", ""), (None, "")])
def test_firmware(raw, expected):
    assert tool.normalise_firmware(raw) == expected


def test_channels():
    assert tool.expand("149-161") == {149, 153, 157, 161}
    assert tool.expand("") == set()
    routers = tool.expand(tool.ROUTERS_IN_EUROPE)
    assert not tool.expand(tool.rules_for(16)[1]) & routers
    assert tool.describe(tool.expand(tool.rules_for(6)[1]) & routers) == "36-64, 100-140"
    assert tool.rules_for(12) is None and tool.rules_for(30) is None


def test_languages_have_the_same_texts():
    def fields(text):
        return sorted(f[1] for f in string.Formatter().parse(text) if f[1])
    assert tool.EN.keys() == tool.ES.keys()
    for key in tool.EN:
        assert fields(tool.EN[key]) == fields(tool.ES[key]), key


def test_check_never_writes(plug):
    fake = plug(FakeCamera())
    status = tool.check()
    assert status.verdict == "needs_fix" and not status.can_undo
    assert not fake.writes and not tool.FOLDER.exists()
    assert fake.closed and not fake.in_service


def test_change_and_undo(plug):
    fake = plug(FakeCamera())
    assert tool.change() == ("changed", "6") and fake.wifi == 6
    saved = next(tool.FOLDER.iterdir())
    assert json.loads(saved.read_text()) == {"region": 7, "wifi_index": 16}
    assert "1234567" not in saved.name + saved.read_text()
    status = tool.check()
    assert status.verdict == "already" and status.can_undo
    assert problem(tool.change) == "not_expected"
    assert tool.change(undo=True) == ("changed", "16") and fake.wifi == 16
    assert problem(tool.change, True) == "no_backup"
    assert fake.writes == [6, 16]


@pytest.mark.parametrize("camera,key", [
    (dict(model="NIKON Z 5", version="V1.50", wifi=7), "not_tested"),
    (dict(model="Z5_2", version="V1.20"), "not_tested"),
    (dict(version="V2.10"), "not_tested"), (dict(version=""), "not_tested"),
    (dict(wifi=7), "not_expected"), (dict(wifi=30), "not_expected"),
    (dict(serial="0000000"), "no_serial"), (dict(serial=None), "no_serial"),
    (dict(battery=20), "low_battery")])
def test_refuses_to_write(plug, camera, key):
    fake = plug(FakeCamera(**camera))
    assert problem(tool.change) == key and not fake.writes and not tool.FOLDER.exists()


def test_camera_swapped_before_changing(plug):
    plug(FakeCamera())
    assert tool.check().verdict == "needs_fix"
    other = plug(FakeCamera("Z8", "V3.12"))
    assert problem(tool.change) == "not_tested" and not other.writes


def test_unknown_model_never_enters_service_mode(plug):
    fake = plug(FakeCamera("D850"))
    fake.handle = lambda *a: pytest.fail("the camera was contacted")
    assert problem(tool.check) == "unknown_model" and fake.closed


def test_backup_of_another_camera_is_not_used(plug):
    plug(FakeCamera(serial="1111111"))
    tool.change()
    other = plug(FakeCamera(serial="2222222", wifi=6))
    assert not tool.check().can_undo
    assert problem(tool.change, True) == "no_backup" and not other.writes


def test_damaged_backup_blocks_the_change(plug):
    fake = plug(FakeCamera())
    path = tool.backup_path("ZR", fake.serial)
    path.parent.mkdir()
    path.write_text("{")
    assert problem(tool.change) == "no_backup" and not fake.writes


def test_rejected(plug):
    fake = plug(FakeCamera(answer=0xA001))
    assert tool.change()[0] == "rejected" and fake.writes == [6]


def test_connection_lost_is_reported_as_unsure(plug):
    fake = plug(FakeCamera(fail_after_write=OSError("cable")))
    assert tool.change() == ("unsure", "cable") and fake.writes == [6]


def test_result_survives_an_error_while_closing(plug):
    plug(FakeCamera(fail_on_exit=True))
    assert tool.change()[0] == "changed"


def test_unknown_battery_is_accepted(plug):
    plug(FakeCamera(battery=None))
    assert tool.change()[0] == "changed"


def test_report_has_no_serial(plug):
    plug(FakeCamera("Z5_2", "V1.20", serial="7654321", region=5))
    status = tool.check()
    assert status.verdict == "read_only" and not status.confirmed
    assert "wifi_index:   16" in status.report() and "7654321" not in status.report()


# ---- the window (skipped where there is no screen) ----

@pytest.fixture
def app(monkeypatch):
    tk = pytest.importorskip("tkinter")
    monkeypatch.setattr(tool, "component_ready", lambda: True)
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no screen")
    app = tool.App(root, spanish=False)

    def buttons():
        found, pending = {}, [app.page]
        while pending:
            widget = pending.pop()
            pending += widget.winfo_children()
            if widget.winfo_class() in ("Button", "Checkbutton"):
                found[widget.cget("text")] = widget
        return found

    def press(key):
        screen = app.current
        buttons()[tool.EN[key]].invoke()
        for _ in range(400):
            root.update()
            root.after(5)
            if app.current is not screen and app.current[0] != app.busy:
                return
        pytest.fail(f"nothing happened after pressing '{key}'")
    app.press, app.found = press, buttons
    yield app
    app.close()


def test_window_from_check_to_undo(plug, app):
    fake = plug(FakeCamera())
    app.press("check")
    assert app.status.verdict == "needs_fix"
    app.press("fix")
    assert app.found()[tool.EN["fix"]].cget("state") == "disabled"
    app.found()[tool.EN["fix"]].invoke()
    app.root.update()
    assert not fake.writes, "changed without accepting the risk"
    app.found()[tool.EN["accept"]].invoke()
    app.press("fix")
    assert app.current == (app.changed, ("changed", "6")) and fake.writes == [6]
    app.press("check_again")
    app.press("undo")
    app.press("undo")
    assert fake.writes == [6, 16]


def test_window_never_offers_the_change_on_other_cameras(plug, app):
    plug(FakeCamera("Z5_2", "V1.20"))
    app.press("check")
    assert tool.EN["fix"] not in app.found() and tool.EN["copy"] in app.found()


def test_window_shows_problems_and_changes_language(plug, app, monkeypatch):
    def missing():
        raise tool.Problem("no_camera")
    monkeypatch.setattr(tool, "connect", missing)
    app.press("check")
    assert app.current[0] == app.problem
    app.switch_language()
    assert tool.ES["check_again"] in app.found()
