# Manga109Dialog (third-party annotations)

Source: https://github.com/manga109/public-annotations/tree/main/Manga109Dialog
Only the XML files for the 25 series in `../flashback_gold.json` are copied here, unchanged.
License: CC BY 4.0 (LICENSE in this folder), annotations by Aizawa Yamakata Matsui Lab.

The IDs refer to the Manga109 annotation versions v2018.05.31 to v2021.12.30, not the 2026 release.
`scripts/build_gold_sets.py --manga109 ...` maps them onto flashback_gold.json by page and box position
and fills `pronoun_ground_truth.speaker` where it is still empty (`speaker_source: "manga109dialog"`).

Cite: Yingxuan Li, Kiyoharu Aizawa, Yusuke Matsui. "Manga109Dialog: A Large-scale Dialogue Dataset
for Comics Speaker Detection." ICME 2024.
