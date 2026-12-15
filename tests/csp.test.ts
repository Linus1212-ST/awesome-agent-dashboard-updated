// The page's CSP (web/public/_headers, the owner's "có" on 2026-12-15): the inline settings script in index.html must
// be the one the policy allows by hash, or the page loads with no settings applied.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const read = (p: string) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8").replace(/\r\n/g, "\n");
const headers = read("web/public/_headers");
const csp = headers.match(/Content-Security-Policy(?:-Report-Only)?: (.*)/)?.[1] ?? "";
const part = (name: string) => csp.split(";").map((s) => s.trim()).find((s) => s.startsWith(name + " ")) ?? "";

describe("CSP", () => {
  it("allows each inline script of index.html by its hash", () => {
    const html = read("web/index.html");
    const inline = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
    expect(inline.length).toBeGreaterThan(0);
    for (const s of inline) {
      const h = `'sha256-${createHash("sha256").update(s).digest("base64")}'`;
      expect(part("script-src"), `add ${h} to script-src in web/public/_headers`).toContain(h);
    }
  });
  it("never allows inline handlers, eval, plugins or framing", () => {
    expect(part("script-src")).not.toMatch(/unsafe-inline|unsafe-eval|\*|https:(?!\/\/)/);
    expect(part("object-src")).toBe("object-src 'none'");
    expect(part("frame-ancestors")).toBe("frame-ancestors 'none'");
    expect(part("base-uri")).toBe("base-uri 'self'");
  });
});
