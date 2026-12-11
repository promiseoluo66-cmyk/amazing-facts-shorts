# Remotion walk-cycle experiment

This is an isolated test only. It does not replace or connect to the production renderer.

- Existing Stage 4.7 Fact Shock mascot; no new character art.
- Existing sprite PNGs are reused directly; no duplicate asset copies.
- Portrait 1080x1920, 30 FPS, 240 frames (8 seconds).
- Repeating 0.8-second walk cycle with alternating arms and legs, knee motion, body bounce and scrolling ground.
- Cuff and hand pivots, plus limb endpoint direction, match the existing Python Pillow rig. SVG sprite rotations negate the Pillow angle because the two renderers use opposite visual rotation conventions.
- Both hoodie sleeves are already part of torso.png; upper_arm PNGs are not overlaid. Both legs are drawn behind the torso, with forearms and hands in front.

Run from this directory with npm install, npm run check, and npm run render.

A successful build is not visual acceptance. The rendered MP4 must be inspected for connected wrists, elbows, knees, ankles and feet, smooth motion and foot contact before considering production adoption.


The Remotion implementation is being validated against the existing Python rig; keep the SVG endpoint direction and normalized cuff anchors identical to `scripts/stickman/sprite_rig.py`.
