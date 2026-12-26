# Contributing

## Reports

Check your camera, press **Copy report** and paste it in a new issue. Reading is enough; please do not experiment with writing.

## Telling us how it went

If you change a camera marked ⚠️, open a report whether it worked or not. A failure is just as useful.

A camera moves to `TESTED` when its owner confirms, with the exact firmware version, that the value survives a restart, the 5 GHz network works, and going back to the original region works. A different version is a different entry. Update the table in both READMEs too.

## Adding a model to `REGIONS`

1. **Nikon's manual for that model lists its Wi-Fi frequencies by region.** Link the page in docs/TECHNICAL.md.
2. **Each region is matched to the index with exactly those channels.** Do not copy the list of another model.

Please do not add a box to type any index, and do not upload Nikon firmware, decrypted files or backups.

## Tests

```
pip install pytest nzlang==1.1.3
pytest
```
