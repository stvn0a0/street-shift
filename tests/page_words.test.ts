import assert from "node:assert/strict";
import { test } from "node:test";
import { moved, reason, survey, verdict } from "../web/page/words.ts";

test("movement reads as a sentence", () => {
  assert.equal(moved(4.23, 0.78), "4.2 m south, give or take 0.8");
  assert.equal(moved(-1.5, 0.6), "1.5 m north, give or take 0.6");
});

test("a bar that includes zero says so", () => {
  assert.equal(moved(0.3, 0.7), "0.3 m south, give or take 0.7, so it may not have moved");
  assert.equal(moved(-0.02, 0.7), "0.0 m, give or take 0.7, so it may not have moved");
});

test("east and west", () => {
  assert.equal(moved(2.0, 0.5, "east-west"), "2.0 m east, give or take 0.5");
  assert.equal(moved(-2.0, 0.5, "east-west"), "2.0 m west, give or take 0.5");
});

test("the known movement has no bar", () => {
  assert.equal(survey(4.2), "4.2 m south");
  assert.equal(survey(-0.7), "0.7 m north");
  assert.equal(survey(0), "0.0 m");
});

test("reasons name only what was measured", () => {
  assert.equal(reason("alike"), "Cannot tell: two positions match almost equally well");
  assert.equal(reason("neighbors"), "Cannot tell: the ground right around it gives different answers");
  assert.equal(reason("blank"), "Cannot tell: there is too little to see here");
  assert.equal(reason("far"), "Cannot tell: the best match is farther away than the tool can follow");
  assert.equal(reason("unsure"), "Cannot tell: the tool isn't confident here");
  assert.equal(reason("outside"), "Not measured here");
});

test("inside or outside", () => {
  assert.equal(verdict(true), "inside the error bar");
  assert.equal(verdict(false), "outside the error bar");
});
