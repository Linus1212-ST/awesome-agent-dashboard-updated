import { describe, expect, it } from "vitest";
import { statusText, toHold } from "../web/src/Inbox";
import type { InboxItem } from "../web/src/data";

// the owner, 2026-12-13: "close the inbox message and the question along with it will be on hold"
const q = (id: string, more: Partial<InboxItem>) => ({ id, kind: "question", status: "open", title: id, ...more }) as InboxItem;
const review = { id: "r1", kind: "result", status: "closed", title: "s2 preview v5" } as InboxItem;
const items = [review, q("a", { reviewId: "r1" }), q("b", { reviewId: "r1", status: "delivered" }), q("c", { reviewId: "r1" }),
  q("d", { reviewId: "r1", withdrawn: { at: "t", reason: "x", by: "s" } }), q("e", {})];

describe("hold", () => {
  it("takes the open questions of the review, from the review or from one of them", () => {
    expect(toHold(review, items).map((x) => x.id)).toEqual(["a", "c"]);
    expect(toHold(items[1], items).map((x) => x.id)).toEqual(["a", "c"]);
  });
  it("says until which phase a question is held", () => {
    expect(statusText(q("x", { status: "held", held: { phase: "verify", at: "t", from: "r1" } }))).toBe("on hold until Verify");
  });
});
