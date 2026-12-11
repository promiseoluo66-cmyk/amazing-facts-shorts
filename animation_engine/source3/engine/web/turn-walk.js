// Deterministic 2D turn-and-walk timeline for view-aware character drawings.
// This is a 2D multi-view turn (cross-faded authored views), not a 3D mesh rotation.
const VIEWS = ["front", "threeQuarterRight", "sideRight", "back", "sideLeft", "threeQuarterLeft"];
export function getTurnWalkState(progress) {
  if (!Number.isFinite(progress)) throw new TypeError("progress must be a finite number");
  const t = ((progress % 1) + 1) % 1;
  const scaled = t * VIEWS.length;
  const index = Math.floor(scaled) % VIEWS.length;
  const blendRaw = scaled - Math.floor(scaled);
  const blend = blendRaw * blendRaw * (3 - 2 * blendRaw);
  return {
    view: VIEWS[index],
    nextView: VIEWS[(index + 1) % VIEWS.length],
    blend,
    phase: (t * 4) % 1,
    bob: Math.sin(t * Math.PI * 8) * 4,
    progress: t,
  };
}
