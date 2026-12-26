# nikon-z-5ghz-wifi-fix

**English** · [Español](README.es.md)

Does your imported Nikon Z see 2.4 GHz networks but never your 5 GHz one? This tool shows which Wi-Fi channels the camera can use, and changes its Wi-Fi region to the one where you use it. Over USB, without touching the firmware.

Each camera stores a number that decides which Wi-Fi channels it can use. If your model has not been tested yet, or you want more control, you can also [**choose that number yourself**](#choose-the-value-by-hand).

> **Beta, with no guarantee.** Tested on only one camera: a Nikon ZR.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/window-en-dark.png">
  <img alt="The tool compares the camera's current channels with those of the chosen region" src="docs/window-en.png">
</picture>

## Why it happens

Nikon Z cameras store a **Wi-Fi region** that decides which channels they can use. For example:

| | 5 GHz channels |
|---|---|
| ZR sold in Asia | 149-161 |
| Home routers in Europe | 36-64 and 100-140 |

None of them match, so the camera never shows the network. It is not broken, and changing the Wi-Fi password does not help.

## Does it work with my camera?

| Camera | Status |
|---|---|
| **ZR** with firmware V2.00 | ✅ **Tested** from Asia to Europe, and going back too. The other regions have not been tested. |
| ZR with other firmware, Z5, Z5 II, Z6, Z6 II, Z6 III, Z7, Z7 II, Z8, Z9, Z30, Z50, Z50 II, Z f, Z fc | ⚠️ **Not tested.** It offers no regions, but you can [**choose the value by hand**](#choose-the-value-by-hand). |

**If you have a Z5, Z fc or Z30:** Nikon lists 5 GHz for the Z5 and Z fc only in the Americas, and nowhere for the Z30. You may not get 5 GHz even if you change the value.

What is known about each model is in the [technical notes](docs/TECHNICAL.md#regions-of-each-model).

## Before you use it

- **It is at your own risk.** It changes an internal setting through the camera's service mode. It could affect your warranty, and nobody can promise that nothing will go wrong.
- **Choose the place where you use the camera.** Each country allows different Wi-Fi channels, and using others may be illegal.

## How to use it

1. **Install [Python](https://www.python.org/downloads/)** 3.10 or newer, if you do not have it.
2. **Download** [`nikon_z_5ghz_wifi_fix.py`](nikon_z_5ghz_wifi_fix.py): open it and press the download button ("Download raw file").
3. **Charge the battery**, connect one camera by USB and switch it on. Close NX Studio and similar programs.
4. **Double-click the file** and press **Check camera**. This only reads, it changes nothing.
5. **Choose where you use the camera** and press **Change region**.
6. **Switch the camera off and on**, and look for your 5 GHz network.

The first time, it asks to download a small component, [nzlang](https://github.com/loglux/NikonZLanguageUnlock), into its own folder.

**To undo it**, check the camera again and press **Go back to the original region**. Do it on the same computer, because the value it had is saved there.

**If it reports a failure during the change, do not repeat it.** [Open a report](../../issues/new?template=camera-report.md) with the full text.

Tested on Windows with a real ZR. Linux and macOS have only been tested with simulated cameras.

## Choose the value by hand

This is the tool's most powerful option. The value is the number that the camera stores to know which Wi-Fi channels it can use. Instead of choosing a region, you choose that number.

**There is no number that works for every camera.** The right one depends on your model and on where you use it, so do not copy the one from a different model.

- **You can try it on any Nikon Z**, even if nobody has tested that model yet.
- **47 values to choose from**, each with its 2.4 and 5 GHz channels and its maximum width (20, 40 or 80 MHz).
- **It saves the original value** before changing anything, so you can go back.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/by-hand-en-dark.png">
  <img alt="List of values with their channels and maximum width" src="docs/by-hand-en.png">
</picture>

**How to use it:** check the camera, press **Choose the value by hand**, accept the three warnings and choose a value from the list.

### Suspected values

**Only the two marked ✅ have been seen on a real camera.** The rest are what we suspect after comparing the channels in Nikon's manuals with the list of values.

| Camera | Europe | Asia | USA, Canada, Mexico | Rest of the Americas |
| --- | --- | --- | --- | --- |
| **ZR** | **6 ✅** | 16 ✅ | 22 ? | 24 ? |
| Z5 II, Z6 III | 6 ? | 16 ? | 22 ? | 24 ? |
| Z8 | 6 ? | 16 ? | 31 ? | 39 ? |
| Z50 II | 10 ? | 16 ? | 22 ? | 24 ? |
| Z f, Z9, Z6 II, Z7 II | 10 ? | no 5 GHz | 22 ? | 24 ? |
| Z5, Z fc | no 5 GHz | no 5 GHz | 22 ? | 24 ? |
| Z30 | no 5 GHz | no 5 GHz | no 5 GHz | no 5 GHz |
| Z6, Z7, Z50 | unknown | unknown | unknown | unknown |

✅ seen on a real ZR · ? suspected, not confirmed · "no 5 GHz": Nikon does not list it there for that model

Some countries are different, such as Ukraine, Georgia, India or Australia. See the [values of each model](docs/TECHNICAL.md#regions-of-each-model).

### You can find out your value

**You do not have to trust this table.** You can work out your camera's value yourself, with the tool, your router and Nikon's manual. That is how the first camera was fixed, and almost every step only reads.

**[Follow the step-by-step guide →](docs/FIND-YOUR-VALUE.md)**

### The risks

> **It is also the riskiest option.** The camera may simply reject the value. But if your model understands the command differently, it could stop working properly and need a repair. Going back uses the same command, so it is not guaranteed. The channels in the list were read from the Z5 and Z8 firmware, and may be different on other models. Values from 29 on have only been seen in the Z8.

## Help add your camera

Check your camera, press **Copy report** and [post it here](../../issues/new?template=camera-report.md). It contains no serial number.

The most useful one comes from someone who **uses the camera where they bought it and has working 5 GHz**, because it shows the factory value for that region. If you have chosen a value by hand, tell us how it went too, even if it did not work.

## More information

- [Technical notes](docs/TECHNICAL.md): regions, values, commands, and what is proven and what is not.
- [How to contribute](CONTRIBUTING.md).

The tool changes only the Wi-Fi region. It does not touch the firmware, the sales region or the menu languages.

## Credits and license

MIT. The USB connection is [nzlang](https://github.com/loglux/NikonZLanguageUnlock), by Vladislav Sorokin; more in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Developed with help from Claude (Anthropic).

Not affiliated with Nikon. "Nikon" is a trademark of Nikon Corporation. This repository contains no Nikon firmware; please do not post it here.
