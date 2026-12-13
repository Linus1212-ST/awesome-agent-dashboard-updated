import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { Md } from "../web/src/Markdown";
import { Clamp } from "../web/src/Clamp";
import { KEEP, keepToken, splitKeep } from "../web/src/keepWords";

// P13 (the owner, 2026-12-13: "A: keep short tokens whole"): the browser broke "?gl=1" after "?" and "0)</summary>"
// after ")"; a short token with a mark inside is kept on one line (span.kw), a longer one follows rule G.
describe("short tokens kept whole", () => {
  it("keeps short tokens with a mark inside", () => {
    for (const w of ["?gl=1", "?mode=map", "0)</summary>", "a.b"]) expect(keepToken(w)).toBe(true);
  });
  it("leaves plain words, end punctuation, hyphens, slashes and long tokens to the browser", () => {
    for (const w of ["word", "done.", "re-run", "a/b", "x".repeat(KEEP) + "?y"]) expect(keepToken(w)).toBe(false);
  });
  it("splits text into runs and kept tokens, losing nothing", () => {
    const t = "thêm ?mode=map (bản đồ), ?gl=1 (WebGL2)";
    const parts = splitKeep(t);
    expect(parts.map((p) => p.s).join("")).toBe(t);
    const kept = parts.filter((p) => p.keep).map((p) => p.s);
    expect(kept).toContain("?mode=map");
    expect(kept).toContain("?gl=1");
    expect(kept).not.toContain("thêm");
  });
  it("markdown text wraps them in span.kw, code blocks stay as they are", () => {
    const h = renderToStaticMarkup(createElement(Md, { text: "add ?gl=1 for WebGL2\n\n```\nx ?gl=1\n```" }));
    expect(h).toContain('<span class="kw">?gl=1</span> for WebGL2');
    expect(h).toContain("x ?gl=1");
    expect(h).not.toMatch(/<pre>.*kw/s);
  });
  it("inline code keeps its one text: a short token gets the class on the code, a file stays a file link", () => {
    const h = renderToStaticMarkup(createElement(Md, { text: "add `?gl=1` and `out/a.md`", cwd: "K:/x" }));
    expect(h).toContain('<code class="kw">?gl=1</code>');
    expect(h).toMatch(/<code class="file-link( kw)?" role="button" title="out\/a.md">a.md<\/code>/);
  });
  it("a plain clamp text wraps them too", () => {
    const h = renderToStaticMarkup(createElement(Clamp, null, "completed (exit code 0)</summary>"));
    expect(h).toContain('<span class="kw">0)&lt;/summary&gt;</span>');
  });
});
