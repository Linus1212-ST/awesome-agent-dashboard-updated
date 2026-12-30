// Small pieces of the Office plan pane (builder 3, G8 to G10): a part with its head and colour band, number tiles, a text
// box that keeps its draft and grows with its text, a button that asks a second press, and the error line.
import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { useDraft } from "./OfficeOrch";

export const errText = (e: unknown) => String((e as { code?: string; message?: string })?.code ?? (e as { message?: string })?.message ?? e);

/** a part of the pane: its own head (h4) and colour band (go, bad, info, hold; none: the warm amber) */
export function Part({ head, band, extra, children, id }: { head: ReactNode; band?: "go" | "bad" | "info" | "hold"; extra?: ReactNode; children?: ReactNode; id?: string }) {
  return (
    <section className="oo-part" data-band={band} data-b3-part={id}>
      <h4><span>{head}</span>{extra != null && <span className="b3-extra">{extra}</span>}</h4>
      {children}
    </section>
  );
}

export function Tiles({ list }: { list: [ReactNode, string][] }) {
  return <div className="oo-tiles">{list.map(([n, l]) => <div key={l} className="oo-tile"><b>{n}</b><span>{l}</span></div>)}</div>;
}

/** a text box the owner types into: keeps its draft in this browser (useDraft) and grows with its text */
export function Grow({ draft, value, onChange, placeholder, label, rows = 2, onKeyDown }: {
  draft?: string; value?: string; onChange?: (v: string) => void; placeholder?: string; label: string; rows?: number;
  onKeyDown?: (e: KeyboardEvent<HTMLTextAreaElement>) => void;
}) {
  const [kept, setKept] = useDraft(draft ?? "b3.none");
  const v = draft ? kept : value ?? "";
  const set = (x: string) => (draft ? setKept(x) : undefined, onChange?.(x));
  const box = useRef<HTMLTextAreaElement>(null);
  useEffect(() => { const t = box.current; if (t) (t.style.height = "auto", t.style.height = t.scrollHeight + 2 + "px"); }, [v]);
  return <textarea ref={box} className="b3-box" aria-label={label} rows={rows} value={v} placeholder={placeholder} onChange={(e) => set(e.target.value)} onKeyDown={onKeyDown} />;
}
/** the draft of a Grow box, read and cleared by its sender */
export function useBox(key: string): [string, (v: string) => void] { return useDraft(key); }

/** a button that asks first: the first press arms it ("Press again"), the second sends; it disarms after 6 s */
export function Armed({ label, again = "Press again", onGo, className = "oo-b oo-stop", disabled, title, data }: {
  label: ReactNode; again?: ReactNode; onGo: () => void; className?: string; disabled?: boolean; title?: string; data?: string;
}) {
  const [armed, setArmed] = useState(false);
  useEffect(() => { if (!armed) return; const t = setTimeout(() => setArmed(false), 6000); return () => clearTimeout(t); }, [armed]);
  return <button className={className} disabled={disabled} title={title} data-b3={data} data-armed={armed ? "1" : undefined}
    onClick={() => (armed ? (setArmed(false), onGo()) : setArmed(true))}>{armed ? again : label}</button>;
}

export const Note = ({ text, bad }: { text: string; bad?: boolean }) => (text ? <span className={bad ? "b3-bad" : "b3-note"} role="status">{text}</span> : null);
