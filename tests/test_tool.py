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
    def __init__(
        self,
        model="ZR",
        version="V2.00",
        serial="1234567",
        region=7,
        wifi=16,
        answer=OK,
        battery=90,
        fail_after_write=None,
        fail_on_exit=False,
        applies=None,
        busy_reads=0,
    ):
        self.model, self.version, self.serial = model, version, serial
        self.region, self.wifi, self.answer, self.level = region, wifi, answer, battery
        self.fail_after_write, self.fail_on_exit = fail_after_write, fail_on_exit
        self.applies = answer == OK if applies is None else applies
        self.busy_reads = busy_reads  # reads that fail after a change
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
            if self.writes and self.busy_reads:
                self.busy_reads -= 1
                raise OSError("busy")
            return OK, [OK], bytes([self.region, self.wifi, 0, 0])
        assert order == 0xF005 and opcode == 0x94FD
        assert len(params) == 5 and params[2:] == [0, 0, 0]
        self.writes.append(params[1])
        if self.applies:
            self.wifi = params[1]
        if self.fail_after_write:
            raise self.fail_after_write
        return OK, [] if self.answer is None else [self.answer], b""


def windows(fake):
    from nzlang import wpd

    camera = tool.WindowsCamera.__new__(tool.WindowsCamera)

    def read(opcode, params):
        rc, out, data = fake.handle(opcode, params)
        return data, (rc, out)

    camera._wpd = wpd
    camera._cam = types.SimpleNamespace(
        read=read,
        send=lambda o, p: fake.handle(o, p)[:2],
        dev=types.SimpleNamespace(Close=lambda: setattr(fake, "closed", True)),
    )
    return camera


def libusb(fake):
    from nzlang import unlock

    camera = tool.LibusbCamera.__new__(tool.LibusbCamera)
    camera._unlock = unlock
    camera._cam = types.SimpleNamespace(
        command=lambda o, p=(), data=None: fake.handle(o, list(p)),
        close_session=lambda: setattr(fake, "closed", True),
    )
    return camera


@pytest.fixture(params=[windows, libusb])
def plug(request, monkeypatch, tmp_path):
    monkeypatch.setattr(tool, "FOLDER", tmp_path / "backups")
    monkeypatch.setattr(tool, "READ_WAITS", (0, 0, 0))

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


def test_only_reported_cameras_are_marked_as_tested():
    assert tool.TESTED == {("ZR", "2.00"), ("Z5", "1.50")}
    assert tool.TRIED == {("ZR", "2.00", 6), ("Z5", "1.50", 10)}


ALL = "36-64, 100-140, 149-165"
USA = "36-64, 100-116, 132-140, 149-165"


def test_only_tested_cameras_have_regions():
    assert set(tool.REGIONS) == {model for model, _ in tool.TESTED}


def test_regions_match_the_channels_in_the_zr_manual():
    assert [" ".join(tool.rules_for(i)) for i in tool.REGIONS["ZR"].values()] == [
        "1-13 " + ALL,
        "1-11 149-161",
        "1-11 " + USA,
        "1-11 36-64, 149-161",
        "1-11 36-64",
    ]


def test_z5_regions():
    assert [" ".join(tool.rules_for(i)) for i in tool.REGIONS["Z5"].values()] == [
        "1-11 36-64",
        "1-11 " + USA,
        "1-11 36-64, 149-161",
    ]
    assert all(region in tool.REGIONS[model] for model, region in tool.NOT_OFFERED)


def test_z5_from_off_to_europe_and_back(plug):
    # The values of the first Z5 that was changed: region 4, index 7.
    fake = plug(FakeCamera("Z 5", "V1.50", region=4, wifi=7))
    assert tool.check().region_name is None and tool.check().tested
    assert tool.change(10) == ("changed", "") and tool.check().region_name == "europe"
    assert tool.change(None) == ("changed", "") and fake.writes == [10, 7]


def test_every_region_has_a_name_and_different_channels():
    for model, regions in tool.REGIONS.items():
        assert model in tool.MODELS
        assert len({tool.rules_for(i) for i in regions.values()}) == len(regions)
        for name in regions:
            assert name in tool.EN and name in tool.ES


def test_known_values():
    assert list(tool.KNOWN_VALUES) == [*range(1, 11), *range(14, 26), *range(29, 54)]
    assert all(len(ids) == len(widths) for ids, _, _, widths in tool._RULES)
    assert [tool.KNOWN_VALUES[i][0] for i in (8, 9, 10, 24, 25, 39)] == [20, 40, 80, 40, 80, 40]
    assert tool.rules_for(4) == tool.rules_for(1), "149-165 is not in the Z8 for this value"


def test_a_narrower_variant_counts_as_the_same_region():
    assert tool.region_of("ZR", 5) == tool.region_of("ZR", 6) == "europe"
    assert tool.region_of("ZR", 7) is None and tool.region_of("Z6", 6) is None


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("ZR", "ZR"),
        ("NIKON Z 5", "Z5"),
        ("Z5_2", "Z5II"),
        ("Z 6_3", "Z6III"),
        ("Z50_2", "Z50II"),
        ("Z fc", "ZFC"),
        ("Z f", "ZF"),
        (None, ""),
    ],
)
def test_model_names(raw, expected):
    assert tool.normalise_model(raw) == expected


@pytest.mark.parametrize(
    "raw,expected", [("V2.00", "2.00"), ("02.00", "2.00"), ("", ""), (None, "")]
)
def test_firmware(raw, expected):
    assert tool.normalise_firmware(raw) == expected


def test_channels():
    assert tool.expand("149-161") == {149, 153, 157, 161}
    assert tool.expand("") == set()
    assert tool.describe(tool.expand("36-64, 100-116, 132-140")) == "36-64, 100-116, 132-140"
    assert tool.rules_for(12) is None and tool.rules_for(54) is None


def test_languages_have_the_same_texts():
    def fields(text):
        return sorted(f[1] for f in string.Formatter().parse(text) if f[1])

    assert tool.EN.keys() == tool.ES.keys()
    for key in tool.EN:
        assert fields(tool.EN[key]) == fields(tool.ES[key]), key


def test_check_never_writes(plug):
    fake = plug(FakeCamera())
    status = tool.check()
    assert status.tested and status.index == 16 and not status.can_undo
    assert not fake.writes and not tool.FOLDER.exists()
    assert fake.closed and not fake.in_service


def test_change_and_undo(plug):
    fake = plug(FakeCamera())
    assert tool.change(6) == ("changed", "") and fake.wifi == 6
    saved = next(tool.FOLDER.iterdir())
    assert json.loads(saved.read_text()) == {"region": 7, "wifi_index": 16}
    assert "1234567" not in saved.name + saved.read_text()
    assert tool.check().can_undo
    assert problem(tool.change, 6) == "not_expected"
    assert tool.change(None) == ("changed", "") and fake.wifi == 16
    assert problem(tool.change, None) == "no_backup"
    assert fake.writes == [6, 16]


def test_undo_returns_to_the_first_value_after_several_changes(plug):
    fake = plug(FakeCamera())
    for index in (22, 24, 10, 6):
        assert tool.change(index) == ("changed", "") and fake.wifi == index
    assert tool.change(None) == ("changed", "") and fake.writes == [22, 24, 10, 6, 16]


@pytest.mark.parametrize("target", [0, 1, 7, 11, 12, 17, 25, 26, 30, 255, -1])
def test_only_listed_regions_can_be_written(plug, target):
    fake = plug(FakeCamera())
    assert problem(tool.change, target) == "not_expected"
    assert not fake.writes and not tool.FOLDER.exists()


@pytest.mark.parametrize(
    "camera,key",
    [
        (dict(model="NIKON Z 30", version="V1.20", wifi=7), "not_tested"),
        (dict(model="Z 6", version="V3.80"), "not_tested"),
        (dict(model="Z8", version="V3.12"), "not_tested"),
        (dict(version="V2.10"), "not_tested"),
        (dict(version=""), "not_tested"),
        (dict(wifi=6), "not_expected"),
        (dict(serial="0000000"), "no_serial"),
        (dict(serial=None), "no_serial"),
        (dict(battery=20), "low_battery"),
    ],
)
def test_refuses_to_write(plug, camera, key):
    fake = plug(FakeCamera(**camera))
    assert problem(tool.change, 6) == key and not fake.writes and not tool.FOLDER.exists()


def test_camera_swapped_before_changing(plug):
    plug(FakeCamera())
    assert tool.check().tested
    other = plug(FakeCamera("Z f", "V2.00", wifi=7))
    assert problem(tool.change, 6) == "not_tested" and not other.writes


@pytest.mark.parametrize("target", [0, 11, 12, 13, 26, 28, 54, 255, -1, 16])
def test_by_hand_only_accepts_values_with_known_channels(plug, target):
    fake = plug(FakeCamera())
    assert problem(tool.change, target, True) == "not_expected"
    assert not fake.writes and not tool.FOLDER.exists()


@pytest.mark.parametrize(
    "model,first", [("Z 6", 7), ("Z 30", 7), ("Z9_2", 16), ("Z 70", 60), ("ZR", 7)]
)
def test_by_hand_works_on_any_nikon_z_and_can_be_undone(plug, model, first):
    fake = plug(FakeCamera(model, "V1.00", wifi=first))
    assert tool.change(4, True) == ("changed", "")
    assert f"first_index:  {first}" in tool.check().report() and tool.check().can_undo
    assert tool.change(None) == ("changed", "") and fake.writes == [4, first]


def test_regions_are_still_offered_after_a_value_chosen_by_hand(plug):
    fake = plug(FakeCamera())
    assert tool.change(7, True) == ("changed", "")
    assert tool.change(6) == ("changed", "") and fake.writes == [7, 6]


@pytest.mark.parametrize(
    "camera,key", [(dict(serial=None), "no_serial"), (dict(battery=20), "low_battery")]
)
def test_by_hand_keeps_the_other_checks(plug, camera, key):
    fake = plug(FakeCamera(**camera))
    assert problem(tool.change, 4, True) == key and not fake.writes


@pytest.mark.parametrize("name", ["D850", "Z", "ZX", "COOLPIX P1000", "Df", None, ""])
def test_only_nikon_z(name):
    assert not tool.is_nikon_z(tool.normalise_model(name))
    assert all(tool.is_nikon_z(model) for model in tool.MODELS)


def test_unknown_model_never_enters_service_mode(plug):
    fake = plug(FakeCamera("D850"))
    fake.handle = lambda *a: pytest.fail("the camera was contacted")
    assert problem(tool.check) == "unknown_model" and fake.closed


def test_backup_of_another_camera_is_not_used(plug):
    plug(FakeCamera(serial="1111111"))
    tool.change(6)
    other = plug(FakeCamera(serial="2222222", wifi=6))
    assert not tool.check().can_undo
    assert problem(tool.change, None) == "no_backup" and not other.writes


def test_damaged_backup_blocks_the_change(plug):
    fake = plug(FakeCamera())
    path = tool.backup_path("ZR", fake.serial)
    path.parent.mkdir()
    path.write_text("{")
    assert problem(tool.change, 6) == "no_backup" and not fake.writes


def test_rejected(plug):
    fake = plug(FakeCamera(answer=0xA001))
    assert tool.change(6)[0] == "rejected" and fake.writes == [6]


@pytest.mark.parametrize("answer", [None, 0xA001])
def test_an_odd_answer_does_not_hide_a_change_that_was_made(plug, answer):
    # Seen on a real Z5: the tool reported an error, but the camera had the new value.
    fake = plug(FakeCamera("Z5", "V1.50", wifi=7, answer=answer, applies=True))
    kind, detail = tool.change(10, by_hand=True)
    assert kind == "changed" and detail and fake.writes == [10] and tool.check().index == 10


def test_an_odd_answer_without_a_change_is_rejected(plug):
    fake = plug(FakeCamera(answer=None, applies=False))
    assert tool.change(6)[0] == "rejected" and fake.writes == [6]


def test_connection_lost_after_the_change_is_checked_again(plug):
    fake = plug(FakeCamera(fail_after_write=OSError("cable")))
    assert tool.change(6) == ("changed", "cable") and fake.writes == [6]


@pytest.mark.parametrize("busy, kind", [(1, "changed"), (4, "changed"), (99, "unsure")])
def test_a_busy_camera_is_read_again_but_never_written_again(plug, busy, kind):
    fake = plug(FakeCamera(busy_reads=busy))
    assert tool.change(6)[0] == kind and fake.writes == [6]


def test_another_camera_after_the_change_proves_nothing(plug, monkeypatch):
    first = plug(FakeCamera(busy_reads=3))
    open_first = tool.connect
    second = plug(FakeCamera(serial="2222222", wifi=6))
    open_second, opened = tool.connect, []

    def connect():
        opened.append(1)
        return open_first() if len(opened) == 1 else open_second()

    monkeypatch.setattr(tool, "connect", connect)
    assert tool.change(6)[0] == "unsure" and first.writes == [6] and not second.writes


def test_result_survives_an_error_while_closing(plug):
    plug(FakeCamera(fail_on_exit=True))
    assert tool.change(6)[0] == "changed"


def test_unknown_battery_is_accepted(plug):
    plug(FakeCamera(battery=None))
    assert tool.change(6)[0] == "changed"


def test_report_has_no_serial(plug):
    plug(FakeCamera("Z5_2", "V1.20", serial="7654321", region=5))
    status = tool.check()
    assert not status.tested and not status.confirmed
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
    app = tool.App(root, spanish=False, dark=False)

    def buttons():
        found, pending = {}, [app.page]
        while pending:
            widget = pending.pop()
            pending += widget.winfo_children()
            if widget.winfo_class() in ("Button", "Checkbutton", "Radiobutton"):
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
    assert app.found()[tool.EN["change"]].cget("state") == "disabled", "no new region chosen yet"
    app.found()[tool.EN["europe"]].invoke()
    app.press("change")
    assert app.found()[tool.EN["change"]].cget("state") == "disabled"
    app.found()[tool.EN["change"]].invoke()
    app.root.update()
    assert not fake.writes, "changed without accepting the risk"
    app.found()[tool.EN["accept"]].invoke()
    app.press("change")
    assert app.current == (app.changed, ("changed", "")) and fake.writes == [6]
    app.press("check_again")
    app.press("undo")
    app.press("undo")
    assert fake.writes == [6, 16]


def test_window_writes_the_region_that_was_chosen(plug, app):
    fake = plug(FakeCamera(wifi=6))
    app.press("check")
    for name in tool.REGIONS["ZR"]:
        if name != "europe":
            app.found()[tool.EN[name]].invoke()
    app.found()[tool.EN["north_america"]].invoke()
    app.press("change")
    app.found()[tool.EN["accept"]].invoke()
    app.press("change")
    assert fake.writes == [22]


def test_window_copies_the_report_of_an_untested_camera(plug, app):
    plug(FakeCamera("Z 6", "V3.80", wifi=7))
    app.press("check")
    app.found()[tool.EN["copy"]].invoke()
    assert "wifi_index:   7" in app.root.clipboard_get()
    assert tool.EN["copied"] in app.found()


def settle(app):
    for _ in range(60):
        app.root.update()
        app.root.after(5)


def test_window_grows_even_if_its_size_was_fixed(plug, app):
    plug(FakeCamera())
    settle(app)
    app.root.geometry(f"{app.root.winfo_width()}x{app.root.winfo_height()}")
    settle(app)
    small = app.root.winfo_height()
    app.press("check")
    settle(app)
    assert small < app.root.winfo_height() == app.root.winfo_reqheight()
    app.root.geometry(f"{app.root.winfo_width()}x{app.root.winfo_height()}")
    tall = app.root.winfo_height()
    app.found()[tool.EN["europe"]].invoke()  # one more row
    settle(app)
    assert tall < app.root.winfo_height() == app.root.winfo_reqheight()
    app.root.geometry("300x100")
    app.press("by_hand")
    settle(app)
    assert app.root.winfo_height() == app.root.winfo_reqheight()


def test_window_reports_a_screen_that_cannot_be_drawn(plug, app, monkeypatch):
    plug(FakeCamera())
    monkeypatch.setattr(app, "channel_table", lambda *a, **k: 1 / 0)
    app.press("check")
    assert app.current[0] == app.broken and "ZeroDivisionError" in app.current[1][0]
    settle(app)
    assert app.current[0] == app.broken


def pick_value(app, value):
    pending = [app.page]
    while pending:
        widget = pending.pop()
        pending += widget.winfo_children()
        if widget.winfo_class() == "Listbox":
            widget.selection_clear(0, "end")
            widget.selection_set(list(tool.KNOWN_VALUES).index(value))
            widget.event_generate("<<ListboxSelect>>")
            app.root.update()
            return
    pytest.fail("no list")


@pytest.mark.parametrize("model,first", [("Z 6", 7), ("Z 70", 60), ("ZR", 16)])
def test_window_by_hand(plug, app, model, first):
    fake = plug(FakeCamera(model, "V2.00", wifi=first))
    app.press("check")
    assert (tool.EN["change"] in app.found()) == (model == "ZR")
    app.press("by_hand")
    for warning in ("gate_1", "gate_2", "gate_3"):
        assert app.found()[tool.EN["continue"]].cget("state") == "disabled", warning
        app.found()[tool.EN[warning]].invoke()
    app.found()[tool.EN["gate_2"]].invoke()
    assert app.found()[tool.EN["continue"]].cget("state") == "disabled"
    app.found()[tool.EN["gate_2"]].invoke()
    app.press("continue")
    assert app.found()[tool.EN["change_value"]].cget("state") == "disabled"
    pick_value(app, 10)
    app.found()[tool.EN["dark"]].invoke()  # the chosen value stays
    app.press("change_value")
    app.press("back")
    app.press("change_value")
    assert not fake.writes
    app.press("change_value")
    assert fake.writes == [10]
    app.press("check_again")
    app.press("undo")
    app.press("undo")
    assert fake.writes == [10, first]


def test_window_shows_problems_and_changes_language(plug, app, monkeypatch):
    def missing():
        raise tool.Problem("no_camera")

    monkeypatch.setattr(tool, "connect", missing)
    app.press("check")
    assert app.current[0] == app.problem
    app.switch_language()
    assert tool.ES["check_again"] in app.found()


def test_dark_mode_keeps_the_chosen_region(plug, app):
    fake = plug(FakeCamera())
    app.press("check")
    app.found()[tool.EN["americas"]].invoke()
    app.found()[tool.EN["dark"]].invoke()
    assert app.color is tool.DARK and app.page.cget("bg") == tool.DARK["paper"]
    app.press("change")
    app.found()[tool.EN["accept"]].invoke()
    app.press("change")
    assert fake.writes == [24]
    app.found()[tool.EN["light"]].invoke()
    assert app.color is tool.LIGHT


def _contrast(one, two):
    def light(color):
        parts = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    high, low = sorted((light(one), light(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("theme", [tool.LIGHT, tool.DARK])
def test_text_is_readable(theme):
    assert tool.LIGHT.keys() == tool.DARK.keys()
    for name in ("ink", "soft", "signal", "signal_over", "warn"):
        assert _contrast(theme[name], theme["paper"]) >= 4.5, name
    for name in ("signal", "signal_over"):
        assert _contrast(theme["on_signal"], theme[name]) >= 4.5, name


def test_nothing_is_chosen_or_compared_at_first(plug, app):
    plug(FakeCamera(wifi=6))

    def shown(key):
        pending = [app.page]
        while pending:
            widget = pending.pop()
            pending += widget.winfo_children()
            if widget.winfo_class() == "Label" and widget.cget("text") == tool.EN[key]:
                return bool(widget.winfo_manager())
        raise AssertionError(key)

    def button():
        return app.found()[tool.EN["change"]].cget("state")

    app.press("check")
    assert app.choice is None and not shown("row_new") and button() == "disabled"
    app.found()[tool.EN["asia"]].invoke()
    assert shown("row_new") and button() == "normal"
    app.found()[tool.EN["current"].format(region=tool.EN["europe"])].invoke()
    assert not shown("row_new") and button() == "disabled"
