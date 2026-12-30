// The buttons inside an Office text box (the Start form and the leaders' ask boxes), as a chat's own box has them: each
// says what is picked now, a press opens its short list, a pick closes it.
import { useLayoutEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { useLooks } from "./boxLook";
import { closeOnLeave, isPlainTab, matches, nextAt } from "./keyNav";
import { lookFor } from "./look";
import { Popup } from "./Popup";
import { folderShort, provOf, shortModel, type Bridge, type Raw, type Target } from "./runTarget";

const PROVIDER = [["claude", "Claude"], ["local", "Local"], ["cloud", "Cloud"]] as const;
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

// Up and Down go through the list, Tab picks the row, as in the page's other menus; in a text field Tab stays Tab
function listKeys(e: KeyboardEvent<HTMLElement>) {
  const at = document.activeElement as HTMLElement | null, by = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0;
  if (at?.tagName === "SELECT") return; // its own arrows
  if (by) {
    const all = [...e.currentTarget.querySelectorAll<HTMLElement>("button:not(:disabled), input")];
    e.preventDefault();
    all[nextAt(all.indexOf(at!), all.length, by)]?.focus();
  } else if (isPlainTab(e) && !e.shiftKey && at?.classList.contains("oo-opt")) { e.preventDefault(); e.stopPropagation(); at.click(); }
}

/** One button with its list. text: what is picked now. children: the list, given what closes it. */
export function Pill({ label, text, mark, children }: { label: string; text: ReactNode; mark?: string; children: (close: () => void) => ReactNode }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLSpanElement>(null), btn = useRef<HTMLButtonElement>(null), list = useRef<HTMLElement | null>(null);
  // the list lies in the browser's top layer: a form or a panel that scrolls never cuts it
  useLayoutEffect(() => {
    const m = list.current, b = btn.current;
    if (!open || !m || !b) return;
    m.popover = "manual";
    m.showPopover?.();
    const place = () => {
      const r = b.getBoundingClientRect(), page = document.documentElement, gap = 6, pad = 8;
      m.style.maxHeight = "none";
      const under = page.clientHeight - r.bottom - gap - pad, over = r.top - gap - pad, up = m.offsetHeight > under && over > under;
      m.style.maxHeight = `${Math.max(120, up ? over : under)}px`;
      m.style.left = `${Math.max(pad, Math.min(r.left, page.clientWidth - m.offsetWidth - pad))}px`;
      m.style.top = up ? "auto" : `${r.bottom + gap}px`;
      m.style.bottom = up ? `${page.clientHeight - r.top + gap}px` : "auto";
    };
    place();
    const find = matchMedia("(pointer: fine)").matches && m.querySelector("input"); // a finger gets no keyboard over the list
    const on = m.querySelector<HTMLElement>('[aria-checked="true"]');
    (find || on || m.querySelector<HTMLElement>("button:not(:disabled)") || m).focus({ preventScroll: true });
    on?.scrollIntoView({ block: "nearest" });
    const moved = (e: Event) => { if (!(e.target instanceof Node && m.contains(e.target))) place(); };
    window.addEventListener("resize", place);
    window.addEventListener("scroll", moved, true);
    return () => { window.removeEventListener("resize", place); window.removeEventListener("scroll", moved, true); };
  }, [open]);
  return (
    <span className="oo-pill" ref={box} data-mark={mark} onBlur={open ? closeOnLeave(() => setOpen(false)) : undefined}>
      <button ref={btn} type="button" className="oo-b" aria-haspopup="dialog" aria-expanded={open} title={label}
        onMouseDown={(e) => open && e.preventDefault() /* the focus stays in the list, so this press closes it once (Safari) */} onClick={() => setOpen(!open)}><span>{text}</span></button>
      {open && <Popup className="oo-menu" label={label} focus={false} outside="pointer" escape="capture" within={box} returnTo={btn} boxRef={list} onClose={() => setOpen(false)} onKeyDown={listKeys}>{children(() => setOpen(false))}</Popup>}
    </span>
  );
}

export type Choice = { v: string; text: string; sub?: string; off?: boolean };
/** the rows of one list. many: ticks, any number of them; else one pick */
export function Rows({ label, note, items, value, onPick, many = false }: { label: string; note?: string; items: Choice[]; value: string | string[]; onPick: (v: string) => void; many?: boolean }) {
  const [q, setQ] = useState("");
  const shown = q ? items.filter((x) => matches(x.text, q)) : items;
  return (
    <div className="oo-opts" role={many ? "group" : "radiogroup"} aria-label={label}>
      <p>{label}{note && <small>{note}</small>}</p>
      {items.length > 8 && <input value={q} placeholder="Type to find" aria-label={`Find in ${label}`} onChange={(e) => setQ(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter" && q && !e.nativeEvent.isComposing && shown[0] && !shown[0].off) { e.preventDefault(); onPick(shown[0].v); } }} />}
      {shown.map((x) => (
        <button key={x.v} type="button" className="oo-opt" role={many ? "checkbox" : "radio"} aria-checked={many ? value.includes(x.v) : x.v === value} disabled={x.off} onClick={() => onPick(x.v)}>
          <span>{x.text}{x.sub && <small>{x.sub}</small>}</span>
        </button>
      ))}
      {!shown.length && <p>Nothing with that name</p>}
    </div>
  );
}

/** What an order runs on: the model, its effort, and the place (machine, provider, folder). children: more at the end of the place's list */
export function RunsOn({ t, bridges, set, claudeOnly = false, folders, path, onFolder, children }: {
  t: Target; bridges: Bridge[]; set: (r: Raw) => void; claudeOnly?: boolean; folders: Bridge["folders"]; path: string; onFolder: (path: string) => void; children?: ReactNode;
}) {
  const looks = useLooks();
  const claude = t.provider === "claude", needsFolder = t.provider !== "local";
  const pick = (r: Raw) => set({ box: t.box, provider: t.provider || undefined, model: t.model, effort: t.effort, ...r }); // a new model keeps the effort when it has it
  const name = (m: string) => (claude ? cap(shortModel(m)) : m);
  const folder = folders.find((f) => f.path === path);
  const where = [lookFor(looks, t.box).label, !claudeOnly && !claude && PROVIDER.find(([p]) => p === t.provider)?.[1], needsFolder && folder && folderShort(folder)].filter(Boolean).join(" · ");
  return (
    <>
      {t.models.length > 0 && (
        <Pill label="Model" text={t.model ? name(t.model) : "Pick a model"}>
          {(close) => <Rows label="Model" value={t.model} onPick={(model) => (pick({ model }), close())} items={t.models.map((m) => ({ v: m.name, text: name(m.name), sub: [m.params, m.quant].filter(Boolean).join(" · ") }))} />}
        </Pill>
      )}
      {!!t.efforts?.length && (
        <Pill label="Effort" text={t.effort ? <>{cap(t.effort)} <em>effort</em></> : "Pick an effort"}>
          {(close) => <Rows label="Effort" note="Higher thinks longer and uses more tokens" value={t.effort} onPick={(effort) => (pick({ effort }), close())} items={t.efforts!.map((x) => ({ v: x, text: cap(x) }))} />}
        </Pill>
      )}
      <Pill label="Where it runs" text={t.box ? <><em>on</em> {where}</> : "No bridge online"}>
        {(close) => (
          <>
            {(bridges.length > 1 || t.bridge?.online === false) && <Rows label="Machine" value={t.box} onPick={(box) => (set({ box }), close())} items={bridges.map((b) => ({ v: b.name, text: lookFor(looks, b.name).label, sub: b.online ? "" : "offline" }))} />}
            {!claudeOnly && <Rows label="Provider" value={t.provider} onPick={(p) => (pick({ provider: p as Raw["provider"] }), close())}
              items={PROVIDER.map(([p, text]) => { const x = provOf(t.bridge, p); return { v: p, text, off: !x.ok, sub: x.ok ? "" : x.why }; })} />}
            {needsFolder && (folders.length ? <Rows label="Folder" value={path} onPick={(f) => (onFolder(f), close())} items={folders.map((f) => ({ v: f.path, text: folderShort(f), sub: f.path }))} />
              : <div className="oo-opts"><p>No work folder on {t.box || "this bridge"}</p></div>)}
            {children && <div className="oo-opts oo-more">{children}</div>}
          </>
        )}
      </Pill>
    </>
  );
}
