# nikon-z-5ghz-wifi-fix

**English** · [Español](README.es.md)

Your imported Nikon Z sees 2.4 GHz networks but never your 5 GHz one? This may be why, and this tool can check it over USB.

> **Beta. The fix has been tested on one camera: a Nikon ZR with firmware V2.00.** On every other model the tool only reads.

## The problem

Nikon Z cameras store a **Wi-Fi region**. It decides which channels the camera may use.

| | 5 GHz channels |
|---|---|
| ZR sold in Asia | 149-161 |
| Many European home routers | 36-64 and 100-128 |

There is no channel in common, so the camera never lists the network. It is not broken, and changing the Wi-Fi password will not help.

On the ZR, this tool switches the Wi-Fi region from the Asian rule to the one Nikon lists for Europe. It does **not** touch the firmware, the sales region or the menu languages.

## Cameras

| Camera | Firmware | Nikon lists 5 GHz in Europe | Read | Fix |
|---|---|---|---|---|
| **ZR** | V2.00 | [Yes](https://onlinemanual.nikonimglib.com/zr/en/15-15.html) | ✅ Tested | ✅ **Tested** (1 camera) |
| ZR | other | Yes | ⚠️ Not tested | 🔒 Off |
| Z5 | V1.50 | [No, 2.4 GHz only](https://onlinemanual.nikonimglib.com/z5/en/15_technical_notes_08.html) | ⚠️ Not tested | 🔒 Off ¹ |
| Z8 | any | [Yes](https://onlinemanual.nikonimglib.com/z8/en/bluetooth_and_wi-fi_392.html) | ⚠️ Not tested | 🔒 Off ² |
| Z5 II | any | [Yes](https://onlinemanual.nikonimglib.com/z5II/en/compliance_information_385.html) | ⚠️ Not tested | 🔒 Off |
| Z6 III | any | [Yes](https://onlinemanual.nikonimglib.com/z6III/en/bluetooth_and_wi-fi_403.html) | ⚠️ Not tested | 🔒 Off |
| Z50 II | any | [Yes](https://onlinemanual.nikonimglib.com/z50II/en/15-15.html) | ⚠️ Not tested | 🔒 Off |
| Z f | any | [Yes](https://onlinemanual.nikonimglib.com/zf/en/bluetooth_and_wi-fi_guid-06532284-9899-b3f6-ae6f-36f547f70f07_331.html) | ⚠️ Not tested | 🔒 Off |
| Z9 | any | [Yes](https://onlinemanual.nikonimglib.com/z9/en/bluetooth_and_wi-fi_guid-05d29ed9-d695-0127-d42d-e2c4039eb887_313.html) | ⚠️ Not tested | 🔒 Off |
| Z fc | any | [No, the Americas only](https://onlinemanual.nikonimglib.com/zfc/en/15-15.html) | ⚠️ Not tested | 🔒 Off |
| Z30 | any | [No, 2.4 GHz only](https://onlinemanual.nikonimglib.com/z30/en/15-15.html) | ⚠️ Not tested | 🔒 Off |
| Z6, Z7, Z6 II, Z7 II, Z50 | any | Not checked | ⚠️ Not tested | 🔒 Off |

✅ worked on a real camera · ⚠️ should work, nobody has confirmed it · 🔒 the tool refuses to write

¹ The setting exists in the Z5 firmware, but Nikon does not list 5 GHz for the Z5 in Europe.
² The Z8 firmware (3.12) has the same command and the same region table. Never tried on a real Z8.

## Before you use it

- **At your own risk.** The fix changes an internal setting through the camera's service mode. It could affect your warranty, and nobody can promise that nothing will go wrong.
- **Only for use in Europe.** Nikon's European list for the ZR leaves out Armenia, Azerbaijan and Georgia. In other regions those channels may not be allowed.
- **Test your network first.** Set the router's 5 GHz channel to a fixed one between 36 and 48.

## Install

You need [Python 3.10 or newer](https://www.python.org/downloads/).

```
pip install https://github.com/reallynormalchillguy/nikon-z-5ghz-wifi-fix/archive/refs/heads/main.zip
```

Windows uses its normal camera driver, so Zadig is not needed. Linux and macOS use libusb. **Only Windows has been tested with a real camera.**

## Use

Connect **one** camera by USB, switch it on and close NX Studio and similar programs.

**1. Check. This never writes anything.**
```
nikon-z-5ghz-wifi-fix
```

**2. Fix, only if step 1 tells you to.** Charge the battery first. You must type `CHANGE` to confirm.
```
nikon-z-5ghz-wifi-fix fix
```

**3. Switch the camera off and on**, run step 1 again, and look for your 5 GHz network.

**To undo it:**
```
nikon-z-5ghz-wifi-fix restore
```
The original value is saved in the folder `.nikon-z-5ghz-wifi-fix` of your user folder. Undoing only works on the computer that made the change.

If the command is not found, use `python -m nikon_z_5ghz_wifi_fix` instead. Add `--lang es` for Spanish.

**If you get an error during the fix, do not repeat it.** Open an issue with the full text.

## Help add your camera

The most useful report comes from someone who **bought the camera in Europe and has working 5 GHz**. It shows the value Nikon sets at the factory. Run step 1 and [open a camera report](../../issues/new?template=camera-report.md). It contains no serial number. See [CONTRIBUTING.md](CONTRIBUTING.md).

## How it works

See [docs/TECHNICAL.md](docs/TECHNICAL.md) for the region table, the service commands and what is proven and what is not.

## Credits and licence

MIT. The USB connection is [nzlang](https://github.com/loglux/NikonZLanguageUnlock) by Vladislav Sorokin; more in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Developed with help from Claude (Anthropic).

Not affiliated with Nikon. "Nikon" is a trademark of Nikon Corporation. This repository contains no Nikon firmware; please do not post any.
