import assert from "node:assert/strict";
import { test } from "node:test";
import { onGrid } from "../web/page/map.ts";

test("arrow keys stay on the grid at both edges, and find the way back", () => {
  for (const [first, size] of [[150, 2668], [150, 2428], [160, 2668], [41, 200]]) {
    const step = 16, press = (at: number, way: number) => onGrid(at + way * step, first, step, size);
    for (const way of [-1, 1]) {
      let at = first;
      for (let i = 0; i < 200; i++) at = press(at, way);
      assert.ok(Number.isInteger((at - first) / step), `${first} of ${size}: on the grid at the edge`);
      assert.ok(at >= step && at <= size - step && press(at, way) === at, `${first} of ${size}: ${at} is the last one inside`);
      assert.ok(at < 2 * step || at > size - 2 * step, `${first} of ${size}: ${at} reaches the edge`);
      while (at !== first && Math.abs(at - first) < size) at = press(at, -way);
      assert.equal(at, first);
    }
  }
});

test("away from the edges an arrow key moves one square", () => {
  assert.equal(onGrid(150 + 16, 150, 16, 2668), 166);
  assert.equal(onGrid(150 - 16, 150, 16, 2668), 134);
});
