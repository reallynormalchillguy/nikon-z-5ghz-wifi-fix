# Contributing

## Reports

Check your camera, press **Copy report** and paste it in a new issue. Reading is enough; please do not experiment with writing.

## Adding a camera to the fix

All four are required:

1. **Nikon lists 5 GHz for that model in Europe.** Link the manual page.
2. **The target value is known**, ideally read from a camera of that model bought in Europe.
3. **The owner tested it on their own camera**, knowing the risks: the value survives a restart, the 5 GHz network is found, files transfer, and going back to the original region works.
4. **The exact firmware version** is stated. A different version is a different entry.

Then add a line to `FIXES` in `nikon_z_5ghz_wifi_fix.py`, update the tests, and update the table in both READMEs.

Please do not add an option to choose the index by hand, and do not upload Nikon firmware, decrypted files or backups.

## Tests

```
pip install pytest nzlang==1.1.3
pytest
```
