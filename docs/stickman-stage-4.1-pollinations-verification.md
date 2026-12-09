# Stage 4.1 — Pollinations provider verification

**Status:** Complete (public provider contract verified; account-specific allowance remains account-owned; offline CI passed)  
**Checked:** 9 December 2026  
**Repository:** `promiseoluo66-cmyk/amazing-facts-shorts`  
**Scope:** Verify endpoint, authentication, current free/Seed assumptions and usage terms before adding an image client. This task is documentation/research only.

## Findings

### Endpoint and image API

- Current documented gateway: `https://gen.pollinations.ai` (the documentation also describes `https://enter.pollinations.ai/api` as the full gateway/legacy redirect surface).
- Image generation is documented as `GET /image/{prompt}`; the OpenAI-compatible image operation is `POST /v1/images/generations`. Image response format can depend on the selected model (JPEG, PNG or SVG).
- Model discovery is public and does not require a generation key: `GET /models`, `GET /image/models` and `GET /v1/models`. Use the live catalog for canonical model IDs, pricing, capabilities and Pollinations-enforced limits. Do not freeze a copied model list or price in code.
- The current docs do **not** list `nologo=true` as a supported image-generation parameter. Treat it as unverified and do not send it until the exact selected model/endpoint documents it.

### Authentication and secrets

- Generation uses a server-side secret API key (prefix `sk_`) sent as `Authorization: Bearer <key>`. Store it only in a GitHub Secret/environment variable; never in source, logs, workflow output or artifacts.
- A `pk_` key is an app/OAuth client identifier, not a generation credential. Current documentation says requests authenticated directly with `pk_` return HTTP 401; BYOP/Pollinations Pay authorizes a user and issues a scoped, temporary `sk_`.
- The public model catalogue can be inspected without a key. A live generation request is not needed to verify the API surface.

### “Seed tier”, free allowance and budget

- The current official API and legal documentation describe account/key budgets, USD-denominated service balance, Quest/promotional grants and per-model pricing. They do not document a universal current plan called **Seed tier** or a fixed unlimited free image quota.
- Quest/promotional/free grants may be offered, but the Terms explicitly say they do not guarantee future credits or fixed grant amounts/timing. Current model pricing and limits are dynamic; account/key budget restrictions can apply.
- Therefore the repository must not promise that Pollinations image generation is $0 or that an old Seed-tier allowance still exists. Exact remaining credits, key budget, enabled models and account-specific limits require the account's authenticated dashboard/API. This audit did not access the user's account or balance.
- **Budget guard for later implementation:** stay disabled by default; use no generation call until the owner verifies the account has sufficient genuinely free/Quest balance for the chosen model and approves the first live request. Never enable auto-top-up or paid balance spending.

### Usage, privacy and licensing terms

- Official Terms of Service last updated **28 November 2026**. Requests consume the applicable account balance; model costs and availability can change. The service provides no availability SLA and outputs must be reviewed.
- The user retains rights to submitted Customer Data under the Terms, but generated-output rights/licences vary by model. Verify the selected model's upstream licence and commercial-use conditions before using assets in monetized Shorts; Pollinations' API access alone is not a blanket commercial licence.
- Externally hosted community models may send prompts/assets to third-party providers and their own retention/training/privacy terms apply. Avoid sending secrets, confidential material or sensitive personal data in prompts.
- Follow the Terms' acceptable-use, IP, privacy and safety restrictions. No generated asset is approved for upload/publication merely because the API returned it.

## Decision for Stage 4.2+

Proceed with a provider-neutral asset client, but keep Pollinations generation **disabled by default** until the owner checks the actual account's free/Quest balance, verifies the selected model's current cost and licence, and explicitly approves a controlled live request. The adapter must read current model metadata rather than assume a legacy Seed allowance or undocumented `nologo` parameter.

Offline verification: Make video validation Run #542 passed 219 tests in 6.414 seconds, compileall and the real FFmpeg MP4 render/QC integration. Evidence: https://github.com/promiseoluo66-cmyk/amazing-facts-shorts/actions/runs/48241796919 on commit `15f8036ce7110e6f4e3e824e5f3e2b87c1a690a6`.

No API key was created or inspected. No image-generation request, credit spend, external account change or production workflow was performed.

## Official sources

- API docs and current endpoints/auth/model catalog: https://gen.pollinations.ai/docs
- API gateway / current account-key and balance model: https://gen.pollinations.ai
- Current model pricing estimates in the official UI: https://pollinations.ai/play
- Terms of Service (last updated 2026-11-28): https://github.com/pollinations/pollinations/blob/main/pollinations.ai/public/legal/TERMS_OF_SERVICE.md
- Current account/key dashboard: https://enter.pollinations.ai/keys (account-specific balance/budget is not publicly observable)
