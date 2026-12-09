# Stage 4.6 — Master character design contract

Date: 2026-12-09
Status: Complete — owner-approved reference generated, stored and verified
Branch: `docs/stickman-completion-roadmap`

## Intent

Define one reusable master character reference for Amazing Facts Shorts so later sprite and clothing assets can preserve the same recognizable character identity.

## Existing architecture

- `scripts/stickman/assets/pollinations_client.py` remains the sole Pollinations image HTTP client. It owns credentials, timeouts, pacing, bounded retries, redirect rejection and safe HTTP errors.
- The existing Engine V2 renderer remains authoritative. Stage 4.6 adds no renderer and does not modify production scene/render workflows.
- Stage 4.7 generates separate transparent body-part sprites for the existing rig; Stage 4.8 generates clothing/accessory assets. Stage 4.6 supplies the visual reference only.

## Owner-approved master character identity

Character ID: `fact-shock-mascot-v1`.

The approved visual direction is one polished 2D cartoon stickman:
- large white round head with expressive eyes, eyebrows and mouth;
- backward cobalt-blue cap;
- cobalt-blue hoodie;
- thin articulated black stick arms and legs;
- white gloves;
- blue-and-white sneakers;
- friendly, curious, energetic expression and a recognizable repeatable silhouette.

The approved concept illustration also contains an educational setting, signage, books and a book prop. Those scene elements are not part of the character's body identity and must not be copied into the body-part sprites. The canonical prompt keeps future single-character references free of scene props and extra characters.

## Approaches considered

1. **Keep the existing explicit adapter and owner-approved reference (selected):** the deterministic prompt remains in code and `generate_master_character_design(client)` continues to require an injected existing client. The actual preview was generated with ChatGPT ImageGen only after the owner explicitly approved that as the alternative to Pollinations in this session.
2. Add a second image client or parallel rendering path: rejected because it duplicates the existing client/renderer and weakens credential/rate-limit safeguards.
3. Make the renderer itself draw the master reference: rejected because it conflates asset generation with Engine V2 rendering and makes later sprite work harder.

## Scope and acceptance

- Keep the stable identity `fact-shock-mascot-v1` and deterministic prompt.
- Prompt must preserve the owner-approved head, cap, hoodie, stick limbs, gloves and sneakers.
- Keep `generate_master_character_design(client)` as an opt-in adapter that calls the existing client's `generate_image` exactly once and returns its response unchanged.
- Importing the module or building the prompt must never read credentials or make a network request.
- Store the owner-approved visual reference at `assets/stickman/characters/fact-shock-mascot-v1/reference.webp`; test its format, dimensions, size, checksum and stable identity path.
- The stored image is a flat visual reference, not separated transparent sprites or a skeletal rig. Body-part extraction, alpha validation and rig construction remain later stages.
- Do not integrate the adapter into production workflows.

## Verification

- RED asset check: Make Video validation Run #570 — expected missing-reference failure.
- RED prompt contract: Run #572 — five expected missing-design-phrase failures; Run #573 — one expected phrase-alignment failure.
- GREEN Make Video validation Run #574: 275 unittest tests passed; syntax, dependencies and FFmpeg/font setup passed; production jobs skipped.
- GREEN Stickman unit tests Run #157: 275 pytest tests passed and `python -m compileall -q scripts/stickman` passed.

## Explicit safety gates

No Pollinations request, key access, balance lookup or Pollinations credit spend was made. The owner explicitly authorized ChatGPT ImageGen as the one-time alternative. Stage 4.2 remains `owner_action_required` until the private Pollinations secret is independently configured/confirmed; this does not block the completed Stage 4.6 alternative-reference deliverable.

No production dispatch, schedule change, Telegram message, YouTube upload/publish, merge, deployment or release was performed.
