# Remotion walk-cycle experiment

This is an isolated test only. It does not replace or connect to the production renderer.

- Existing Stage 4.7 Fact Shock mascot; no new character art.
- Existing sprite PNGs are reused directly; no duplicate asset copies.
- Portrait 1080x1920, 30 FPS, 240 frames (8 seconds).
- Repeating 0.8-second walk cycle with alternating arms and legs, knee motion, body bounce and scrolling ground.
- Joint anchors follow the current sprite manifest and the existing Python rig conventions.
- The torso image already includes hoodie sleeves, so forearms start at cuff anchors. Upper-arm crops are not drawn on top of the existing sleeves.

Run from this directory with npm install, npm run check, and npm run render.

A successful build is not visual acceptance. The rendered MP4 must be inspected for connected wrists, elbows, knees, ankles and feet, smooth motion and foot contact before considering production adoption.
