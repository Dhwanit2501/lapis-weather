# Nature field recordings

These five loops each use a single field recording, with no music or synthesized layers. All five originals are marked [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/) in the linked radio aporee / Internet Archive records. This mark identifies public-domain material; it is not a license. The edits are offered under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

| File | Recording and recordist | Source seconds | Crossfade | Loop | Peak (FS) |
| --- | --- | ---: | ---: | ---: | ---: |
| `nature_surf.wav` | [Ocean Waves, Chuburná, Yucatán, Mexico](https://archive.org/details/aporee_61695_70974) — Josue Amador | 4–72 | 5 s | 63 s | 0.3735 |
| `nature_creek.wav` | [Brook among thawing snow, Alytus, Lithuania](https://archive.org/details/aporee_71794_83851) — Martynas Baranauskas | 34–106 | 4 s | 68 s | 0.4320 |
| `nature_falls.wav` | [Mkcova ravine, third waterfall, Gorenja Trebuša, Slovenia](https://archive.org/details/aporee_47307_53754) — marusic.bojan | 22–98 | 6 s | 70 s | 0.2283 |
| `nature_leaves.wav` | [Leaf waterfall, Sasino, Poland](https://archive.org/details/aporee_24520_28455) — maciej janasik, wind through a birch grove | 7–90 | 6 s | 77 s | 0.2887 |
| `nature_crickets.wav` | [Crickets of the nightfall, Ellend, Hungary](https://archive.org/details/aporee_46225_52518) — xrc | 32–106 | 5 s | 69 s | 0.2462 |

The [surf MP3](https://media.australwaves.com/audio/watrsurfstereothesoundoftheoceanchuburna17082023_e30dbb24.mp3) came via AustralWaves. All five input MP3 checksums matched the original archive listings.

## Preparation

- Decoded to mono and resampled to 22,050 Hz. Applied two-pole high-pass / low-pass filters at 95 / 8,200 Hz for water, 165 / 8,700 Hz for foliage and 125 / 8,200 Hz for crickets.
- Overlapped the tail and head with an equal-power cosine/sine crossfade, then rotated the cycle to put the file boundary at a quiet sample pair outside the overlap. No fade to silence.
- Set gain for 0.040 RMS (−28 dBFS), with soft peak control above 0.24 full scale. Verified signed 16-bit mono PCM WAVs, measured RMS 0.03998–0.04001.
- Checked source descriptions and spectrograms for non-ambient intrusions. No obvious bird or other animal calls stood out in the water or foliage selections. Crickets are isolated in their own file so the mixer can mute them during weather. This was a visual spectral check, not a listening test.
