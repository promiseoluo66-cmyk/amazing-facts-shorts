# Stage 4.7 — Sprite asset delivery

**Status: COMPLETE — all acceptance gates passed.**  
**Branch:** `docs/stickman-completion-roadmap`  
**Asset set:** `fact-shock-mascot-v1`  
**Completed:** 10 December 2026

## Delivered assets

The existing committed Gemini atlas was split into its 14 existing body parts. No replacement character artwork was generated.

- Source: `Gemini_Generated_Image_sj7em7sj7em7sj7e.jpeg`
- Source dimensions: 1247 × 832
- Source SHA-256: `c8925f2be4f48f5f820181b0c5b1ad83a635b4c7604c53cf9f6ee4bcf4a64602`
- Original source Git blob SHA remained unchanged: `32cbab3fa56d28167914d323cc774fa37e037f0e`
- Crop map: existing 14 rectangles in `scripts/stickman/assets/sprite_atlas.py`, scaled from its 1536 × 1024 reference dimensions to the committed source dimensions.
- Background removal: edge-connected near-white pixels only. White character details remain opaque.

The 14 transparent RGBA PNGs are committed in:
`assets/stickman/characters/fact-shock-mascot-v1/`

The directory also contains `asset-manifest.json` and `stage47-sprite-assets.zip`.

## ZIP verification

- ZIP: `stage47-sprite-assets.zip`
- Size: 357,490 bytes
- Entries: exactly 15 — 14 PNGs plus `asset-manifest.json`
- ZIP SHA-256: `a83071745d5697ba0d817da4ff4f1fac5c09560727c12290d42fdb83ed640494`
- ZIP integrity: passed CRC check; all 14 embedded images reopened as RGBA PNGs.

## Verification evidence

- 14/14 sprites created and decoded as RGBA PNGs.
- 14/14 sprites contain transparent pixels.
- 45,943 opaque near-white pixels were preserved across the sprite set.
- Manifest records each sprite's dimensions, byte size, alpha information and SHA-256.
- All 14 PNGs were fetched back from GitHub after commit. Their independently recalculated SHA-256 values and byte counts matched the manifest 14/14.
- The original atlas Git blob SHA is unchanged.

## GitHub and CI evidence

- Asset commit: `81b317dca15d265ba73e007ebd8bebdf5df38678`
- Stage 4.7 build workflow: [run 48528472455](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48528472455) — SUCCESS. The workflow ran the sprite regression suite, extracted all 14 parts, verified the PNGs and ZIP, then committed the generated files.
- Repository validation workflow: [run 48528472550](https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48528472550) — SUCCESS.

## Acceptance checklist

- [x] Use the existing Gemini atlas already stored in GitHub.
- [x] Extract the 14 existing body parts using the existing crop map, scaled to the actual source dimensions.
- [x] Remove the white background while preserving white character details.
- [x] Verify PNG format, dimensions, transparency, file sizes and SHA-256 values.
- [x] Refresh the asset manifest with actual source and sprite metadata.
- [x] Create and verify the ZIP with exactly 14 PNGs and the manifest.
- [x] Commit all 14 PNGs, the manifest and ZIP to the requested branch and folder.
- [x] Fetch all 14 committed PNGs from GitHub and independently match their checksums to the manifest.
- [x] Run the Stage 4.7 build/test workflow and repository validation workflow successfully.
- [x] Reconcile the task ledger and this report.

**Stage 4.7 is complete.** No changes were made to `main`, and no merge, deployment, release or paid service was used.
