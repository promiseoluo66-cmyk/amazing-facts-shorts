# Stage 4.7 task ledger — transparent mascot sprites

**Current state:** COMPLETE  
**Branch:** `docs/stickman-completion-roadmap`  
**Asset commit:** `81b317dca15d265ba73e007ebd8bebdf5df38678`

| ID | Task | Status | Evidence |
|---|---|---|---|
| 4.7-01 | Locate and verify the existing Gemini atlas in GitHub | DONE | Source is 1247 × 832; original Git blob SHA `32cbab3fa56d28167914d323cc774fa37e037f0e` remained unchanged. |
| 4.7-02 | Split the atlas into its 14 existing body parts | DONE | Existing 14-part crop map reused and scaled from 1536 × 1024 reference dimensions. |
| 4.7-03 | Remove background and preserve white character details | DONE | 14/14 transparent RGBA PNGs; 45,943 opaque near-white pixels preserved. |
| 4.7-04 | Refresh and validate asset manifest | DONE | Dimensions, byte sizes, alpha data and SHA-256 recorded for all 14 sprites. |
| 4.7-05 | Create the Stage 4.7 ZIP | DONE | `stage47-sprite-assets.zip`; 357,490 bytes; exactly 14 PNGs + manifest; CRC check passed. |
| 4.7-06 | Commit PNGs, manifest and ZIP to canonical GitHub folder | DONE | Commit `81b317dca15d265ba73e007ebd8bebdf5df38678`. |
| 4.7-07 | Fetch GitHub-hosted PNGs and independently verify checksums | DONE | 14/14 downloaded files matched manifest SHA-256 values and byte counts. |
| 4.7-08 | Run tests/CI and reconcile final documentation | DONE | Stage 4.7 workflow run 48528472455 SUCCESS; repository validation run 48528472550 SUCCESS; this ledger and delivery report updated. |

## Final artifact locations

- Asset directory: `assets/stickman/characters/fact-shock-mascot-v1/`
- ZIP: `assets/stickman/characters/fact-shock-mascot-v1/stage47-sprite-assets.zip`
- Manifest: `assets/stickman/characters/fact-shock-mascot-v1/asset-manifest.json`
- Delivery report: `docs/stickman-stage-4.7-sprite-assets.md`

## ZIP checksum

`a83071745d5697ba0d817da4ff4f1fac5c09560727c12290d42fdb83ed640494`

## Guardrails

- Work was limited to `docs/stickman-completion-roadmap`.
- `main` was not updated.
- No paid service, billing, subscription or paid API was used.
- No merge, deployment, release or external message was performed.

**Stage 4.7 acceptance: COMPLETE.**
