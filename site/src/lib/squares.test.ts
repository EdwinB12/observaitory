import assert from "node:assert/strict";
import { test } from "node:test";
import { nextSquare } from "./squares.ts";

// Rows of ten. Row 0: 1, 2, 8. Row 1: none. Row 2: 20, 27. Row 3: 35.
const squares = [1, 2, 8, 20, 27, 35];
const go = (from: number, key: string) => nextSquare(squares, from, key, 10);

test("left and right go to the next coloured square, across rows", () => {
  assert.equal(go(2, "ArrowRight"), 8);
  assert.equal(go(8, "ArrowRight"), 20);
  assert.equal(go(20, "ArrowLeft"), 8);
});

test("up and down skip empty rows and keep to the nearest column", () => {
  assert.equal(go(2, "ArrowDown"), 20);
  assert.equal(go(8, "ArrowDown"), 27);
  assert.equal(go(35, "ArrowUp"), 27);
  assert.equal(go(27, "ArrowUp"), 8);
});

test("a key stays put at the edges", () => {
  for (const key of ["ArrowLeft", "ArrowUp"]) assert.equal(go(1, key), 1);
  for (const key of ["ArrowRight", "ArrowDown"]) assert.equal(go(35, key), 35);
});

test("Home and End go to the first and last squares; other keys do nothing", () => {
  assert.equal(go(20, "Home"), 1);
  assert.equal(go(20, "End"), 35);
  assert.equal(go(20, "Enter"), null);
  assert.equal(go(20, "a"), null);
});
