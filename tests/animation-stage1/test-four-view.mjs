import { test } from "node:test";
import assert from "node:assert/strict";
import * as T from "../web/toon.js";
import * as C from "../web/castdefs.js";

test("MANJHI_Y exposes four callable turnaround views", () => {
  for (const name of ["bodyFrontX", "bodyThreeQuarterX", "bodySideX", "bodyBackX"]) {
    assert.equal(typeof T[name], "function", name);
  }
  assert.equal(C.MANJHI_Y.pagri, "#c9452f");
  assert.equal(C.MANJHI_Y.top, "#e9dfc7");
  assert.equal(C.MANJHI_Y.dhoti, "#f3eee2");
});
