# Fact Shock Mascot v1 — Stage 1 Asset Audit

**Audit branch:** `experiment/remotion-walk-cycle`  
**Asset directory:** `assets/stickman/characters/fact-shock-mascot-v1/`  
**Existing rig:** `scripts/stickman/sprite_rig.py`  
**Atlas slicer:** `scripts/stickman/assets/sprite_atlas.py`  
**Scope:** Inspect and document the existing source assets only. No sprite files were edited, renamed, regenerated, or deleted.

## Result

- The manifest identifies the set as `fact-shock-mascot-v1` and declares exactly 14 sprites.
- All 14 expected PNGs are present in the GitHub directory and were opened for visual inspection.
- The manifest declares all sprites as RGBA PNGs with transparent and opaque pixels. It records dimensions, byte sizes, alpha statistics, and SHA-256 checksums.
- The Python loader requires exactly these 14 files and checks each file's SHA-256, PNG/RGBA format, dimensions, and alpha transparency before loading.
- The current Remotion experiment reuses these files from the existing asset directory; no duplicate sprite copies are needed.

## Sprite inventory

Dimensions, byte sizes, alpha statistics, and SHA-256 values below are transcribed from `asset-manifest.json`. They are the manifest's recorded values, not newly recomputed hashes in this audit.

| Sprite | Dimensions (px) | Bytes | Transparent pixels | SHA-256 |
|---|---:|---:|---:|---|
| `head.png` | 293 × 296 | 88,663 | 20,659 | `ac5932952a2d5285a959ad2244ff9ec5e3aeebb` |
| `torso.png` | 247 × 279 | 74,374 | 18,386 | `510fc95ed661966bc9bcaa8835bed3f50618893d5585c6dbbbcafa437fa895a1` |
| `upper_arm_left.png` | 84 × 190 | 17,850 | 5,331 | `95b79138ea03d3ed703cd6578c27158792b97c917e43601ec2eb4ce9f7e255e8` |
| `upper_arm_right.png` | 75 × 189 | 17,876 | 3,470 | `b35c6785cc3fb240a2e94d1389e2ae9adbfb3a563582deb4d8a618d446a41726` |
| `lower_arm_left.png` | 75 × 293 | 14,566 | 12,458 | `9c210c4b79d880f9251c123a5007d883f7d925bd44cc1fa4c72484e6a86d3c72` |
| `lower_arm_right.png` | 56 × 294 | 14,170 | 6,652 | `9e961ca4af276d82c9da04caa724e47e7fad97d26b1685d58e3e8b3aac999973` |
| `hand_left.png` | 128 × 149 | 19,139 | 6,098 | `3cd77133414982e84fe1c6a81309754678d24c92b3df40b54b1e14c0c479dec2` |
| `hand_right.png` | 119 × 154 | 18,049 | 7,065 | `56f258a746d4d6e59fff1b03b8e250a2ba95508058880a141d0a75c1fec08930` |
| `upper_leg_left.png` | 78 × 239 | 13,690 | 5,759 | `ca0045d24e4eda4d666b66dcb7cfcf4911e3e633c88953c1ce23e3d63f32aff4` |
| `upper_leg_right.png` | 79 × 239 | 13,090 | 5,644 | `ea4e355b107ffb0434d3d7d08c6918c5021851f41cb7fd7b849915a3ebc3cf1f` |
| `lower_leg_left.png` | 56 × 227 | 9,893 | 4,740 | `77305cbb3347a622f3df04555396331103cbc492b96ee640e7819db276b0c633` |
| `lower_leg_right.png` | 60 × 226 | 9,948 | 5,823 | `4123cf4ce567b6d6acb1a4176ac91bd263a77d5c079cdfa4f36f0a8856a965d2` |
| `foot_left.png` | 149 × 108 | 20,213 | 5,117 | `8c36ea959aca75af89c4b270aae14bbdc53c396bd0a01a6ed78e0151ab387533` |
| `foot_right.png` | 166 × 115 | 24,179 | 5,913 | `1ab21caa1f9750b20e8280986f60be21742f628c8c47409d67b285b174a0eedf` |

All 14 entries in the manifest declare `alpha_min = 0` and `alpha_max = 255`. The manifest records 45,943 opaque white detail pixels across the set; these details must be preserved when handling transparency.

## Visual inspection findings

1. `head.png` is the complete expressive head, including the backward blue cap, face, eyes, eyebrows, and mouth.
2. `torso.png` is the blue hoodie body **with both sleeves already attached**. Its left and right sleeve/cuff positions are the source of truth for arm attachment.
3. `upper_arm_left.png` and `upper_arm_right.png` are separate blue sleeve-shaped images in the atlas. They are present in the 14-file manifest, but the existing Python rig does not draw them when assembling a character. Do not overlay them on top of `torso.png`; that would duplicate the sleeves.
4. `lower_arm_left.png` and `lower_arm_right.png` are the long dark forearm pieces with blue cuff details. The rig attaches these at the hoodie sleeve pivots.
5. `hand_left.png` is an open glove; `hand_right.png` is a pointing/gesture glove. These are not identical neutral hands, so their visual pose must be considered when testing movement.
6. The upper- and lower-leg sprites are separate dark trouser/leg segments. The shoes are separate left/right blue-and-white sneakers with different orientations.
7. The source atlas has a printed label saying “13 Parts”, while the checked manifest, slicer region map, and Python loader all define 14 sprite files. Treat the manifest and code's exact 14-file contract as authoritative for now; do not silently remove or rename a sprite.

## Other files in the same directory

These are not members of the 14-sprite manifest and must not be loaded as rig body parts:

- `Gemini_Generated_Image_sj7em7sj7em7sj7e.jpeg` — source sprite atlas (470,849 bytes; 1247 × 832 according to manifest).
- `reference.webp` — small visual reference image (14,198 bytes).
- `file_00000000f5dc8243a312ba51ec952662.png` — full promotional character illustration with a background and props (2,326,368 bytes); not an isolated transparent body-part sprite.
- `stage47-sprite-assets.zip` — packaged Stage 4.7 asset archive (357,490 bytes).
- `asset-manifest.json` — asset metadata and checksum manifest.

## Existing rig contract confirmed from source

- Asset set name: `fact-shock-mascot-v1`.
- Required sprite count: exactly 14.
- Normalized hoodie cuff pivots: left `(0.09, 0.74)`; right `(0.9, 0.78)`.
- Forearm pivot at the sleeve end: `(0.5, 0.06)`.
- Hand pivots: left `(0.5, 0.9)`; right `(0.36, 0.9)`.
- Upper/lower leg pivots: `(0.5, 0.06)`.
- Foot pivots: left `(0.78, 0.18)`; right `(0.22, 0.18)`.
- Legs are drawn behind the torso; the torso and head are drawn before the forearms and hands.
- The Python renderer's `_paste_rotated` function returns the next joint position from the same pivot and angle used to place the sprite.

## Stage 1 decision

**Asset inspection is complete.** The 14 sprite files are identified, visually inspected, and reconciled with the manifest and Python rig source. No asset changes were needed.

**Known items to handle in later stages:**
- Stage 2 must assemble a still character using the actual source dimensions and the Python rig's layout.
- Stage 3 must use the exact cuff, hand, leg, and foot pivots above.
- The two upper-arm PNGs remain part of the required asset package but are not drawn by the current Python character assembly.
- The atlas's “13 Parts” label conflicts with the 14-file code/manifest contract and remains documented rather than silently edited.
- The SHA-256 values in the table are copied from the manifest. A fresh end-to-end checksum run remains the job of the existing asset verifier/workflow; this document does not claim to have independently recomputed those digests.

## Files inspected

- `assets/stickman/characters/fact-shock-mascot-v1/asset-manifest.json`
- All 14 PNG sprites listed above
- `assets/stickman/characters/fact-shock-mascot-v1/Gemini_Generated_Image_sj7em7sj7em7sj7e.jpeg`
- `assets/stickman/characters/fact-shock-mascot-v1/reference.webp`
- `assets/stickman/characters/fact-shock-mascot-v1/file_00000000f5dc8243a312ba51ec952662.png`
- `scripts/stickman/assets/sprite_atlas.py`
- `scripts/stickman/sprite_rig.py`
- `experiments/remotion-walk-cycle/src/WalkCycle.tsx`
