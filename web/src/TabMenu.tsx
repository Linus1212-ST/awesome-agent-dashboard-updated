import { keyName } from "./keyMap";
import React, { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import type { TabId } from "./prefs";
import { closeOnLeave, isPlainTab, isSearchKey, markJump, otherPopupOpen, ranked } from "./keyNav";

// The tab picker of the list panel: one hamburger button that shows the open tab, and the list of tabs under it when
// pressed (the owner's words, 2026-12-08: "the tabs selection in right panel is too long now, I need a hamburger
// button so shrink it back to portable size"). The row of ten tabs set the panel's smallest width; one button does not.
export type TabEntry = { id: TabId; label: string; title?: string; badge?: ReactNode };
// D1 (the owner, 2026-12-14: "One + Start button", "also in Ctrl+K"): actions sit under the tabs in the same list and
// filter the same way ("start" finds both); data-action keeps them apart from the tabs for the UX gate.
export type MenuAction = { id: string; label: string; run: () => void };
// two views (dec:738): mark names the other view of a row found by search; chord shows the switch row's key
export type Row = { id: string; label: string; title?: string; badge?: ReactNode; run?: () => void; mark?: string; chord?: string };

// P15 (the owner, 2026-12-13: "the hamburger button can have keyboard support with search menu"): Ctrl+K (Cmd+K on a
// Mac) opens the menu from anywhere with a search box; typing filters the tabs, Up and Down move, Enter opens, Escape
// closes and gives focus back to the button.
// s11 (the owner, 2026-12-14: "use Ctrl + Space to open the popup search tab and search action"; "Ctrl + Space only"):
// the key is Ctrl + Space now, Ctrl + K is gone. popup: the desktop form, no button, the list drawn as a popup in the
// middle of the screen; the caller opens the tab's item popup after a tab pick.
// list: the rows for what is typed (views.ts rowsFor); without it the tabs then the actions, filtered by their label
export function TabMenu({ tabs, tab, onPick, actions = [], popup = false, list }: { tabs: TabEntry[]; tab: TabId; onPick: (t: TabId) => void; actions?: MenuAction[]; popup?: boolean; list?: (q: string) => Row[] }) {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [at, setAt] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  const btn = useRef<HTMLButtonElement>(null);
  const find = useRef<HTMLInputElement>(null);
  const rows: Row[] = [...tabs, ...actions];
  // the owner, 2026-12-15: "search will only search and sort the list, I can move like old time" (pick "Rank + keep
  // all"): the rows that hold what is typed come first, best first; every other row stays under them, dimmed
  const hits = ranked(list ? list(q) : rows, q, (t) => t.label).filter((x) => x.hit).map((x) => x.row);
  const rest = q.trim() ? (list ? list("") : rows).filter((t) => !hits.some((h) => h.id === t.id)) : [];
  const shown: (Row & { dim?: boolean })[] = [...hits, ...rest.map((t) => ({ ...t, dim: true }))];
  function show(v: boolean) {
    setOpen(v);
    setQ("");
    setAt(Math.max(0, (list ? list("") : rows).findIndex((t) => t.id === tab)));
  }
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (isSearchKey(e)) {
        e.preventDefault();
        if (otherPopupOpen(document, box.current, "aside.items-pop")) return; // the owner, 2026-12-15: "no Menu popup show up" over another popup; "allow 1 jump" from the item popup
        show(true);
      }
    };
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  });
  useEffect(() => {
    if (!open) return;
    find.current?.focus();
    const close = (e: MouseEvent) => box.current && !box.current.contains(e.target as Node) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);
  // the owner, 2026-12-14: "when goes down pass the screen the list not move with the focus": the marked row stays in view
  useLayoutEffect(() => {
    if (open && shown[at]) document.getElementById(`tab-menu-${shown[at].id}`)?.scrollIntoView({ block: "nearest" });
  }, [open, at, q]);
  function pick(row: Row) {
    setOpen(false);
    if (row.run) return row.run(); // an action: the popup it opens takes the focus
    onPick(row.id as TabId);
    if (popup) return; // the item popup takes the focus
    /* T1 (the owner, 2026-12-12: "All five"): focus goes to the new tab, never to the page body (WCAG 2.4.3); T1b: on a phone the list shows in the side area, so focus goes to whichever is drawn */
    requestAnimationFrame(() => [...document.querySelectorAll<HTMLElement>("main.main, aside.side")].find((e) => e.checkVisibility())?.focus({ preventScroll: true }));
  }
  function keys(e: React.KeyboardEvent) {
    if (e.key === "Escape") { e.preventDefault(); setOpen(false); (btn.current ?? document.querySelector<HTMLElement>("main.main"))?.focus({ preventScroll: true }); }
    else if (markJump(e.nativeEvent, at, shown.length, perScreen()) !== null) { e.preventDefault(); e.stopPropagation(); setAt(markJump(e.nativeEvent, at, shown.length, perScreen())!); }
    // the owner, 2026-12-16: "undo it and do "Tab = pick"" (replaces 2026-12-15 "I need that tab to select the next
    // target item"); first asked 2026-12-15: "in all menu popup kind, tab hotkey mean select (like enter)". Tab picks the
    // marked row as Enter does; Shift + Tab marks the row before as Up does; Down marks the next row
    else if (isPlainTab(e) && !e.shiftKey) { e.preventDefault(); if (shown[at]) pick(shown[at]); }
    else if (e.key === "ArrowDown") { e.preventDefault(); setAt((i) => (shown.length ? (i + 1) % shown.length : 0)); }
    else if (e.key === "ArrowUp" || (isPlainTab(e) && e.shiftKey)) { e.preventDefault(); setAt((i) => (shown.length ? (i - 1 + shown.length) % shown.length : 0)); }
    else if (e.key === "Enter" && shown[at]) { e.preventDefault(); pick(shown[at]); }
  }
  // rows that fit in one screen of the list: Ctrl + Up / Down moves the mark by this many (the owner, 2026-12-15:
  // "I'll need the way to faster transverse in search box")
  function perScreen() {
    const lb = box.current?.querySelector<HTMLElement>("[role=listbox]");
    const r = lb?.querySelector<HTMLElement>(".tab-menu-item");
    return lb && r && r.offsetHeight ? Math.floor(lb.clientHeight / r.offsetHeight) : 1;
  }
  const now = tabs.find((t) => t.id === tab);
  // a count or a live dot of a tab that is not the open one still shows on the closed button
  const others = tabs.filter((t) => t.id !== tab && t.badge);
  return (
    <div className={popup ? "tab-menu key-pop-host" : "tab-menu"} ref={box}>
      {popup && open && <div className="key-pop-back" aria-hidden="true" onMouseDown={() => setOpen(false)} />}
      {!popup && <button ref={btn} className="tab-menu-btn" aria-label={`Tabs (${keyName("search")})`} title={`Tabs (${keyName("search")})`} aria-haspopup="menu" aria-expanded={open} onClick={() => show(!open)}>
        <span className="tab-menu-icon" aria-hidden="true">☰</span>
        <span className="tab-menu-now">{now?.label ?? tab}{now?.badge}</span>
        {!open && others.map((t) => <span key={t.id} className="tab-menu-other muted small">{t.label}{t.badge}</span>)}
      </button>}
      {open && (
        <div className={popup ? "tab-menu-list key-pop" : "tab-menu-list"} role={popup ? "dialog" : undefined} aria-label={popup ? "Search tabs and actions" : undefined} onKeyDown={keys}
          onBlur={popup ? closeOnLeave(() => setOpen(false)) : undefined}>
          <input ref={find} className="tab-menu-find" type="search" placeholder="Search tabs and actions" aria-label="Search tabs and actions"
            role="combobox" aria-expanded="true" aria-controls="tab-menu-items" aria-activedescendant={shown[at] ? `tab-menu-${shown[at].id}` : undefined}
            value={q} onChange={(e) => { setQ(e.target.value); setAt(0); }} />
          <div id="tab-menu-items" role="listbox" aria-label="Tabs" tabIndex={-1}>
            {shown.map((t, i) => (
              <button key={t.id} id={`tab-menu-${t.id}`} role="option" aria-selected={i === at} tabIndex={-1} title={t.title}
                data-action={t.run ? t.id : undefined}
                className={"tab-menu-item" + (t.run ? " action" : "") + (t.id === tab ? " on" : "") + (i === at ? " at" : "") + (t.dim ? " dim" : "")}
                onMouseEnter={() => setAt(i)} onClick={() => pick(t)}>
                {t.label}{t.badge}
                {t.chord && <span className="tab-menu-chord"> · {t.chord}</span>}
                {t.mark && <span className="view-mark">{t.mark}</span>}
              </button>
            ))}
            {shown[at]?.mark && <p className="muted small tab-menu-none" data-view-hint>Enter switches to {shown[at].mark} and opens {shown[at].label}</p>}
            {q.trim() && !hits.length && <p className="muted small tab-menu-none">No tab or action named "{q}"</p>}
          </div>
        </div>
      )}
    </div>
  );
}
