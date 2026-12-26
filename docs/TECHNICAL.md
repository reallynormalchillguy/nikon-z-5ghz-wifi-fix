# Technical notes

## Status of each claim

**Read directly in firmware** (Z5 1.50 and Z8 3.12)
- The sales region and the Wi-Fi index are two separate values, stored together.
- `0xF006` returns both. `0xF005` changes only the Wi-Fi index and saves it.
- Both models reject indexes that do not exist.
- Both use a BCM43455 Wi-Fi chip.

**Seen on a real ZR, V2.00**
- `0xF006` returned region 7, index 16. A router limited to channel 128 was not listed at 5 GHz.
- After `0xF005` with 6, the index read 6 and the 5 GHz network was found.
- Files are transferred over 5 GHz, as reported by its owner using the OpenZCine app.
- Going back to the original region with this tool works, as reported by its owner.

**Seen on a real Z5, V1.50**
- `0xF006` returned region 4, index 7 (5 GHz off), the index expected from Nikon's manual for Europe and Asia.
- `0xF005` with 10 was applied: the index then read 10, and 5 GHz networks appeared on the camera, as reported by its owner. Connecting, transferring files and going back to 7 have not been reported yet.
- The tool (0.6.3b1) reported an error for that change, although the value had been saved. The exact message was not kept. Since 0.6.4b1 the tool reads the value again after every change, and never sends the change twice.

**Assumed, not proven**
- Only the Z5 and Z8 firmware has been analysed. The table and `0xF005` are taken to be the same in the other models. The ZR behaves that way with 6 and 16. The table is not identical even in those two: index 4 differs.
- Each region's index is the factory value there. They match the channels in Nikon's manual, but only a ZR sold in Asia and the Z5 above have been read.
- Whether a firmware update keeps the value.

## Wi-Fi index table

| Index | Internal rule | 2.4 GHz | 5 GHz |
|---|---|---|---|
| 1-3 | XT/0x50 | 1-13 | 36-64, 100-140 |
| 4-6 | XT/0x51 | 1-13 | 36-64, 100-140, 149-165 |
| 7 | XT/0x52 | 1-11 | none |
| 8-10 | XT/0x53 | 1-11 | 36-64 |
| 14-16 | XT/0x54 | 1-11 | 149-161 |
| 17-19 | XT/0x55 | 1-11 | 36-64, 100-132, 149-161 |
| 20-22 | XT/0x56 | 1-11 | 36-64, 100-116, 132-140, 149-165 |
| 23-24 | XT/0x59 | 1-11 | 36-64, 149-161 |
| 25 | XT/0x57 | 1-13 | 36-64, 149-165 |

In each group of three, the maximum width is 20, 40 and 80 MHz. For 23-24, 38-39 and 40-41 it is 20 and 40; for 25 it is 80.

Index 4 is different in each firmware: in the Z5 it is XT/0x51, but in the Z8 it is XT/0x50 (20 MHz), the same as index 1, without 149-165. The tool lists only the channels they share.

Only in the Z8 (all with 2.4 GHz channels 1-11, except 48-53, with 1-13):

| Index | Internal rule | 5 GHz |
|---|---|---|
| 29-31 | XT/0x5A | 36-48, 100-116, 132-140, 149-165 |
| 32-34 | XT/0x5B | 52-64, 100-116, 132-140, 149-165 |
| 35-37 | XT/0x5C | 100-116, 132-140, 149-165 |
| 38-39 | XT/0x5D | 36-48, 149-161 |
| 40-41 | XT/0x5E | 52-64, 149-161 |
| 42-44 | XT/0x5F | 52-64 |
| 45-47 | XT/0x60 | 36-48 |
| 48-50 | XT/0x61 | 52-64, 100-140, 149-165 |
| 51-53 | XT/0x62 | 100-140, 149-165 |

## Service orders

Each order is a list of five numbers (the order and four parameters) inside a vendor PTP operation: `0x94FD` with no data, `0x94FF` to read data.

| Order | Purpose | Used here |
|---|---|---|
| `0xF001` / `0xF002` | Enter / leave service mode | Yes |
| `0xF006` | Read `[region, Wi-Fi index]` | Yes |
| `0xF005` | Set the Wi-Fi index (first parameter) | Only to change the region or go back |
| `0xF004` | Set region and Wi-Fi index, **and reset other settings** | **Never** |

## Regions of each model

Taken from each model's manual and matched to the table above, with the widest variant available. **They are different for each model: do not copy them.** The index of a region is deduced from its channels, except on the ZR, where 16 (Asia) was read from a real camera and 6 (Europe) was tested. The tool offers regions only for the ZR and the Z5.

**[ZR](https://onlinemanual.nikonimglib.com/zr/en/15-15.html), [Z5 II](https://onlinemanual.nikonimglib.com/z5II/en/compliance_information_385.html)**

| Region | Index |
|---|---|
| Europe (except Armenia, Azerbaijan, Georgia), UK, Israel, Turkey, India | 6 |
| Asia, most of Africa and the Middle East, Armenia | 16 |
| USA, Canada, Mexico, Australia, New Zealand, Fiji | 22 |
| Other countries in the Americas | 24 |
| Algeria, Azerbaijan, Egypt, Georgia, Morocco, Republic of the Congo | 10 |

**[Z6 III](https://onlinemanual.nikonimglib.com/z6III/en/bluetooth_and_wi-fi_403.html)**: as above, but the last group is Algeria, Egypt, Morocco, Republic of the Congo and Ukraine.

**[Z50 II](https://onlinemanual.nikonimglib.com/z50II/en/15-15.html)**

| Region | Index |
|---|---|
| Europe, UK, Cyprus, Israel, Turkey, Algeria, Egypt, Morocco, Republic of the Congo | 10 |
| Asia, most of Africa and the Middle East | 16 |
| India | 6 |
| USA, Canada, Mexico, Australia, New Zealand, Fiji | 22 |
| Other countries in the Americas | 24 |

**[Z f](https://onlinemanual.nikonimglib.com/zf/en/bluetooth_and_wi-fi_guid-06532284-9899-b3f6-ae6f-36f547f70f07_331.html), [Z9](https://onlinemanual.nikonimglib.com/z9/en/bluetooth_and_wi-fi_guid-05d29ed9-d695-0127-d42d-e2c4039eb887_313.html), [Z6 II, Z7 II](https://onlinemanual.nikonimglib.com/z7II_z6II/en/15_technical_notes_16.html), [Z6, Z7](https://onlinemanual.nikonimglib.com/z7_z6/en/14_technical_notes_06.html)**

| Region | Index |
|---|---|
| Europe, except Georgia | 10 |
| Africa, Asia, Oceania (5 GHz off) | 7 |
| USA, Canada, Mexico | 22 |
| Other countries in the Americas | 24 |
| Georgia | 16 |

**[Z50](https://onlinemanual.nikonimglib.com/z50/en/90_technical_notes_08.html)**

| Region | Index |
|---|---|
| Europe (except the countries below), Uzbekistan | 10 |
| Africa, Asia, Oceania, Albania, Armenia, Georgia, Kyrgyzstan, Moldova, Tajikistan (5 GHz off) | 7 |
| USA, Canada, Mexico | 22 |
| Other countries in the Americas | 24 |

**[Z5](https://onlinemanual.nikonimglib.com/z5/en/15_technical_notes_08.html), [Z fc](https://onlinemanual.nikonimglib.com/zfc/en/15-15.html)**

| Region | Index |
|---|---|
| Africa, Asia, Bolivia, Europe, Oceania (5 GHz off) | 7 |
| USA, Canada, Mexico | 22 |
| Other countries in the Americas | 24 |

On the Z5, the tool offers index 10 for Europe although Nikon lists no 5 GHz there. It was chosen because 36-64 are the channels Nikon uses in Europe on the Z6, Z7 and Z50, which are from the same generation. The tool warns about it before the change.

**[Z8](https://onlinemanual.nikonimglib.com/z8/en/bluetooth_and_wi-fi_392.html)**

| Region | Index |
|---|---|
| Europe, UK, Israel, Turkey | 6 |
| Asia, except the countries below | 16 |
| USA, Canada, Mexico | 31 |
| Other countries in the Americas | 39 |
| Australia, New Zealand, Fiji | 22 |
| Russia, Belarus, Kazakhstan, Ukraine | 10 |
| India | 25 |
| Africa, Middle East, Taiwan, Bangladesh, Pakistan, Bolivia (5 GHz off) | 7 |

The Z9, Z5, Z6, Z7, Z6 II, Z7 II and Z50 manuals give 5180-5825 MHz for the USA without its gaps; the same gaps as in the Z f are assumed. The Z6 and Z7 have separate manuals: the general one lists Europe and the Americas, and [the one for Asia](https://onlinemanual.nikonimglib.com/z7_z6/en-nsg/14_technical_notes_06.html) lists only 2.4 GHz. The [Z30](https://onlinemanual.nikonimglib.com/z30/en/15-15.html) manual does not mention 5 GHz.

## Safety rules in the code

- Regions are offered only on cameras in `TESTED`, from the list of that model in `REGIONS`.
- By hand, after three warnings, any index in the tables above can be chosen, on any Nikon Z. Other numbers are never written: the two firmwares analysed reject them, but nobody knows what another model would do with a number that is not in its table.
- Cameras that are not a Nikon Z are never put in service mode.
- The first value is saved before writing, and an existing backup is never overwritten.
- The change is sent once. It is never retried, and an uncertain result is reported as uncertain.
