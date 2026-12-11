import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { execFileSync } from "node:child_process";

const page = readFileSync(new URL("./turnaround.html", import.meta.url), "utf8");
const workflow = readFileSync(new URL("../../.github/workflows/stage1-animation-source-verification.yml", import.meta.url), "utf8");
const engineWeb = new URL("../../animation_engine/source3/engine/web/", import.meta.url);
const upstreamNotice = new URL("../../animation_engine/source3/THIRD_PARTY_LICENSE_claude-animated-shorts.txt", import.meta.url);

test("turnaround page signals readiness to the Playwright renderer", () => {
  assert.match(page, /window\.ready\s*=\s*true/);
});

test("workflow stages the turnaround page beside the engine modules", () => {
  assert.match(workflow, /cp\s+.*tests\/animation-stage1\/turnaround\.html.*web\/turnaround\.html/);
});

test("turnaround imports resolve beside the generated toon modules", () => {
  assert.match(page, /from\s+["']\.\/toon\.js["']/);
  assert.match(page, /from\s+["']\.\/castdefs\.js["']/);
});

test("workflow persists the four-view engine in the maintained source tree", () => {
  assert.match(workflow, /animation_engine\/source3\/engine/);
  assert.match(workflow, /git add animation_engine\/source3/);
  assert.match(workflow, /git commit/);
});

test("maintained engine is loaded directly on later workflow runs", () => {
  assert.match(workflow, /MAINTAINED_ENGINE=.*animation_engine\/source3\/engine/);
  assert.match(workflow, /if \[ -d "\$MAINTAINED_ENGINE\/web" \]/);
  assert.match(workflow, /ENGINE="\$MAINTAINED_ENGINE"/);
});

test("maintained Source 3 third-party license notice is preserved", () => {
  assert.ok(existsSync(upstreamNotice), "upstream third-party notice must be kept beside the maintained source");
  assert.ok(readFileSync(upstreamNotice, "utf8").trim().length > 0, "upstream notice must not be empty");
});

test("maintained cast source exports three-quarter and back drawing functions", () => {
  const castPath = new URL("cast.js", engineWeb);
  assert.ok(existsSync(castPath), "maintained cast.js must exist");
  const cast = readFileSync(castPath, "utf8");
  assert.match(cast, /export const bodyThreeQuarterX\s*=/);
  assert.match(cast, /export const bodyBackX\s*=/);
});

test("maintained main source dispatches all four character views", () => {
  const mainPath = new URL("main.js", engineWeb);
  assert.ok(existsSync(mainPath), "maintained main.js must exist");
  const main = readFileSync(mainPath, "utf8");
  for (const view of ["front", "threeQuarter", "side", "back"]) {
    assert.match(main, new RegExp(view + "\\s*:"));
  }
});

test("visual proof creates a 42-second video by looping the rendered one-second clip", () => {
  assert.match(workflow, /-stream_loop\s+-1\s+-i\s+\/tmp\/stage1-animation-proof\.mp4/);
  assert.match(workflow, /41\.9\s*<=\s*float\(p\["format"\]\["duration"\]\)\s*<=\s*42\.1/);
});

test("visual proof does not run a synthetic audio milestone", () => {
  assert.doesNotMatch(workflow, /Generate and verify a full-length audio pipeline proof/);
  assert.doesNotMatch(workflow, /sine=frequency=220/);
  assert.doesNotMatch(workflow, /stage1-audio-animation-proof/);
});

test("turn-and-walk fixture renders a timed sequence with changing view and gait phases", () => {
  const motionPath = new URL("../../animation_engine/source3/engine/web/turn-walk.js", import.meta.url);
  const pagePath = new URL("./turn-walk.html", import.meta.url);
  assert.ok(existsSync(motionPath), "maintained turn-walk module must exist");
  assert.ok(existsSync(pagePath), "browser turn-and-walk proof page must exist");
  const motion = readFileSync(motionPath, "utf8");
  const motionPage = readFileSync(pagePath, "utf8");
  assert.match(motion, /export function getTurnWalkState/);
  assert.match(motion, /phase/);
  assert.match(motion, /view/);
  assert.match(motionPage, /bodySideX/);
  assert.match(motionPage, /bodyThreeQuarterX/);
  assert.match(motionPage, /bodyBackX/);
  assert.match(motionPage, /window\.renderMotionFrame/);
});

test("workflow captures and validates genuine turn-and-walk frames", () => {
  assert.match(workflow, /turn-walk\.html/);
  assert.match(workflow, /turn-walk\.js/);
  assert.match(workflow, /turn-walk-proof/);
  assert.match(workflow, /turn-walk-metrics\.json/);
});

test("Playwright renderer supports motion mode without JavaScript syntax errors", () => {
  const rendererPath = new URL("../../animation_engine/source3/engine/render.mjs", import.meta.url);
  assert.doesNotThrow(() => execFileSync(process.execPath, ["--check", rendererPath.pathname]));
});

test("turn transitions use a single opaque authored view with a horizontal turn squeeze", () => {
  const motionPath = new URL("../../animation_engine/source3/engine/web/turn-walk.js", import.meta.url);
  const pagePath = new URL("./turn-walk.html", import.meta.url);
  const motion = readFileSync(motionPath, "utf8");
  const motionPage = readFileSync(pagePath, "utf8");
  assert.match(motion, /turnScale/);
  assert.match(motion, /blend:\s*0/);
  assert.match(motionPage, /turnScale/);
  assert.doesNotMatch(motionPage, /drawView\(state\.view,state,1-state\.blend\)/);
  assert.doesNotMatch(motionPage, /drawView\(state\.nextView,state,state\.blend\)/);
});
