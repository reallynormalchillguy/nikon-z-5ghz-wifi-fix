# Check the value before you change it

**English** · [Español](COMPRUEBA-TU-VALOR.md)

Your camera stores a number, its **value**, that decides which Wi-Fi channels it can use. The [table of suspected values](../README.md#suspected-values) says which one we think each model needs. This guide helps you make sure before you touch the camera. **Steps 1 to 3 change nothing.**

The example is the first camera that was fixed: a Nikon ZR bought in Asia and used in Europe.

## 1. Read the value it has now

Connect the camera, open the tool and press **Check camera**. It shows the Wi-Fi index, which is the value, and its channels. **Write the value down.**

> **Example:** the ZR had 16, with 5 GHz channels 149-161.

## 2. Check that the region is the problem

Look up in your router's settings which 5 GHz channel it uses.

- **It is not among the camera's channels:** the region is the problem. Go on.
- **It is among them:** the problem is something else. Do not change the value.

> **Example:** the router only went up to channel 128, and the camera started at 149. They could never see each other.

## 3. Look for your model in the table

Find your model and your region in the [table of suspected values](../README.md#suspected-values).

- **It gives a number:** check that the channels of that value in the [list](TECHNICAL.md#wi-fi-index-table) include your router's.
- **It says "off":** the camera has 5 GHz, but Nikon does not offer it in your region. Another value might turn it on, but so far that has only been done on a Z5, and it may not be allowed. Ask in an issue before you try.
- **It says "not listed":** Nikon does not mention 5 GHz for that model anywhere. Do not change the value.
- **Your country or your model is not there:** [see below](#if-your-country-or-model-is-not-in-the-table).

Look at the [reports](../../../issues) too. One from your same model, bought where you use yours and with 5 GHz working, is the best proof. If it does not match the table, do not change anything yet and ask in an issue.

> **Example:** for a ZR in Europe, the table says 6. Its channels include 36-64 and 100-140, the ones the router uses.

## 4. Try it

1. Read the [risks](../README.md#the-risks). From here on, you do change the camera.
2. Charge the battery and connect the camera.
3. Press **Choose the value by hand**, accept the warnings and choose the value. The tool saves the one you had.
4. Switch the camera off and on, and press **Check again**. The new value should still be there.
5. Look for your 5 GHz network, connect and transfer a file.

**Try one value, not one after another.** If the camera rejects it or the tool reports a failure, do not repeat it.

If it does not work, go back to the original value with the tool, or choose the one you wrote down.

> **Example:** the ZR accepted 6, kept it after restarting, found the 5 GHz network and transferred files.

## 5. Tell us how it went

Press **Copy report** and [post it](../../../issues/new?template=camera-report.md), even if it did not work. That is how a "?" in the table becomes a ✅.

## If your country or model is not in the table

First look at the [values of each model](TECHNICAL.md#regions-of-each-model). They include countries that do not follow the table, such as Ukraine, Georgia, India or Australia.

If it is not there either, you can work it out as we did with the others:

1. Open [Nikon's online manual](https://onlinemanual.nikonimglib.com/) for **your exact model**, in English. In the technical notes, look for "Compliance information", "Bluetooth and Wi-Fi" or "Specifications".
2. Find the Wi-Fi frequencies for your country. To turn MHz into 5 GHz channels, **subtract 5000 and divide by 5**. For example, 5180 is channel 36, and 5320 is 64. For 2.4 GHz, "channel 11" means 1-11, and "channel 13" means 1-13.
3. Look in the [list of values](TECHNICAL.md#wi-fi-index-table) for the ones with exactly those channels, both 2.4 and 5 GHz. If there are several, they differ in their maximum width. The one that reaches the most MHz is the most likely: the only factory value seen so far was like that.
4. Before you try it, share it in an [issue](../../../issues).

The list comes from reading the firmware of a Z5 (1.50) and a Z8 (3.12), and the other models are assumed to use the same one. If you can check it on another model, tell us what you find, but please do not share Nikon's firmware.
