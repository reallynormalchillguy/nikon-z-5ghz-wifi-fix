# How to find your camera's value

**English** · [Español](ENCUENTRA-TU-VALOR.md)

Your camera stores a number, its **value**, that decides which Wi-Fi channels it can use. You can work out which one you need without any special knowledge. Steps 1 to 4 change nothing in the camera.

We have already done steps 3 and 4 for you for every model we know: the results are the [suspected values](../README.md#suspected-values). What is missing is someone to confirm them on a real camera, and this guide lets you check them yourself.

This is how the first camera was fixed: a Nikon ZR bought in Asia and used in Europe. It is the example in every step.

## 1. Read the value your camera has now

Connect the camera, open the tool and press **Check camera**. It shows the Wi-Fi index, which is the value, and its channels. Write the value down.

> **Example:** the ZR had 16, with 5 GHz channels 149-161.

## 2. Check that the region is really the problem

Look up in your router's settings which 5 GHz channel it uses.

- **It is not among the camera's channels:** the region is the problem. Go on.
- **It is among them:** the problem is something else. Do not change the value.

> **Example:** the router only went up to channel 128, and the camera started at 149. They could never see each other.

## 3. Find out which channels Nikon allows in your country

Open [Nikon's online manual](https://onlinemanual.nikonimglib.com/) for **your exact model** and look for "Compliance information", "Bluetooth and Wi-Fi" or "Specifications", in the technical notes. The English version lists the frequencies by region. There is a direct link for each model in the [technical notes](TECHNICAL.md#regions-of-each-model).

The manual gives frequencies in MHz. To turn them into 5 GHz channels, **subtract 5000 and divide by 5**:

| MHz | Channel | | MHz | Channel |
|---|---|---|---|---|
| 5180 | 36 | | 5700 | 140 |
| 5320 | 64 | | 5745 | 149 |
| 5500 | 100 | | 5825 | 165 |

For 2.4 GHz, the manual says "channel 11" (1-11) or "channel 13" (1-13).

**If it lists no 5 GHz for your country, stop here.** Nikon does not offer it there on that model, and it may not work or not be allowed.

> **Example:** for Europe, the [ZR manual](https://onlinemanual.nikonimglib.com/zr/en/15-15.html) gives channel 13, 5180-5700 MHz and 5745-5825 MHz. That is 1-13, and 36-64, 100-140 and 149-165.

## 4. Find the value with those same channels

Compare them with the [table of values](TECHNICAL.md#wi-fi-index-table). **Both the 2.4 and the 5 GHz channels must match.** Several values usually do, and they differ in their maximum width: 20, 40 or 80 MHz. The only factory value seen so far was the 80 MHz one, so it is the most likely.

Then compare your result with two other clues:

- The [suspected values](../README.md#suspected-values) table.
- The [reports](../../../issues) of cameras of your model, bought where you use yours and with 5 GHz working. This is the best proof.

If they do not agree, do not change anything yet: ask in an issue.

> **Example:** 5 and 6 have exactly those channels. 6 is the one that reaches 80 MHz.

## 5. Try it

1. Read the [risks](../README.md#choose-the-value-by-hand). From here on, you do change the camera.
2. Charge the battery and connect the camera.
3. Press **Choose the value by hand**, accept the warnings and choose the value. The tool saves the one you had.
4. Switch the camera off and on, and press **Check again**. The new value should still be there.
5. Look for your 5 GHz network, connect and transfer a file.

**Try one value, not one after another.** If the camera rejects it or the tool reports a failure, do not repeat it.

If it does not work, go back to the original value with the tool, or choose the one you wrote down.

> **Example:** the ZR accepted 6, kept it after restarting, found the 5 GHz network and transferred files.

## 6. Tell us how it went

Press **Copy report** and [post it](../../../issues/new?template=camera-report.md), even if it did not work. With your result, the next person with your model will no longer have to guess.

## For those who want to go further

The list of values comes from reading the firmware of a Z5 (1.50) and a Z8 (3.12): the code that turns each value into channels and a width. The other models are assumed to use the same list. If you can analyse the firmware of another model, the [technical notes](TECHNICAL.md) say what to look for, and we would love to know whether it matches. Please share only your findings, never Nikon's firmware.
