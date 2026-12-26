"""Command line: diagnose (default), fix, restore."""
from __future__ import annotations

import argparse
import platform
import sys

from . import __version__, backup, camera_usb, cameras, messages

MIN_BATTERY = 30


class Stop(Exception):
    """A safety check failed; nothing was written."""

    def __init__(self, key: str, **values):
        super().__init__(key)
        self.key, self.values = key, values


def report(model, firmware, region, index) -> str:
    return "\n".join((
        "```",
        f"model:        {model}",
        f"firmware:     {firmware}",
        f"region:       {region}",
        f"wifi_index:   {index}",
        f"tool:         {__version__}",
        f"system:       {platform.system()}",
        "bought in:    (country, please fill in)",
        "5 GHz works:  (yes / no, please fill in)",
        "```"))


def show_status(say, model, firmware, region, index):
    say("camera", model=model, firmware=firmware)
    say("values", region=region, index=index)
    found = cameras.channels(index)
    if found is None:
        say("unknown_index")
        return
    low, high = found
    say("channels", low=low, high=say.text["none"] if high == cameras.NONE_5GHZ else high)
    if not cameras.rules_confirmed(model, firmware):
        say("presumed")


def diagnose(say, model, firmware, region, index) -> int:
    print()
    fix = cameras.find_fix(model, firmware)
    if fix and index == fix.old:
        say("needs_fix")
        return 0
    if fix and index == fix.new:
        say("already")
        return 0
    say("no_5ghz" if model in cameras.NO_5GHZ_IN_EUROPE else "read_only")
    say("please_report")
    print(report(model, firmware, region, index))
    return 0


def plan_change(action, model, firmware, serial, region, index):
    """Every check that must pass before writing. Returns (new index, backup path)."""
    fix = cameras.find_fix(model, firmware)
    if fix is None:
        raise Stop("not_supported", model=model, firmware=firmware)
    path = backup.path_for(model, serial)
    if path is None:
        raise Stop("no_serial")
    if action == "fix":
        if index == fix.new:
            raise Stop("already")
        if index != fix.old:
            raise Stop("unexpected", expected=fix.old, index=index)
        if path.exists():
            _check_backup(path, fix, region)
        return fix.new, path
    if not path.exists():
        raise Stop("no_backup")
    _check_backup(path, fix, region)
    if index == fix.old:
        raise Stop("restored", index=index)
    if index != fix.new:
        raise Stop("unexpected", expected=fix.new, index=index)
    return fix.old, path


def _check_backup(path, fix, region):
    try:
        saved = backup.load(path)
    except (OSError, ValueError, KeyError, TypeError):
        raise Stop("bad_backup") from None
    if saved != {"region": region, "wifi_index": fix.old}:
        raise Stop("bad_backup")


def change(say, camera, action, model, firmware, region, index) -> int:
    new, path = plan_change(action, model, firmware, camera.info.get("serial"), region, index)
    level = camera.battery()
    if level is not None and level < MIN_BATTERY:
        raise Stop("low_battery", level=level, minimum=MIN_BATTERY)
    say("warn_fix" if action == "fix" else "warn_restore")
    say("will_change", old=index, new=new)
    word = say.text["word"]
    if input(say.text["ask"].format(word=word)).strip() != word:
        say("cancelled")
        return 1
    if action == "fix":
        backup.save(path, region, index)
        say("backup_at", path=path)
    try:
        accepted, detail = camera.set_wifi_index(new)
        if not accepted:
            say("rejected", detail=detail)
            return 1
        now = camera.read_region()[1]
    except (Exception, KeyboardInterrupt) as exc:  # it may have reached the camera
        say("unsure", detail=str(exc) or type(exc).__name__)
        return 1
    say("accepted", index=now)
    say("restart")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="nikon-z-5ghz-wifi-fix",
        description="Fix 5 GHz Wi-Fi on imported Nikon Z cameras. Reads only, unless you use 'fix'.")
    parser.add_argument("action", nargs="?", default="diagnose",
                        choices=("diagnose", "fix", "restore"))
    parser.add_argument("--lang", choices=("en", "es"), help="language of the messages")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    text = messages.pick(args.lang)

    def say(key, **values):
        print(text[key].format(**values))
    say.text = text

    camera = None
    try:
        camera = camera_usb.connect()
        model = cameras.normalise_model(camera.info.get("model"))
        firmware = cameras.normalise_firmware(camera.info.get("version"))
        if model not in cameras.KNOWN_MODELS:
            raise Stop("unknown_model", model=camera.info.get("model"))
        camera.enter_service()
        try:
            region, index = camera.read_region()
            show_status(say, model, firmware, region, index)
            if args.action == "diagnose":
                return diagnose(say, model, firmware, region, index)
            return change(say, camera, args.action, model, firmware, region, index)
        finally:
            camera.leave_service()
    except Stop as stop:
        print()
        say(stop.key, **stop.values)
        return 1
    except (KeyboardInterrupt, EOFError):
        print()
        say("cancelled")
        return 1
    except Exception as exc:
        say("error", detail=exc)
        return 2
    finally:
        if camera is not None:
            camera.close()


def run():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    sys.exit(main())
