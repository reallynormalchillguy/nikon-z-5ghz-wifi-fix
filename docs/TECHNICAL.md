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

**Assumed, not proven**
- The ZR firmware has not been analysed. Its table is taken to be the same as in the Z5 and Z8.
- Each region's index is the factory value there. They match the channels in Nikon's manual, but only a ZR sold in Asia has been read.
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

In each group of three, the maximum width is 20, 40 and 80 MHz. For 23-24 it is 20 and 40; for 25 it is 80. The Z8 has further indexes from 29 up, which this tool does not decode.

## Service orders

Each order is a list of five numbers (the order and four parameters) inside a vendor PTP operation: `0x94FD` with no data, `0x94FF` to read data.

| Order | Purpose | Used here |
|---|---|---|
| `0xF001` / `0xF002` | Enter / leave service mode | Yes |
| `0xF006` | Read `[region, Wi-Fi index]` | Yes |
| `0xF005` | Set the Wi-Fi index (first parameter) | Only to change the region or go back |
| `0xF004` | Set region and Wi-Fi index, **and reset other settings** | **Never** |

## Regions offered

Taken from Nikon's ZR manual and matched to the table above, always with the widest variant available.

| Region | Index | Tried on a real ZR |
|---|---|---|
| Europe (except Armenia, Azerbaijan, Georgia), Cyprus, UK, Turkey, Israel, India | 6 | Yes |
| Asia, most of Africa and the Middle East, Armenia, Guam, New Caledonia, Tahiti | 16 | Read only (its factory value) |
| USA, Canada, Mexico, Australia, New Zealand, Fiji | 22 | No |
| Other countries in the Americas | 24 | No |
| Algeria, Azerbaijan, Egypt, Georgia, Morocco, Republic of the Congo | 10 | No |

Indexes 17-19 and 25 are valid too, but Nikon's ZR manual has no region with those channels, so the tool does not offer them.

## Safety rules in the code

- Only cameras in `WRITABLE` can be changed, and only to an index in `REGIONS`.
- The first value is saved before writing, and an existing backup is never overwritten.
- The change is sent once. It is never retried, and an uncertain result is reported as uncertain.
