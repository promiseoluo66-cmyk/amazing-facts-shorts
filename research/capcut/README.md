# CapCut Research for Amazing Facts Shorts

## Goal

Study CapCut's observable editing features and recoverable Android implementation details, then build an independently implemented editing API that can be called by this repository's YouTube video pipeline.

This is a feature-research and interoperability project. Do not copy CapCut source code, proprietary assets, credentials, or private services. Do not bypass DRM, licensing, account controls, or security protections. Reimplement desired behaviour using our own code and properly licensed assets.

## Existing pipeline baseline

The current renderer is `scripts/render.py` and uses FFmpeg. Its current settings include:

- 1080 x 1920 vertical video
- 30 frames per second
- narration-aligned scene timing
- shots capped at about 3.4 seconds
- slow zoom movement
- word-group captions with highlighted key words
- generated whoosh/boom effects and background music

The production workflow is `.github/workflows/make-video.yml`. Keep it unchanged while research is underway. Any replacement or enhancement must be tested separately before integration.

## Investigation tools

1. **REA** — coordinates static Android package analysis and evidence-backed code/reference tracing.
2. **JADX headless** — decompiles DEX bytecode into Java-like output. REA's Android provider needs a full JDK 17+ and the pinned JADX headless MCP JAR; verify the SHA-256 before use.
3. **Apktool** — independently decodes Android manifest/resources and string tables. Use a verified, supported version.
4. **Ghidra** — inspect native Android shared libraries (`.so`) only when the APK/JNI inventory shows they contain features we need to understand.
5. **Frida / ADB** — optional later runtime observation. This is not part of the first static pass; it requires a connected Android device or emulator and extra setup.
6. **FFmpeg / ffprobe** — build and benchmark our independent renderer and validate exported video properties.

## Staged plan

### Stage 1 — Obtain and identify the target build
- Obtain a CapCut APK that the project owner is permitted to analyse.
- Record package name, version, APK size, SHA-256, signing-certificate facts, and whether the installation is split across multiple APKs.
- Keep the APK private and out of Git history. Choose a secure file-transfer method after its size is known.

### Stage 2 — Static Android inspection
- Run REA package/manifest inspection.
- Decode resources with Apktool.
- Decompile DEX with JADX through REA.
- Inventory classes, methods, permissions, native libraries, and JNI bindings.
- Preserve evidence, artifact hashes, tool versions, coverage notes, and analysis limitations.

### Stage 3 — Targeted deep analysis
- Search for implementation areas related to editing timelines, clip transforms, keyframes, transitions, text, captions, audio mixing, export/encoding, and effects.
- Use Ghidra on selected native libraries only where static JNI evidence points to relevant code.
- Use sample edits/exports as black-box references. Defer Frida unless static evidence and ordinary app observation are insufficient.

### Stage 4 — Independent editing API
Design our own API around the features that matter to the Shorts pipeline, rather than depending on CapCut's private backend. Candidate modules:
- timeline, trim, split, and scene arrangement
- crop, scale, pan, zoom, and keyframe animation
- transitions and visual effects
- captions, text animation, and overlays
- music, sound effects, mixing, fades, and ducking
- export profiles, quality checks, and render reports

### Stage 5 — Safe integration and benchmarks
- Build the new renderer/API beside the existing FFmpeg renderer.
- Compare matched sample videos for visual quality, audio quality, file size, render time, and output correctness.
- Test the desired 1080p/60 fps profile on real jobs before switching the production workflow.
- Keep the existing renderer available as rollback until the replacement passes tests.

## First required input

A suitable CapCut APK or a secure download location for that exact APK build. Do not upload it to the public repository. Do not store APK binaries in Git until size, privacy, and repository-limit checks have been completed.

## Completion standard

A claim about a CapCut feature must be labelled as one of:
- **Observed** — confirmed by repeatable app behaviour or a sample export.
- **Recovered statically** — supported by APK/DEX/resource/native evidence.
- **Inferred** — plausible but not confirmed.
- **Unknown / unavailable** — blocked by missing code, obfuscation, runtime-only behaviour, or incomplete evidence.

The independent API is complete only when its outputs pass repeatable visual, audio, technical, and performance tests in the YouTube pipeline.
