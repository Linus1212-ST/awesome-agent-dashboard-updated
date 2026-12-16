// Drafts and answers keep their lines (the owner, 2026-12-16: "check this answer preview text, it snap the markdown
// format and give me a block of text instead of a list of bullet points").
import { describe, expect, it, vi } from "vitest";
import { createElement } from "react";
import { renderToString } from "react-dom/server";

vi.mock("../web/src/firebase", () => ({ db: {}, auth: { currentUser: null } }));
const { Example } = await import("../web/src/Example");
const { keepLines } = await import("../web/src/richText");

const draft = (d: string) => renderToString(createElement(Example, { e: { type: "text", draft: d } as never, cwd: "" }));
// question a7fd0804a121489abcba (Walls), the draft as the session sent it
const WALLS = "1 No record is deleted or its text changed; area edits only from your approved list\n2 The hook never blocks or slows a prompt over 8 s; any failure adds nothing\n3 No bridge restart during a run, only on your word";

describe("a text draft keeps its lines", () => {
  it("shows bare numbered lines as a numbered list", () => {
    const h = draft(WALLS);
    expect(h).toContain("<ol");
    expect(h.match(/<li>/g)?.length).toBe(3);
  });
  it("shows dash lines as bullets after a line of text", () => {
    const h = draft("Keep these\n- a\n- b");
    expect(h).toContain("<ul>");
    expect(h.match(/<li>/g)?.length).toBe(2);
    expect(h).toContain("Keep these</p>");
  });
  it("shows pipe rows as a table, the --- row added", () => {
    const h = draft("Rows\n| a | b |\n| 1 | 2 |\nafter");
    expect(h).toContain("<table>");
    expect(h).toContain("<th>a</th>");
    expect(h).toContain("<td>2</td>");
    expect(h).not.toContain("<td>after");
  });
  it("keeps each plain line on its own line", () => {
    expect(draft("one\ntwo\nthree").match(/<br\/?>/g)?.length).toBe(2);
  });
  it("leaves code fences, one bare number and a full table as they are", () => {
    expect(keepLines("```\n1 a\n2 b\n```")).toBe("```\n1 a\n2 b\n```");
    expect(keepLines("2026 was a year")).toBe("2026 was a year");
    expect(keepLines("| a |\n|---|\n| 1 |")).toBe("| a |\n|---|\n| 1 |");
  });
});
