import pytest

from nikon_z_5ghz_wifi_fix import cameras, messages


@pytest.mark.parametrize("raw,expected", [
    ("ZR", "ZR"), ("NIKON ZR", "ZR"), ("NIKON Z 5", "Z5"), ("Z5_2", "Z5II"),
    ("Z 6_3", "Z6III"), ("Z50_2", "Z50II"), ("Z fc", "ZFC"), ("Z f", "ZF"), (None, "")])
def test_model_names(raw, expected):
    assert cameras.normalise_model(raw) == expected


@pytest.mark.parametrize("raw,expected", [
    ("V2.00", "2.00"), ("02.00", "2.00"), ("C 1.50", "1.50"), ("", ""), (None, "")])
def test_firmware(raw, expected):
    assert cameras.normalise_firmware(raw) == expected


def test_only_the_tested_camera_can_be_changed():
    assert [(f.model, f.firmware, f.old, f.new) for f in cameras.FIXES] == [("ZR", "2.00", 16, 6)]
    assert cameras.find_fix("ZR", "2.10") is None
    assert cameras.find_fix("Z5", "1.50") is None


def test_channels():
    assert cameras.channels(16) == ("1-11", "149-161")
    assert cameras.channels(6) == ("1-13", "36-64, 100-140, 149-165")
    assert cameras.channels(7)[1] == cameras.NONE_5GHZ
    assert cameras.channels(0) is None and cameras.channels(12) is None and cameras.channels(30) is None


def test_languages_have_the_same_texts():
    import string
    assert messages.EN.keys() == messages.ES.keys()
    names = lambda t: sorted(f[1] for f in string.Formatter().parse(t) if f[1])
    for key in messages.EN:
        assert names(messages.EN[key]) == names(messages.ES[key]), key
    assert messages.pick("es") is messages.ES and messages.pick("en") is messages.EN
