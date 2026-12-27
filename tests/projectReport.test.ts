// The project report's written part: the reporter's lines sorted by their first word, no line dropped (the owner,
// 2026-12-27: "the highlight for each part is not clear"; ProjectReport.tsx reportGroups).
import { describe, expect, it } from "vitest";
import { reportGroups } from "../web/src/ProjectReport";

describe("reportGroups", () => {
  it("sorts every line into Waits for you, Open, Done, Notes and keeps all of them", () => {
    const text = ["- Done: s1 pushed (abc1234)", "- Open: plan X in build (dec:12)", "- Waits for you: answer q1", "- Waits for the owner: push", "- b4e325b (2026-12-27): pin key",
      "- Local checkout is behind", "", "Note: nothing else"].join("\n");
    const g = Object.fromEntries(reportGroups(text));
    expect(g["Waits for you"]).toEqual(["answer q1", "push"]);
    expect(g.Open).toEqual(["plan X in build (dec:12)"]);
    expect(g.Done).toEqual(["s1 pushed (abc1234)", "b4e325b (2026-12-27): pin key"]);
    expect(g.Notes).toEqual(["Local checkout is behind", "nothing else"]);
    expect(reportGroups(text).map(([k]) => k)).toEqual(["Waits for you", "Open", "Done", "Notes"]);
    expect(reportGroups("")).toEqual([]);
  });
});
