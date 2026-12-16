// One way to show text to the owner, on the page (Markdown.tsx) and in hayaku (avatar/fb/entry.js): markdown with its
// tables, pictures and safe HTML rendered, and every drawing shown as a picture (the owner, 2026-11-20: "improve this
// to be markdown preview and show images, tables when display to user, and check all places to make sure not display
// <svg> or raw text without render again").
// A drawing (an inline <svg>...</svg>, or a ```svg fence) becomes an <img> of a data: URL, so nothing in it can run.
// Other raw HTML goes through rehype-sanitize (GitHub's list: tables, details, b, br, ...; never script, style or on*).
import { defaultSchema, type Options as SanitizeSchema } from "rehype-sanitize";

export type Piece = { md: string } | { svg: string };

const DRAWING = /```svg[^\n]*\n([\s\S]*?)```|(<svg[\s>][\s\S]*?<\/svg>)/gi;

// The text cut into markdown and drawings, in order. An <svg> inside a code span or a non-svg code fence stays code.
export function splitDrawings(text: string): Piece[] {
  const out: Piece[] = [];
  let at = 0;
  const fences = codeRanges(text);
  for (const m of text.matchAll(DRAWING)) {
    const i = m.index ?? 0;
    if (!m[1] && fences.some(([a, b]) => i >= a && i < b)) continue;
    if (i > at) out.push({ md: text.slice(at, i) });
    out.push({ svg: (m[1] ?? m[2]).trim() });
    at = i + m[0].length;
  }
  if (at < text.length) out.push({ md: text.slice(at) });
  return out.filter((p) => !("md" in p) || p.md.trim());
}

// Code fences (not ```svg) and inline code spans, where an <svg> is shown as code on purpose.
function codeRanges(text: string): [number, number][] {
  const r: [number, number][] = [];
  for (const m of text.matchAll(/```(?!svg)[^\n]*\n[\s\S]*?```|`[^`\n]+`/gi)) r.push([m.index ?? 0, (m.index ?? 0) + m[0].length]);
  return r;
}

export const svgSrc = (svg: string) =>
  "data:image/svg+xml;charset=utf-8," + encodeURIComponent(/xmlns=/.test(svg) ? svg : svg.replace(/<svg/i, '<svg xmlns="http://www.w3.org/2000/svg"'));

// GitHub's safe list, plus links and pictures to a PC path: "K:\x.png" reads as the protocol "k", so each drive letter
// and file: are allowed; javascript:, data: and the like stay out.
const DRIVES = [..."abcdefghijklmnopqrstuvwxyz", ..."ABCDEFGHIJKLMNOPQRSTUVWXYZ"]; // the check is case-sensitive
const base = defaultSchema.protocols ?? {};
export const SANITIZE: SanitizeSchema = {
  ...defaultSchema,
  protocols: { ...base, href: [...(base.href ?? []), "file", ...DRIVES], src: [...(base.src ?? []), "file", ...DRIVES] },
};

// Typed text kept as lines (a draft in an option's example, the owner's answer). Plain markdown joins single newlines
// into one paragraph, so a draft "1 No record ...\n2 The hook ..." showed as one block of text (the owner, 2026-12-16:
// "check this answer preview text, it snap the markdown format and give me a block of text instead of a list of
// bullet points"). keepLines writes what the text means in markdown: each line its own line (a hard break), two or more
// lines that start with a bare number ("1 x") a numbered list, a run of "| a | b |" rows a table (its --- row added when
// missing), and a blank line around a list or a table so it is not read into the text next to it. Fenced code is kept.
const FENCE = /^\s*(```|~~~)/;
const ROW = /^\s*\|.*\|\s*$/;
const RULE = /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/;
const ITEM = /^\s*([-*+]|\d+[.)])\s+\S/;
const BARE = /^(\s*)(\d{1,3})\s+(?=\S)/;
type Kind = "blank" | "row" | "item" | "text" | "block";
const kindOf = (l: string): Kind =>
  !l.trim() ? "blank" : ROW.test(l) ? "row" : ITEM.test(l) ? "item" : /^\s*(#|>|<|---|\*\*\*|___)/.test(l) ? "block" : "text";

export function keepLines(text: string): string {
  const src = text.replace(/\r\n?/g, "\n").split("\n");
  let open = false;
  const code = src.map((l) => (FENCE.test(l) ? ((open = !open), true) : open));
  // bare numbers ("1 x", "2 y") count as a list only as a run of two or more lines, so "2026 was" alone stays text
  const bare = (j: number) => j >= 0 && j < src.length && !code[j] && BARE.test(src[j]) && !ITEM.test(src[j]);
  const lines = src.map((l, i) => (bare(i) && (bare(i - 1) || bare(i + 1)) ? l.replace(BARE, "$1$2. ") : l));
  const out: string[] = [];
  let fence = false;
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    if (FENCE.test(l)) fence = !fence;
    if (fence || FENCE.test(l)) {
      out.push(l);
      continue;
    }
    const k = kindOf(l), prev = i > 0 ? kindOf(lines[i - 1]) : "blank", next = i + 1 < lines.length ? kindOf(lines[i + 1]) : "blank";
    // a list or a table starts after a blank line
    if ((k === "item" || k === "row") && prev !== "blank" && prev !== k) out.push("");
    // a text line after a list or a table starts its own paragraph
    if (k === "text" && (prev === "item" || prev === "row")) out.push("");
    // the second row of a table is not a --- row: add one, as many cells as the first row
    if (k === "row" && prev === "row" && (i < 2 || kindOf(lines[i - 2]) !== "row") && !RULE.test(l))
      out.push("|" + " --- |".repeat(lines[i - 1].trim().replace(/^\||\|$/g, "").split("|").length));
    // a text line followed by another text line breaks there, as typed
    out.push(k === "text" && next === "text" && !/\s{2}$/.test(l) ? l + "  " : l);
  }
  return out.join("\n");
}
