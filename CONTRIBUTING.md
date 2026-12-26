# Contributing

## Reports

Check your camera, press **Copy report** and paste it in a new issue. Reading is enough; please do not experiment with writing.

## Confirming a region

If you change a ZR V2.00 to a region that is not yet marked as tested, tell us how it went. If it survives a restart and the 5 GHz network works, it can be added to `TRIED`.

## Letting another camera be changed

All of these are required:

1. **Nikon lists 5 GHz regions for that model.** Link the manual page, and check that the regions match `REGIONS`.
2. **The owner tested it on their own camera**, knowing the risks: the value survives a restart, the 5 GHz network is found, files transfer, and going back to the original region works.
3. **The exact firmware version** is stated. A different version is a different entry.

Then add it to `WRITABLE` in `nikon_z_5ghz_wifi_fix.py`, update the tests, and update the table in both READMEs.

Please do not add a box to type any index, and do not upload Nikon firmware, decrypted files or backups.

## Tests

```
pip install pytest nzlang==1.1.3
pytest
```
