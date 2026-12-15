import { keyName } from "./keyMap";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { ROW, matches, nextAt } from "./keyNav";

// s11 item popup head (the owner, 2026-12-14: "the popup to choose item inside tabs is opened to choose which item will
// comes in"): a search box over the rows of the tab's own list, drawn in the same popup. Typing hides the rows that do
// not hold the words; Up and Down move the mark; Enter opens the marked row and closes the popup; Escape closes it.
export function ItemFind({ tab, onClose }: { tab: string; onClose: () => void }) {
  const box = useRef<HTMLDivElement>(null);
  const find = useRef<HTMLInputElement>(null);
  const [q, setQ] = useState("");
  const [at, setAt] = useState(-1);
  const rows = () => [...(box.current?.parentElement?.querySelectorAll<HTMLElement>(ROW) ?? [])];
  const shown = () => rows().filter((r) => !r.hidden);
  useEffect(() => {
    find.current?.focus();
    const on = shown().findIndex((r) => r.classList.contains("on")); // the item shown now is marked first
    setAt(on >= 0 ? on : 0);
    const list = box.current?.parentElement;
    return () => {
      list?.querySelectorAll<HTMLElement>(ROW).forEach((r) => { r.hidden = false; r.classList.remove("at"); });
      list?.style.removeProperty("scroll-padding-top");
    };
  }, []);
  // after every draw: hide what does not match, mark the row at the cursor (the list redraws live from the bridge)
  useLayoutEffect(() => {
    // the owner, 2026-12-14: "check the popup again because the search box covered the item list": the search head
    // sticks to the top of the list, so the list keeps that height free when it scrolls a marked row into view
    const list = box.current?.parentElement;
    if (list && box.current) list.style.scrollPaddingTop = `${box.current.offsetHeight}px`;
    for (const r of rows()) r.hidden = !matches(r.textContent ?? "", q);
    const s = shown();
    s.forEach((r, i) => r.classList.toggle("at", i === at));
    s[at]?.scrollIntoView({ block: "nearest" });
    // the mark on the last row shows the end of the list too, so its Load 10 more row comes on screen (MoreRow)
    if (list && s.length && at === s.length - 1) list.querySelector(".more-row")?.scrollIntoView({ block: "nearest" });
  });
  function keys(e: React.KeyboardEvent) {
    const n = shown().length;
    if (e.key === "Escape") { e.preventDefault(); onClose(); }
    else if (e.key === "ArrowDown") { e.preventDefault(); setAt((i) => nextAt(i, n, 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setAt((i) => nextAt(i, n, -1)); }
    else if (e.key === "Enter") { const r = shown()[at]; if (r) { e.preventDefault(); r.click(); onClose(); } }
  }
  const count = shown().length;
  return (
    <div className="item-find" ref={box}>
      <input ref={find} type="search" className="item-find-box" placeholder={`Search ${tab}`} aria-label={`Search ${tab}`}
        value={q} onChange={(e) => { setQ(e.target.value); setAt(0); }} onKeyDown={keys} />
      <p className="muted small item-find-keys">Up, Down, Enter · Esc closes · {keyName("items")} opens it again{q && !count ? ` · nothing holds "${q}"` : ""}</p>
    </div>
  );
}
