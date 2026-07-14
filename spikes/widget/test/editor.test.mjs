import assert from "node:assert/strict";
import test from "node:test";

import { dropToModelPosition, parseDragPayload } from "../static/editor.js";

test("parses the exact fragment drag payload", () => {
  assert.deepEqual(parseDragPayload('{"fragment_id":"glucose"}'), { fragment_id: "glucose" });
});

test("converts viewport drop coordinates through canvas, pan, and zoom", () => {
  assert.deepEqual(
    dropToModelPosition(270, 190, { left: 20, top: 40 }, { x: 50, y: -10 }, 2),
    { x: 100, y: 80 },
  );
});

test("rejects malformed drag payloads", () => {
  for (const payload of ["", "null", "[]", "{}", '{"fragment_id":""}', '{"fragment_id":"glucose","extra":1}']) {
    assert.throws(() => parseDragPayload(payload));
  }
});

test("rejects invalid coordinate inputs", () => {
  assert.throws(() => dropToModelPosition(1, 2, { left: 0, top: 0 }, { x: 0, y: 0 }, 0));
});
