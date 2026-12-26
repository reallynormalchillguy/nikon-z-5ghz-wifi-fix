# Contributing

## Reports

Check your camera, press **Copy report** and paste it in a new issue. Reading is enough, and it changes nothing. If you want to change the value of an untested camera, follow [the guide](docs/CHECK-YOUR-VALUE.md) first.

## Telling us how it went

If you choose a value by hand, open a report whether it worked or not. A failure is just as useful.

## Marking a camera as tested

1. **Its owner confirms, with the exact firmware version,** that the value survives a restart, the 5 GHz network works, and going back to the original value works. A different version is a different entry.
2. **Nikon's manual for that model lists its Wi-Fi channels by region.** Link the page in docs/TECHNICAL.md, and match each region to the index with exactly those channels. Do not copy the list of another model.

The Z5 is an exception to both points: Nikon lists no 5 GHz in Europe for it (see `NOT_OFFERED`), and going back has not been confirmed yet.

Then add it to `TESTED`, `TRIED` and `REGIONS`, and update the tests and the table in both READMEs.

## Adding a value

If a camera reports a `wifi_index` that is not in the table, add it to `_RULES` with its 2.4 and 5 GHz channels and say where they come from. It can then be chosen by hand too.

Please do not add a box to type any number, and do not upload Nikon firmware, decrypted files or backups.

## Tests

```
pip install pytest nzlang==1.1.3
pytest
```
