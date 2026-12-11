# Source 3 dependency and licence review

Status: **PARTIAL — production approval blocked**

## Project permission

The user confirmed that the Source 3 supplier is its author and explicitly permitted use and adaptation for this project. The upstream archive is retained unchanged and its SHA-256 is checked by the Stage 1 workflow.

## Runtime dependencies

| Component | Pinned version | Purpose | Licence review |
|---|---:|---|---|
| Node.js | 22 (CI runtime) | JavaScript runtime | Runtime distribution terms not separately assessed |
| Playwright | 1.65.2 | Chromium automation and frame capture | Upstream package licence metadata must be retained |
| Three.js | 0.160.0 | WebGL scene rendering | MIT; preserve upstream notice |
| Python | 3.12 (CI runtime) | Audio and QA scripts | Runtime distribution terms not separately assessed |
| NumPy | 2.2.6 | Audio DSP arrays | BSD-style; retain upstream notice |
| SciPy | 1.15.3 | Audio DSP filters | BSD-style; retain upstream notice |
| FFmpeg | Ubuntu runner package | MP4/AAC encoding and media QA | Build configuration varies; record exact version and codec/licence configuration in CI |

## Scope and unresolved items

- Source-author permission covers the supplied Source 3 work, not unrelated third-party packages or media.
- Preserve the upstream Source 3 third-party notice file and every licence file shipped with the source archive.
- These manifests pin direct runtime dependencies. They do not yet lock transitive npm dependencies or provide a hash-locked Python requirements set.
- CI must emit installed dependency versions and FFmpeg build configuration as evidence before production approval.
- Audit bundled fonts, images, sound samples and copied assets separately. The procedural audio code describes its synthesis as original, but that does not replace checking every bundled asset.
- No paid dependency or service is required by these manifests.

## Acceptance decision

**Not production-approved.** Transitive dependency locking, complete asset provenance, notice retention and a reproducible software bill of materials remain required.
