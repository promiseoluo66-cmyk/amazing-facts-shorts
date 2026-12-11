// Deterministic 2D turn-and-walk timeline using one opaque authored view per frame.
// The character narrows at each view change to suggest body rotation without ghosting.
const VIEWS = ["front", "threeQuarterRight", "sideRight", "back", "sideLeft", "threeQuarterLeft"];
export function getTurnWalkState(progress) {
  if (!Number.isFinite(progress)) throw new TypeError("progress must be a finite number");
  const t = ((progress % 1) + 1) % 1;
  const scaled = t * VIEWS.length;
  const index = Math.floor(scaled) % VIEWS.length;
  const local = scaled - Math.floor(scaled);
  const turnScale = 1 - 0.42 * Math.sin(Math.PI * local);
  return {
    view: VIEWS[index],
    nextView: VIEWS[(index + 1) % VIEWS.length],
    blend: 0,
    turnScale,
    phase: (t * 4) % 1,
    bob: Math.sin(t * Math.PI * 8) * 4,
    progress: t,
  };
}
