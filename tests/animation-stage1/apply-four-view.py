#!/usr/bin/env python3
"""Apply the reviewed four-view extension to the unpacked Source 3 test copy."""
from pathlib import Path

root = Path(__file__).resolve().parents[2] / "cartoon-audio-short" / "kit" / "engine" / "web"
cast = root / "cast.js"
main = root / "main.js"
if not cast.is_file() or not main.is_file():
    raise SystemExit(f"Source 3 engine not found under {root}")

src = cast.read_text()
marker = "// ---------------- props / fx ----------------"
if "export const bodyThreeQuarterX" not in src:
    if marker not in src:
        raise SystemExit("Could not find cast.js insertion point")
    addition = r'''
// ---------------- additional turnaround views ----------------
/**
 * Three-quarter view: reuse the canonical front construction and apply a mild
 * perspective compression around the character centre. All outfit, face,
 * expression and prop details therefore remain driven by the same character
 * definition rather than a second, drifting drawing.
 */
export const bodyThreeQuarterX = (p, o, opts = {}) => {
  const g = p.g;
  g.save();
  g.translate(300, 0);
  g.scale(0.82, 1);
  g.translate(-300, 0);
  bodyFrontX(p, o, { ...opts, facing: opts.facing ?? 0.35 });
  g.restore();
};

/**
 * Back view: reuse the same body/outfit proportions, then replace the facial
 * area with the rear head silhouette and the character's existing headwear.
 * This is deliberately a rear-facing turnaround pose, not a rotated bitmap.
 */
export const bodyBackX = (p, o, opts = {}) => {
  const seed = opts.seed ?? 1;
  const Bd = BUILD[o.build ?? "adult"];
  const H = headBlob(seed, Bd.a, 0);
  const HH = 2 * H.b;
  const sole = 975;
  const mode = opts.mode ?? "stand";
  const bob = opts.bob ?? 0;
  const torsoBot = mode === "sit" ? sole - 0.22 * HH : sole - Bd.legs * HH + bob;
  const chin = torsoBot - Bd.torso * HH;
  const hc = chin - H.b;
  bodyFrontX(p, o, { ...opts, expr: "neutral", look: 0, facing: 0 });
  // Hide eyes, brows, nose and mouth with the back of the head.
  p.ell(300, hc, H.a * 0.96, H.b * 0.96, o.skin ?? SKIN, 4.2 * (2 * H.a / 100));
  // Rear surface of the pagri/hair keeps the same palette as the front view.
  if (o.pagri) {
    p.ell(300, hc - H.b * 0.62, H.a * 1.02, H.b * 0.43, o.pagri, 4.0 * (2 * H.a / 100));
    p.arc(300, hc - H.b * 0.56, H.a * 0.94, H.b * 0.34, 18, 162, 2.8 * (2 * H.a / 100), "#f4ead8");
  } else if (o.hair || o.hairCol) {
    p.ell(300, hc - H.b * 0.55, H.a * 0.98, H.b * 0.48, o.hair ?? o.hairCol, 3.8 * (2 * H.a / 100));
  }
};
'''
    cast.write_text(src.replace(marker, addition + "\n" + marker))
src = main.read_text()
old = '''const drawFn = {
  front: (p, a) => T.bodyFrontX(p, a.outfit, a.opts),
  side: (p, a) => T.bodySideX(p, a.outfit, a.opts),
};'''
new = '''const drawFn = {
  front: (p, a) => T.bodyFrontX(p, a.outfit, a.opts),
  threeQuarter: (p, a) => T.bodyThreeQuarterX(p, a.outfit, a.opts),
  side: (p, a) => T.bodySideX(p, a.outfit, a.opts),
  back: (p, a) => T.bodyBackX(p, a.outfit, a.opts),
};'''
if old in src:
    main.write_text(src.replace(old, new))
elif "threeQuarter: (p, a)" not in src or "back: (p, a)" not in src:
    raise SystemExit("Could not safely locate main.js view dispatch")
print("Applied four-view extensions: front, three-quarter, side, back")
