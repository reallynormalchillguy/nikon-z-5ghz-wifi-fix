# nikon-z-5ghz-wifi-fix

**English** · [Español](README.es.md)

Does your imported Nikon Z see 2.4 GHz networks but never your 5 GHz one? This tool shows which Wi-Fi channels the camera can use, and changes its Wi-Fi region to the one where you use it. Over USB, without touching the firmware.

Each camera stores a number that decides which Wi-Fi channels it can use. If your model has not been tested yet, or you want more control, you can also [**choose that number yourself**](#choose-the-value-by-hand).

> **Beta, with no guarantee.** Tested on only two cameras: a Nikon ZR and a Nikon Z5.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/window-en-dark.png">
  <img alt="The tool compares the camera's current channels with those of the chosen region" src="docs/window-en.png" width="440">
</picture>

## Why it happens

Nikon Z cameras store a **Wi-Fi region** that decides which channels they can use. For example:

| | 5 GHz channels |
|---|---|
| ZR sold in Asia | 149-161 |
| Home routers in Europe | 36-64 and 100-140 |

None of them match, so the camera never shows the network. It is not broken, and changing the Wi-Fi password does not help.

## Does it work with my camera?

- ✅ **ZR with firmware V2.00: tested**, from Asia to Europe and back. The other regions have not been tested.
- ✅ **Z5 with firmware 1.50: tested** in Europe, where Nikon keeps its 5 GHz switched off. With value 10 it finds 5 GHz networks. Going back, and the other regions, have not been tested.
- ⚠️ **Any other Nikon Z, or another firmware: not tested.** The tool offers no regions, but you can [**choose the value by hand**](#choose-the-value-by-hand).

### Suspected values

The value is the number that the camera stores to choose its channels. The tool shows it as "Wi-Fi index". **Only the ones marked ✅ have been seen on a real camera.** The rest are what we suspect after comparing the channels in Nikon's manuals with the list of values.

| Camera | Europe | Asia | USA, Canada, Mexico | Rest of the Americas |
| --- | --- | --- | --- | --- |
| **ZR** | **6 ✅** | 16 ✅ | 22 ? | 24 ? |
| Z5 II, Z6 III | 6 ? | 16 ? | 22 ? | 24 ? |
| Z8 | 6 ? | 16 ? | 31 ? | 39 ? |
| Z50 II | 10 ? | 16 ? | 22 ? | 24 ? |
| Z f, Z9, Z6, Z6 II, Z7, Z7 II, Z50 | 10 ? | off | 22 ? | 24 ? |
| **Z5** | **10 ✅** \* | off | 22 ? | 24 ? |
| Z fc | off | off | 22 ? | 24 ? |
| Z30 | not listed | not listed | not listed | not listed |

✅ seen on a real camera · ? suspected, not confirmed · "off": the camera has 5 GHz, but Nikon does not offer it in that region · "not listed": Nikon does not mention 5 GHz for that model anywhere

\* Nikon does not offer 5 GHz on the Z5 in Europe, so it may not be allowed there. As far as we know, this is the first report of a Z5 using 5 GHz channels in a region where Nikon keeps them off. If you know of an earlier one, [tell us](../../issues).

**Are you in Africa, the Middle East or Oceania?** Look in the [values of each model](docs/TECHNICAL.md#regions-of-each-model). Some other countries do not follow the table either, such as Ukraine, Georgia or India.

**If it says "off"**, another value might turn 5 GHz on. So far it has only been done on a Z5. Since Nikon does not offer it there on that model, it may not be allowed.

**Before you use a number from the table, [check it with the guide](docs/CHECK-YOUR-VALUE.md).** Checking takes a few minutes and changes nothing.

## Before you use it

- **It is at your own risk.** It changes an internal setting through the camera's service mode. It could affect your warranty, and nobody can promise that nothing will go wrong.
- **Choose the place where you use the camera.** Each country allows different Wi-Fi channels, and using others may be illegal.

## How to use it

1. **Install [Python](https://www.python.org/downloads/)** 3.10 or newer, if you do not have it.
2. **Download** `nikon_z_5ghz_wifi_fix.py` from the [latest release](../../releases/latest), under "Assets".
3. **Charge the battery**, connect one camera by USB and switch it on. Close NX Studio and similar programs.
4. **Double-click the file** and press **Check camera**. This only reads, it changes nothing.
5. **Choose where you use the camera** and press **Change region**. If your camera has not been tested, you will see **Choose the value by hand** instead: [read this first](#choose-the-value-by-hand).
6. **Switch the camera off and on**, and look for your 5 GHz network.

The first time, it asks to download a small component, [nzlang](https://github.com/loglux/NikonZLanguageUnlock), into its own folder.

**To undo it**, check the camera again and press **Go back to the original region**. Do it on the same computer, because the value it had is saved there.

**If it reports a failure during the change, do not repeat it.** [Open a report](../../issues/new?template=camera-report.md) with the full text.

Tested on Windows with a real ZR and a real Z5. Linux and macOS have only been tested with simulated cameras.

## Choose the value by hand

This is the tool's most powerful option. Instead of choosing a region, you choose the exact value that the camera stores.

**There is no value that works for every camera.** The right one depends on your model and on where you use it, so do not copy the one from a different model.

- **You can try it on any Nikon Z**, even if nobody has tested that model yet.
- **47 values to choose from**, each with its 2.4 and 5 GHz channels and its maximum width (20, 40 or 80 MHz).
- **It saves the original value** before changing anything, so you can go back.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/by-hand-en-dark.png">
  <img alt="List of values with their channels and maximum width" src="docs/by-hand-en.png" width="440">
</picture>

**How to use it:** check the camera, press **Choose the value by hand**, accept the three warnings and choose a value from the list.

**Which one do I need?** Look for your model in the [suspected values](#suspected-values).

### Check it before you change it

**Do not just copy the number from the table.** In a few minutes, and without changing anything, you can check whether the region is really your problem and whether that value fits your router.

**[Follow the step-by-step guide →](docs/CHECK-YOUR-VALUE.md)**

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

Copyright (C) 2026 reallynormalchillguy. [GPL-3.0-or-later](LICENSE): if you share a modified version, share its code too, under the same license. The USB connection is [nzlang](https://github.com/loglux/NikonZLanguageUnlock), by Vladislav Sorokin; more in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Developed with help from Claude (Anthropic).

Not affiliated with Nikon. "Nikon" is a trademark of Nikon Corporation. This repository contains no Nikon firmware; please do not post it here.
