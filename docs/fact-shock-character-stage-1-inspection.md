# Fact Shock Character — Stage 1 Asset Inspection

**Status: COMPLETE — asset inventory and visual inspection passed.**  
**Inspected ref:** `experiment/remotion-walk-cycle`  
**Asset set:** `fact-shock-mascot-v1`  
**Source atlas:** `Gemini_Generated_Image_sj7em7sj7em7sj7e.jpeg`

## Scope and method

Inspected the committed Stage 4.7 manifest, all 14 individual PNG files (including their rendered appearance), the source-atlas crop map, the existing Pillow rig, and its unit tests. No image generation, asset edits, animation edits, provider calls, or production changes were made.

## Source atlas

- Format: JPEG
- Dimensions: 1247 × 832
- SHA-256: `c8925f2be4f48f5f820181b0c5b1ad83a635b4c7604c53cf9f6ee4bcf4a64602`
- Crop map: `scripts/stickman/assets/sprite_atlas.py:SPRITE_RECTS`
- Crop coordinates originate from a 1536 × 1024 reference and are scaled to the committed atlas dimensions.

## Complete 14-sprite inventory

All listed files are RGBA PNGs with both fully transparent and fully opaque pixels. Dimensions and byte counts below match the committed manifest.

| Sprite | Dimensions | Bytes | Intended role |
|---|---:|---:|---|
| `head.png` | 293 × 296 | 88,663 | Head, cap, eyes, eyebrows and mouth |
| `torso.png` | 247 × 279 | 74,374 | Hoodie torso **and both complete blue sleeves** |
| `upper_arm_left.png` | 84 × 190 | 17,850 | Separate blue upper-arm/sleeve artwork; duplicates sleeve coverage already present in torso |
| `upper_arm_right.png` | 75 × 189 | 17,876 | Separate blue upper-arm/sleeve artwork; duplicates sleeve coverage already present in torso |
| `lower_arm_left.png` | 75 × 293 | 14,566 | Left dark forearm with blue cuff |
| `lower_arm_right.png` | 56 × 294 | 14,170 | Right dark forearm with blue cuff |
| `hand_left.png` | 128 × 149 | 19,139 | Open left glove |
| `hand_right.png` | 119 × 154 | 18,049 | Pointing/right glove |
| `upper_leg_left.png` | 78 × 239 | 13,690 | Left black trouser upper leg |
| `upper_leg_right.png` | 79 × 239 | 13,090 | Right black trouser upper leg |
| `lower_leg_left.png` | 56 × 227 | 9,893 | Left black lower leg |
| `lower_leg_right.png` | 60 × 226 | 9,948 | Right black lower leg |
| `foot_left.png` | 149 × 108 | 20,213 | Left blue-and-white sneaker |
| `foot_right.png` | 166 × 115 | 24,179 | Right blue-and-white sneaker |

## Visual inspection findings

1. The 14 pieces form one consistent clothed mascot: blue hoodie and cap, expressive face, black trousers, white gloves and blue/white sneakers.
2. The head is a single artwork with fixed open eyes and a smiling open mouth. Eye blinking and mouth shapes are not separate assets in this set.
3. The torso artwork already contains both full blue sleeves. The separate upper-arm PNGs are additional sleeve-shaped artwork, not missing body connectors.
4. The forearm PNGs are dark tapered segments ending in blue cuffs. The gloves are separate and have different silhouettes: one open palm and one pointing hand.
5. Left/right lower arms, legs and shoes are not identical mirrored crops. Preserve the intended side-specific assets; do not casually swap them.
6. White face, glove and shoe details are intentional opaque artwork. The manifest records 45,943 opaque near-white pixels preserved across the sprite set; do not remove white by global color-keying.
7. Each PNG has transparent pixels and opaque artwork. The manifest records alpha minimum 0 and maximum 255 for every sprite.

## Existing rig contract discovered

The current reference implementation is `scripts/stickman/sprite_rig.py`, not the Remotion prototype.

- The loader requires exactly the 14 expected names and verifies each file against manifest SHA-256, dimensions, PNG format and RGBA mode.
- The Python rig loads and verifies all 14 assets, but intentionally does **not** composite the two separate upper-arm PNGs. The torso's built-in sleeves are the visible upper-arm artwork.
- Forearms attach to the hoodie cuffs using normalized torso pivots: left `(0.09, 0.74)`, right `(0.90, 0.78)`.
- Hands attach using source-art pivots: left hand `(0.50, 0.90)`, right hand `(0.36, 0.90)`.
- Feet attach at ankle pivots: left foot `(0.78, 0.18)`, right foot `(0.22, 0.18)`.
- Upper/lower leg segments use a `(0.50, 0.06)` proximal pivot.
- Legs are drawn behind the torso; torso and head are drawn before forearms and hands.

## Important findings for the next stage

- Do not draw `upper_arm_left.png` or `upper_arm_right.png` over the torso unless a future redesign deliberately changes the sleeve artwork. Doing so duplicates the sleeves and creates visible seams/overlaps.
- Do not assume the forearm starts at the shoulder. It starts at the measured cuff point on the torso.
- Do not infer pivots from the PNG canvas center. Use the measured source-art pivots listed above.
- Do not claim the face can blink or lip-sync from the current 14 files. That requires separate eye/mouth assets or a later facial-animation system.
- The asset inventory is complete, but this stage does not prove the full assembled character is gap-free. That is Stage 2's stationary-composition acceptance test.

## Verification record

- [x] Located and read the Stage 4.7 manifest.
- [x] Inspected all 14 individual PNG images visually.
- [x] Confirmed the 14 exact filenames, dimensions and byte counts against the manifest.
- [x] Confirmed each manifest entry records SHA-256 and alpha metadata.
- [x] Read the original atlas crop map and scaling behavior.
- [x] Read the Python rig and the dedicated sprite-rig unit tests.
- [x] Identified sleeve duplication and the actual cuff/hand/foot attachment contract.
- [x] Recorded limitations of the current facial artwork.
- [x] No source assets or production files changed.

**Stage 1 is complete.** Proceed to Stage 2: assemble a still, correctly aligned full-body character using the existing Python rig's measured pivots. Do not begin another walk-cycle render until the stationary composition is visually accepted.
