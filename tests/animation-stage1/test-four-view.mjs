import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";

const page = readFileSync(new URL("./turnaround.html", import.meta.url), "utf8");
const workflow = readFileSync(new URL("../../.github/workflows/stage1-animation-source-verification.yml", import.meta.url), "utf8");

test("turnaround page signals readiness to the Playwright renderer", () => {
  assert.match(page, /window\.ready\s*=\s*true/);
});

test("workflow stages the turnaround page beside the engine modules", () => {
  assert.match(workflow, /cp\s+tests\/animation-stage1\/turnaround\.html\s+.*web\/turnaround\.html/);
});

test("turnaround imports resolve beside the generated toon modules", () => {
  assert.match(page, /from\s+["']\.\/toon\.js["']/);
  assert.match(page, /from\s+["']\.\/castdefs\.js["']/);
});

test("workflow persists the four-view engine in the maintained source tree", () => {
  assert.match(workflow, /animation_engine\/source3\/engine/);
  assert.match(workflow, /git add .*animation_engine\/source3\/engine/);
  assert.match(workflow, /git commit/);
});

test("maintained engine is loaded directly on later workflow runs", () => {
  assert.match(workflow, /if \[ -d .*animation_engine\/source3\/engine/);
  assert.match(workflow, /ENGINE=.*animation_engine\/source3\/engine/);
});
