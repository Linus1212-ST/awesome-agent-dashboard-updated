import type { ReactNode } from "react";

// P13 (the owner, 2026-12-13: "A: keep short tokens whole"): the browser may break a short token after "?" or ")" ("?|gl=1",
// "0)|</summary>"): the owner's wall is whole words. A token with punctuation inside that fits 11rem (KEEP chars) is
// kept on one line; a longer one may still break where it is wider than its own line (rule G, 2026-12-13).
export const KEEP = 18;
const INNER = /[^\p{L}\p{N}\s\-‐-—/]/u; // a mark inside, other than a hyphen, a dash or a slash (breaks the gate allows)
export const keepToken = (w: string) => w.length > 1 && w.length <= KEEP && INNER.test(w.slice(0, -1));

// split a plain text into text runs and kept tokens
export function splitKeep(t: string): { s: string; keep: boolean }[] {
  const out: { s: string; keep: boolean }[] = [];
  let run = "";
  for (const part of t.split(/(\s+)/)) {
    if (part && !/^\s+$/.test(part) && keepToken(part)) {
      if (run) out.push({ s: run, keep: false });
      out.push({ s: part, keep: true });
      run = "";
    } else run += part;
  }
  if (run) out.push({ s: run, keep: false });
  return out;
}

export function KeepWords({ text }: { text: string }): ReactNode {
  return splitKeep(text).map((p, i) => (p.keep ? <span key={i} className="kw">{p.s}</span> : p.s));
}

// rehype plugin: the same for markdown text (not inside pre, where code keeps its own lines). Inline code and a link
// keep their one text node (the file link reads it as a path); when that whole text is a short token, the element
// itself gets the class.
type H = { type: string; tagName?: string; value?: string; children?: H[]; properties?: Record<string, unknown> };
export const rehypeKeepWords = () => (tree: H) => {
  const walk = (n: H) => {
    if (!n.children || n.tagName === "pre") return;
    if (n.tagName === "code" || n.tagName === "a") {
      const t = n.children.length === 1 && n.children[0].type === "text" ? n.children[0].value ?? "" : "";
      if (t && !/\s/.test(t) && keepToken(t)) {
        const p = (n.properties ??= {});
        p.className = [...(Array.isArray(p.className) ? (p.className as string[]) : p.className ? [String(p.className)] : []), "kw"];
      }
      return;
    }
    const next: H[] = [];
    for (const c of n.children) {
      if (c.type === "text" && c.value) {
        for (const p of splitKeep(c.value))
          next.push(p.keep ? { type: "element", tagName: "span", properties: { className: ["kw"] }, children: [{ type: "text", value: p.s }] } : { type: "text", value: p.s });
      } else {
        walk(c);
        next.push(c);
      }
    }
    n.children = next;
  };
  walk(tree);
};
