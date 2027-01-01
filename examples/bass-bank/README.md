# Bass-only 40 preset bank

This is the **preset parameter data** for 40 personal bass patches, with P41–80
empty. No NAM model weight blobs, impulse-response audio, proprietary firmware,
or device-specific calibration is included. The bank references user NAM slots
1–9 and user cabinet slots 1–6; the manifest fixes their required order and
SHA-256 hashes. The firmware does not install this bank automatically.

To recreate the private assets, download the exact original archives into
`downloads/` under the source names in the manifest (with a .zip extension).
See the source links below. Use the original creators’ terms and do not
redistribute the downloaded or converted captures unless expressly permitted.
From the repository root, with Python and Node installed:

```sh
python examples/bass-bank/prepare-assets.py
```

Compare all output hashes with `ready/manifest.json` before use. This step
does not connect to a device. A different download revision may fail the hash
check. Install the NAM and IR files at their exact manifest indices, then
restore Bass-Only-40.json via the compatible editor or a tested uploader.
Back up the device first. Do not restore preset settings without their assets,
or the references may resolve to missing/different models.

## Original sources

- [Ampeg B-15 Fliptop](https://www.tone3000.com/tones/ampeg-b15-fliptop-26828)
- [Noble Bass Preamp](https://www.tone3000.com/tones/noble-bass-preamp-96538)
- [Aguilar Tone Hammer 500](https://www.tone3000.com/tones/aguilar-tone-hammer-500-45787)
- [Acme Audio Motown DI](https://www.tone3000.com/tones/acme-audio-motown-di-wb-3-114271)
- [Ampeg SVT Classic 6x10](https://www.tone3000.com/tones/ampeg-svt-classic-with-6x10-28202)
- [Mark Bass Little Mark](https://www.tone3000.com/tones/mark-bass-little-mark-26542)
- [Fender Rumble 100](https://www.tone3000.com/tones/fender-rumble-100-28269)
- [GK MB500](https://www.tone3000.com/tones/gk-mb500-2447)
- [Ampeg SVT410HLF](https://www.tone3000.com/tones/ampeg-svt410hlf-102142)
- [AVLTech Eminence 115](https://www.tone3000.com/tones/1x15-avltech-eminence-legend-kel-hm-2d-2796)
- [Glockenklang DUO 2x10](https://www.tone3000.com/tones/glockenklang-duo-2x10-70612)
- [GK RBH 410](https://www.tone3000.com/tones/gk-rbh-410-102146)
