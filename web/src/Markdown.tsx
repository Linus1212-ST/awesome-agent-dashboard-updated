import { memo } from "react";
import ReactMarkdown, { defaultUrlTransform } from "react-markdown";
import rehypeRaw from "rehype-raw";
import rehypeSanitize from "rehype-sanitize";
import remarkGfm from "remark-gfm";
import { keepLines, SANITIZE, splitDrawings, svgSrc } from "./richText";
import { rehypeKeepWords } from "./keepWords";
import { fileName, isLocal, LocalImg, looksLikeFile, openFile } from "./FileView";

// Prompts, replies and inbox text are markdown. Safe raw HTML in them renders (tables, details, b, br; rehype-sanitize),
// a drawing (<svg> or a ```svg fence) shows as a picture (richText.ts, the owner 2026-11-20: "make sure not display
// <svg> or raw text without render again"), and links open in a new tab. With the folder the text was written in (cwd), a link, an image or a `path` that points at a file
// on the PC opens in the file viewer (FileView.tsx).
const unescape = (u: string) => {
  try {
    return decodeURI(u).replace(/%5C/gi, "\\");
  } catch {
    return u;
  }
};

// In markdown "\." is an escape, so a link to "K:\cc\.plan_data\x.png" reached the bridge as "K:\cc.plan_data\x.png"
// (the owner, 2026-11-17: "outside WORK_ROOTS"). A link or picture to a Windows path gets / before it is read.
export const slashPaths = (t: string) =>
  t.replace(/\]\((<?)([a-zA-Z]:\\[^)>\n]*)(>?)\)/g, (_m, a: string, p: string, b: string) => `](${a}${p.replace(/\\/g, "/")}${b})`);

// line: a short text inside a line (an option's detail, a note): rendered the same, its paragraphs as spans, so it sits
// in the line and shows nothing when empty.
// lines: typed text (a draft, the owner's answer) keeps its lines, numbered lines and tables (keepLines, richText.ts).
// memo: a text is parsed again only when its text, folder or form changes. Without it every live update of the page
// (inbox, runs, jobs, bridge pings) parsed every shown text again: a 271 KB file in the viewer took ~400 ms each time.
export const Md = memo(function Md({ text, className = "", cwd, line, lines }: { text?: string | null; className?: string; cwd?: string; line?: boolean; lines?: boolean }) {
  if (!text) return line ? null : <p className="muted small">none</p>;
  if (lines) text = keepLines(text);
  const Box = line ? "span" : "div";
  return (
    <Box className={(line ? "md md-line " : "md ") + className}>
      {splitDrawings(text).map((p, i) =>
        "svg" in p ? (
          <img key={i} className="md-drawing" alt="drawing" src={svgSrc(p.svg)} />
        ) : (
          <MdPiece key={i} text={p.md} cwd={cwd} line={line} />
        ),
      )}
    </Box>
  );
});

const MdPiece = memo(function MdPiece({ text, cwd, line }: { text: string; cwd?: string; line?: boolean }) {
  return (
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeRaw, [rehypeSanitize, SANITIZE], rehypeKeepWords]}
        // react-markdown blanks a link with an unknown protocol, and "K:\x" or "file:" reads as one: the blank href
        // reloaded the page on a phone (the owner, 2026-11-17: "everytime I click it then the page on mobile phone
        // reload and lost"). A PC path is kept for the file viewer; every other link is cleaned as before.
        // micromark writes "K:\x" as "K:%5Cx", so the path is read back before the check.
        urlTransform={(u) => (cwd !== undefined && isLocal(unescape(u)) ? unescape(u) : defaultUrlTransform(u))}
        components={{
          ...(line ? { p: ({ children }) => <span>{children}</span> } : {}),
          a: ({ href, children, className: k }) =>
            cwd !== undefined && isLocal(href) ? (
              <a href="#" className={k ? "file-link " + k : "file-link"} title={href} onClick={(e) => (e.preventDefault(), openFile(href!, cwd))}>
                {String(children) === href ? fileName(href!) : children}
              </a>
            ) : !href ? (
              <span className={k}>{children}</span>
            ) : (
              <a href={href} className={k} target="_blank" rel="noopener noreferrer">
                {children}
              </a>
            ),
          img: ({ src, alt }) =>
            cwd !== undefined && typeof src === "string" && isLocal(src) ? <LocalImg src={src} alt={alt} cwd={cwd} /> : <img src={src as string} alt={alt} />,
          code: ({ className: cls, children }) => {
            const s = String(children ?? "");
            // P13: "kw" (a short token kept on one line, keepWords.tsx) is not a code language
            const kw = (cls ?? "").split(" ").includes("kw");
            const c = (cls ?? "").split(" ").filter((x) => x && x !== "kw").join(" ") || undefined;
            return cwd !== undefined && !c && looksLikeFile(s) ? (
              <code className={kw ? "file-link kw" : "file-link"} role="button" title={s} onClick={() => openFile(s, cwd)}>
                {fileName(s)}
              </code>
            ) : (
              <code className={cls}>{children}</code>
            );
          },
        }}
      >
        {cwd !== undefined ? slashPaths(text) : text}
      </ReactMarkdown>
  );
});
