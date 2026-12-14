import { createContext, useContext, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { flushSync } from "react-dom";
import { FOLD_EVENT, OPEN_EVENT } from "./keyNav";
import { getSettings } from "./prefs";

const KEY = "aad.sections";

function remembered(): Record<string, boolean> {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "{}");
  } catch {
    return {};
  }
}

// Inside a plan page every section, card and step starts folded, whatever this browser remembered or the Settings tab
// says (the owner's words, 2026-11-15: "make sure every section every card every step every category got the collapsed
// as default and I'll open them manually"; the pick: "Fold all, always").
export const FoldAll = createContext(false);

// A section with a header that collapses and expands it. The open or closed state of each section id is remembered
// in this browser, so the page opens the way it was left.
export function Section({
  id,
  title,
  extra,
  open = true,
  tools,
  stale,
  main,
  shut,
  children,
}: {
  id: string;
  title: ReactNode;
  extra?: ReactNode;
  open?: boolean;
  tools?: ReactNode; // beside the header, outside its button (a button cannot hold another)
  stale?: string; // the plan's update check: why this section is behind the current version (planStale.ts)
  // open on every load, over fold-all, the remembered state and Settings (the owner's pick, 2026-11-16, for the plan's
  // Report board: "Board open, rest folded")
  main?: boolean;
  // P15 (the owner, 2026-12-13: "start a session section must be default closed, and default closed to all the start a
  // session section and send a message section"): closed on every load, over the remembered state and Settings
  shut?: boolean;
  children: ReactNode;
}) {
  // a section this browser never folded or opened starts as the Settings tab says (Sections start: Open or Folded)
  const foldAll = useContext(FoldAll);
  const [isOpen, setOpen] = useState<boolean>(() => (main ? true : shut ? false : foldAll ? false : remembered()[id] ?? (getSettings().foldDefault ? false : open)));

  // T6 (the owner, 2026-12-13: "T1b + T2b + T6"): the head that was clicked stays where it was on screen. The browser's
  // scroll anchoring moved the UX check head up 284 px on unfold; anchoring stays on for the rest of the page, because
  // with it off a live update above pushed the view 300 px (Runs, desk and phone; K:	mp	6checknchor.json).
  const head = useRef<HTMLButtonElement>(null);
  const keep = useRef<number | null>(null);
  useLayoutEffect(() => {
    const y0 = keep.current;
    keep.current = null;
    const el = head.current;
    if (y0 === null || !el) return;
    const fix = () => {
      const dy = el.getBoundingClientRect().top - y0;
      if (Math.abs(dy) < 1) return;
      let sc: HTMLElement | null = el.parentElement;
      while (sc && !(sc.scrollHeight > sc.clientHeight && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
      (sc ?? document.scrollingElement ?? document.documentElement).scrollTop += dy;
    };
    fix();
    requestAnimationFrame(() => { fix(); requestAnimationFrame(fix); }); // the anchoring step runs with the next frames
  }, [isOpen]);

  // s8 (the owner, 2026-12-14: "when hold tab I want all section folded"): a held Tab folds this section and a number
  // opens it again (TabHold.tsx). Neither is remembered: a reload opens the page the way the clicks left it.
  const box = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const fold = () => setOpen(false);
    const open = () => flushSync(() => setOpen(true)); // the opened body is in the page before the focus moves into it
    el.addEventListener(FOLD_EVENT, fold);
    el.addEventListener(OPEN_EVENT, open);
    return () => { el.removeEventListener(FOLD_EVENT, fold); el.removeEventListener(OPEN_EVENT, open); };
  }, []);

  function toggle() {
    keep.current = head.current?.getBoundingClientRect().top ?? null;
    const next = !isOpen;
    setOpen(next);
    try {
      localStorage.setItem(KEY, JSON.stringify({ ...remembered(), [id]: next }));
    } catch {
      // private window or blocked storage: the section still toggles, it just is not remembered
    }
  }

  return (
    <section ref={box} className={(isOpen ? "sec open" : "sec") + (stale ? " stale" : "")} title={stale} data-sec={id}>
      <div className="sec-wrap">
        <button ref={head} className="sec-head" onClick={toggle} aria-expanded={isOpen}>
          <span className="chev" aria-hidden="true">
            ▸
          </span>
          <span className="sec-title">{title}</span>
          {extra && <span className="sec-extra">{extra}</span>}
          {stale && <span className="stale-note">{stale}</span>}
        </button>
        {tools}
      </div>
      {isOpen && <div className="sec-body">{children}</div>}
    </section>
  );
}
