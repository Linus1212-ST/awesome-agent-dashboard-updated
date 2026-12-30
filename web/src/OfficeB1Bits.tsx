// Small pieces of the Office-made controls of builder 1 (G1 to G4, G11, G12; the owner, 2026-12-30: "A. Build in the
// Office", "B. Office-made controls per gap"): a text box that grows with its text and keeps its draft, a button that
// asks a second press before a change of important data, and the error words.
import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { useDraft } from "./OfficeOrch";
import "./office-b1.css";

export const errWords = (e: unknown) => String((e as { code?: string; message?: string })?.code ?? (e as { message?: string })?.message ?? e);

/** a text box that grows with its text; its draft is kept in the browser until it is sent (useDraft) */
export function GrowText({ draft, seed = "", label, placeholder, rows = 2, onText, value: given, onKeyDown }: { draft?: string; seed?: string; label: string;
  placeholder?: string; rows?: number; onText?: (t: string) => void; value?: string; onKeyDown?: (e: React.KeyboardEvent<HTMLTextAreaElement>) => void }) {
  const [kept, setKept] = useDraft(draft ?? "none");
  const value = given ?? kept;
  const box = useRef<HTMLTextAreaElement>(null);
  const seeded = useRef(false);
  useEffect(() => { // the answer saved on the card fills an empty box once
    if (seeded.current || given !== undefined) return;
    seeded.current = true;
    if (!kept && seed) setKept(seed);
  });
  useLayoutEffect(() => {
    const t = box.current;
    if (!t) return;
    t.style.height = "auto";
    t.style.height = t.scrollHeight + 2 + "px";
  }, [value]);
  return <textarea ref={box} className="ob1-text" rows={rows} value={value} aria-label={label} placeholder={placeholder} onKeyDown={onKeyDown}
    onChange={(e) => { if (given === undefined) setKept(e.target.value); onText?.(e.target.value); }} />;
}

/** the draft text of a box, read and cleared from outside the box */
export function useBoxDraft(key: string) { return useDraft(key); }

/** a button that asks first: the first press arms it ("Press again"), the second does it; Not yet takes it back */
export function TwoPress({ label, again = "Press again", cls = "oo-st", act, busy, title, data }: { label: ReactNode; again?: string; cls?: string;
  act: () => void; busy?: boolean; title?: string; data?: string }) {
  const [armed, setArmed] = useState(false);
  useEffect(() => { if (!armed) return; const t = setTimeout(() => setArmed(false), 8000); return () => clearTimeout(t); }, [armed]);
  return (
    <>
      <button className={"oo-b " + cls} disabled={busy} title={title} data-act={data} data-armed={armed || undefined}
        onClick={() => { if (armed) { setArmed(false); act(); } else setArmed(true); }}>{armed ? again : label}</button>
      {armed && <button className="oo-b oo-st" onClick={() => setArmed(false)}>Not yet</button>}
    </>
  );
}

/** one part of a pane: its own head and colour band */
export function Part({ title, band, extra, children, data }: { title: ReactNode; band?: "go" | "bad" | "info" | "hold"; extra?: ReactNode; children: ReactNode; data?: string }) {
  return (
    <section className="oo-part" data-band={band} data-part={data}>
      <h4><span>{title}</span>{extra != null && <span className="ob1-extra">{extra}</span>}</h4>
      {children}
    </section>
  );
}
