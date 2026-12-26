# nikon-z-5ghz-wifi-fix

**English** · [Español](README.es.md)

Your imported Nikon Z sees 2.4 GHz networks but never your 5 GHz one? This tool shows which Wi-Fi channels the camera may use, and lets you change its Wi-Fi region to the place where you use it. Over USB, without touching the firmware.

> **Beta, with no guarantee.** So far it has changed the region of one camera: a Nikon ZR with firmware V2.00, from Asia to Europe. Other models can be tried at your own risk; see [the table](#cameras).

![The tool comparing the camera's channels now with those of the region chosen](docs/window-en.png)

## The problem

Nikon Z cameras store a **Wi-Fi region**. It decides which channels the camera may use. For example:

| | 5 GHz channels |
|---|---|
| ZR sold in Asia | 149-161 |
| Home routers in Europe | 36-64 and 100-140 |

There is no channel in common, so the camera never lists the network. It is not broken, and changing the Wi-Fi password will not help.

The same can happen with any camera bought in one part of the world and used in another. This tool changes only the Wi-Fi region. It does **not** touch the firmware, the sales region or the menu languages.

## Regions

**Each model has its own.** Nikon does not allow the same channels on all of them, so the tool uses the list in each camera's manual. For example, these are the ones [for the ZR](https://onlinemanual.nikonimglib.com/zr/en/15-15.html):

| Region | 2.4 GHz | 5 GHz |
|---|---|---|
| Europe, UK, Turkey, Israel, India | 1-13 | 36-64, 100-140, 149-165 |
| Asia, Middle East, most of Africa, Armenia | 1-11 | 149-161 |
| USA, Canada, Mexico, Australia, New Zealand, Fiji | 1-11 | 36-64, 100-116, 132-140, 149-165 |
| Rest of the Americas | 1-11 | 36-64, 149-161 |
| Georgia, Azerbaijan, Algeria, Egypt, Morocco, Republic of the Congo | 1-11 | 36-64 |

These are the channels the **camera** may use. Your router may offer fewer: in Europe, most home routers do not have 149-165.

The other models are in [docs/TECHNICAL.md](docs/TECHNICAL.md#regions-of-each-model). Is your country missing, or are you in Japan? Nikon's English manual does not list it, so the tool does not offer it.

## Cameras

| Camera | Firmware | 5 GHz according to Nikon | Read | Change region |
|---|---|---|---|---|
| **ZR** | V2.00 | [Depends on the region](https://onlinemanual.nikonimglib.com/zr/en/15-15.html) | ✅ Tested | ✅ **Tested from Asia to Europe** (1 camera). Other regions: ⚠️ |
| ZR | other | Depends on the region | ⚠️ Not tested | ⚠️ Not tested, you can try |
| Z5 II | any | [Depends on the region](https://onlinemanual.nikonimglib.com/z5II/en/compliance_information_385.html) | ⚠️ Not tested | ⚠️ Not tested, you can try |
| Z6 III | any | [Depends on the region](https://onlinemanual.nikonimglib.com/z6III/en/bluetooth_and_wi-fi_403.html) | ⚠️ Not tested | ⚠️ Not tested, you can try |
| Z8 | any | [Depends on the region](https://onlinemanual.nikonimglib.com/z8/en/bluetooth_and_wi-fi_392.html) | ⚠️ Not tested | ⚠️ Not tested, you can try ¹ |
| Z50 II | any | [Depends on the region](https://onlinemanual.nikonimglib.com/z50II/en/15-15.html) | ⚠️ Not tested | ⚠️ Not tested, you can try |
| Z f | any | [Depends on the region](https://onlinemanual.nikonimglib.com/zf/en/bluetooth_and_wi-fi_guid-06532284-9899-b3f6-ae6f-36f547f70f07_331.html) | ⚠️ Not tested | ⚠️ Not tested, you can try |
| Z9 | any | [Depends on the region](https://onlinemanual.nikonimglib.com/z9/en/bluetooth_and_wi-fi_guid-05d29ed9-d695-0127-d42d-e2c4039eb887_313.html) | ⚠️ Not tested | ⚠️ Not tested, you can try |
| Z6 II, Z7 II | any | [Depends on the region](https://onlinemanual.nikonimglib.com/z7II_z6II/en/15_technical_notes_16.html) | ⚠️ Not tested | ⚠️ Not tested, you can try |
| Z5 | any | [The Americas only](https://onlinemanual.nikonimglib.com/z5/en/15_technical_notes_08.html) | ⚠️ Not tested | ⚠️ Not tested, you can try ¹ ² |
| Z fc | any | [The Americas only](https://onlinemanual.nikonimglib.com/zfc/en/15-15.html) | ⚠️ Not tested | ⚠️ Not tested, you can try ² |
| Z6, Z7, Z50 | any | Regions not confirmed | ⚠️ Not tested | 🔎 By hand only |
| Z30 | any | [No](https://onlinemanual.nikonimglib.com/z30/en/15-15.html) | ⚠️ Not tested | 🔎 By hand only |
| Any other Nikon Z | any | Unknown | ⚠️ Not tested | 🔎 By hand only |

✅ worked on a real camera · ⚠️ nobody has confirmed it, the tool warns you and lets you decide · 🔎 no list of regions, you choose the value yourself

¹ The firmware of the Z8 (3.12) and the Z5 (1.50) has the same command and region table. Never tried on a real one.
² Nikon lists 5 GHz for this model only in the Americas, so choosing Europe or Asia will not give you 5 GHz.

A camera marked ⚠️ is also treated as 🔎 if its current value does not match any region in its manual, because then the list may not apply to it.

### If your camera has no list of regions

**Choose the value by hand** shows every value whose channels are known, and works on any Nikon Z. It is meant for people who have looked into it. To find the right value:

1. Look for [a report](../../issues) from the same model, bought where you use yours and with 5 GHz working. Its `wifi_index` is the best clue.
2. If there is none, find the 5 GHz channels in your model's manual for your country, and compare them with [the table of values](docs/TECHNICAL.md).
3. Check the camera, choose the value, and tell us how it went. That is how a camera gets its list.

This is the riskiest way to use the tool: nobody has checked that the value is right for your camera.

## Before you use it

- **At your own risk.** It changes an internal setting through the camera's service mode. It could affect your warranty, and nobody can promise that nothing will go wrong.
- **More so if your camera is marked ⚠️.** It may simply reject the change. But if that model understands the command differently, it could stop working properly and need a repair, and going back uses the same command.
- **Choose the place where you are.** Radio rules differ between countries, and using channels that are not allowed where you are may be illegal. If you travel, change it again.
- **Set your router to a fixed 5 GHz channel** that your camera will have in the region you choose. 36 to 48 usually work, except in Asia.

## Use it

It is a single file, with a window and buttons. No commands. It is in English and Spanish, and follows the light or dark mode of your system.

1. **Install [Python](https://www.python.org/downloads/)** 3.10 or newer, if you do not have it.
2. **Download** [`nikon_z_5ghz_wifi_fix.py`](nikon_z_5ghz_wifi_fix.py): open it and press the download button ("Download raw file").
3. **Connect one camera** by USB, switch it on and close NX Studio and similar programs.
4. **Double-click the file** and press **Check camera**. Checking never changes anything.

The first time, it asks to download a small component, [nzlang](https://github.com/loglux/NikonZLanguageUnlock), into its own folder.

If your camera can be changed, **choose where you use it**. The window shows which channels you gain and lose. Charge the battery, then press **Change region**. Afterwards, switch the camera off and on, and look for your 5 GHz network.

**To undo it**, check the camera again and press **Go back to the original region**. This only works on the computer that made the change, because the value it had the first time is saved there, in the `.nikon-z-5ghz-wifi-fix` folder of your user folder.

**If the tool reports a failure during the change, do not repeat it.** Open an issue with the full text.

Windows uses its normal camera driver, so Zadig is not needed. Linux and macOS use libusb. **Tested on Windows with a real ZR. Linux and macOS have only been tested with simulated cameras.**

## Help add your camera

The most useful report comes from someone who **uses the camera where they bought it and has working 5 GHz**. It shows the value Nikon sets at the factory for that region. Check your camera, press **Copy report** and [open a camera report](../../issues/new?template=camera-report.md). It contains no serial number. See [CONTRIBUTING.md](CONTRIBUTING.md).

## How it works

See [docs/TECHNICAL.md](docs/TECHNICAL.md) for the region table, the service commands and what is proven and what is not.

## Credits and licence

MIT. The USB connection is [nzlang](https://github.com/loglux/NikonZLanguageUnlock) by Vladislav Sorokin; more in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Developed with help from Claude (Anthropic).

Not affiliated with Nikon. "Nikon" is a trademark of Nikon Corporation. This repository contains no Nikon firmware; please do not post any.
