// The Done section of a result card renders every markdown form (the owner, 2026-12-21, review 0f959f58: "fix the done
// section not display markdown preview correct (in this case is the table and I want all markdown style display
// correctly)"). The text below is that card's own work text (v5), as the session sent it: a table with no --- row right
// under a heading line, bullets right under heading lines, plain lines one after another.
import { describe, expect, it, vi } from "vitest";
import { createElement } from "react";
import { renderToString } from "react-dom/server";

vi.mock("../web/src/firebase", () => ({ db: {}, auth: { currentUser: null } }));
const { ResultWork } = await import("../web/src/Inbox");

const V5 = [
  'YOUR ORDER: "now start a round to complete the animation then report the performance to me"',
  "- The round ran to the end with your 5 picks. The animation is NOT complete.",
  "- Clip preview: clip4_marked.gif (cells named) and clip4.gif.",
  "",
  "PERFORMANCE",
  "| Measure | Chain h15 (whole picture) | Run 2 (S10, 1 try) | This round (S11, up to 3 tries) |",
  "| Cells built | 4 of 5 | 6 of 8 | 8 of 8 |",
  "| Sword kept | drawn with the body | 0 of 6 | 3 of 8 |",
  "",
  "EACH STAGE (units, draws, kept on try 1, kept in the end, minutes)",
  "- Body: 8, 9, 7, 8, 6.8.",
  "- **Sword**: 3 of 8, `20` draws.",
  "",
  "STATE",
  "Nothing is running.",
  "No clip frame of the game changed.",
  "1. first step",
  "2. second step",
].join("\n");
const done = (text: string) => renderToString(createElement(ResultWork, { item: { id: "r1", text, cwd: "", version: 1 } as never }));

describe("the Done section renders markdown", () => {
  const h = done(V5);
  it("shows the pipe rows as a table, the first row as its head", () => {
    expect(h).toContain("<table>");
    expect(h.match(/<th>/g)?.length).toBe(4);
    expect(h).toContain("<th>Measure</th>");
    expect(h.match(/<tr>/g)?.length).toBe(3);
    expect(h).toContain("<td>3 of 8</td>");
    expect(h).not.toContain("| Measure |");
  });
  it("keeps the heading line above the table as its own paragraph", () => {
    expect(h).toContain("PERFORMANCE</p>");
  });
  it("shows dash lines as bullets and numbered lines as a numbered list", () => {
    expect(h.match(/<ul>/g)?.length).toBe(2);
    expect(h).toContain("<ol>");
    expect(h.match(/<li>/g)?.length).toBe(6);
  });
  it("renders bold and code inside a bullet", () => {
    expect(h).toContain("<strong>Sword</strong>");
    expect(h).toContain("<code");
  });
  it("keeps plain lines on their own lines", () => {
    expect(h).toMatch(/Nothing is running\.<br\/?>/);
  });
  it("leaves a table that already has its --- row as one table", () => {
    const t = done("Numbers\n\n| a | b |\n|---|---|\n| 1 | 2 |");
    expect(t.match(/<table>/g)?.length).toBe(1);
    expect(t.match(/<tr>/g)?.length).toBe(2);
  });
  it("keeps headings, a fenced block and a nested list", () => {
    const t = done("## Title\n\n- a\n  - b\n\n```\n| not | a table |\n```");
    expect(t).toContain("<h2>");
    expect(t.match(/<ul>/g)?.length).toBe(2);
    expect(t).not.toContain("<table>");
  });
});
