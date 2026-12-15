import { useEffect, useMemo, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { postTo } from "./bridge";
import { type Entry, type Got, guide, type Listing, norm, pathTo, short, tally, tint, treeLines } from "./treeLines";

// The folder tree on the left of the file viewer (treeLines.ts holds the owner's words). One box: the bridge that gave
// the open file. Arrows move, Right opens, Left closes or goes up, Enter opens a file.
// a work folder's full name wraps after each slash, never cut
const wrapAt = (p: string) => p.split(/(?<=[\\/])/).flatMap((part, i) => (i ? [<wbr key={i} />, part] : [part]));

export function FileTree({ box, reveal, sel, shown, onPick }: { box: string; reveal: string; sel: string; shown: boolean; onPick: (path: string) => void }) {
  const [roots, setRoots] = useState<Entry[] | null>(null);
  const [rootError, setRootError] = useState("");
  const [got, setGot] = useState<Map<string, Got>>(() => new Map());
  const [open, setOpen] = useState<Set<string>>(() => new Set());
  const [find, setFind] = useState("");
  const [at, setAt] = useState("");
  const asked = useRef(new Set<string>());
  const list = useRef<HTMLDivElement>(null);

  // a new box: a new tree
  useEffect(() => {
    let live = true;
    setRoots(null); setRootError(""); setGot(new Map()); setOpen(new Set()); asked.current = new Set();
    postTo<Listing>(box, "/list", { folder: "" }).then((l) => live && setRoots(l.entries), (e) => live && setRootError(String((e as Error).message ?? e)));
    return () => { live = false; };
  }, [box]);

  // a folder is read once, when it is first opened
  const read = (folder: string) => {
    if (asked.current.has(folder)) return;
    asked.current.add(folder);
    setGot((m) => new Map(m).set(folder, "loading"));
    postTo<Listing>(box, "/list", { folder }).then(
      (l) => setGot((m) => new Map(m).set(folder, l)),
      (e) => setGot((m) => new Map(m).set(folder, { error: String((e as Error).message ?? e) })),
    );
  };

  // the open file's folder (or a folder picked on the path): every folder down to it opens, each read in turn
  useEffect(() => {
    if (!roots || !reveal) return;
    const { open: chain, next } = pathTo(roots, got, reveal);
    if (chain.length) setOpen((o) => (chain.every((p) => o.has(p)) ? o : new Set([...o, ...chain])));
    if (next) read(next);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [roots, got, reveal]);

  const lines = useMemo(() => (roots ? treeLines(roots, got, open, find) : []), [roots, got, open, find]);

  // the picked file's row sits in the middle of the tree once it is drawn, and again when the tree comes back on a phone
  const placed = useRef("");
  useEffect(() => {
    const row = list.current?.querySelector<HTMLElement>(".ft-row.sel");
    if (!row || !shown || placed.current === sel) return;
    placed.current = sel;
    row.scrollIntoView({ block: "center" });
  }, [sel, lines.length, shown]);
  useEffect(() => { if (!shown) placed.current = ""; }, [shown]);

  const toggle = (e: Entry) => {
    if (open.has(e.path)) setOpen((o) => { const n = new Set(o); n.delete(e.path); return n; });
    else { read(e.path); setOpen((o) => new Set(o).add(e.path)); }
  };
  const rows = lines.filter((l) => l.at === "entry") as Extract<(typeof lines)[number], { at: "entry" }>[];
  const focusRow = (path: string) => {
    setAt(path);
    requestAnimationFrame(() => list.current?.querySelector<HTMLElement>(`[data-p="${CSS.escape(path)}"]`)?.focus({ preventScroll: false }));
  };
  const onKey = (ev: KeyboardEvent<HTMLDivElement>) => {
    const i = rows.findIndex((r) => r.e.path === (ev.target as HTMLElement).dataset?.p);
    if (i < 0) return;
    const r = rows[i];
    const go = (j: number) => { ev.preventDefault(); if (rows[j]) focusRow(rows[j].e.path); };
    if (ev.key === "ArrowDown") go(Math.min(i + 1, rows.length - 1));
    else if (ev.key === "ArrowUp") go(Math.max(i - 1, 0));
    else if (ev.key === "Home") go(0);
    else if (ev.key === "End") go(rows.length - 1);
    else if (ev.key === "ArrowRight" && r.e.dir) { ev.preventDefault(); if (!r.open) toggle(r.e); else go(i + 1); }
    else if (ev.key === "ArrowLeft") {
      ev.preventDefault();
      if (r.e.dir && r.open) return toggle(r.e);
      for (let j = i - 1; j >= 0; j--) if (rows[j].e.dir && r.lead.length > rows[j].lead.length) return focusRow(rows[j].e.path);
    }
  };
  const isSel = (p: string) => !!sel && norm(p) === norm(sel);
  const tabTo = at && rows.some((r) => r.e.path === at) ? at : rows.find((r) => isSel(r.e.path))?.e.path ?? rows[0]?.e.path;

  return (
    <div className="ftree">
      <input className="ft-find" value={find} onChange={(e) => setFind(e.target.value)} placeholder="find in open folders" aria-label="Find in open folders" />
      <div className="ft-list" ref={list} role="tree" aria-label="Folders" onKeyDown={onKey}>
        {rootError && <p className="bad small">{rootError}</p>}
        {!roots && !rootError && <p className="muted small">asking the PC</p>}
        {lines.map((l) =>
          l.at === "note" ? (
            <div key={l.key} className={`ft-note ${l.bad ? "bad" : "muted"}`}><span className="ft-g">{guide(l)}</span>{l.text}</div>
          ) : (
            <button
              key={l.e.path}
              type="button"
              role="treeitem"
              aria-expanded={l.e.dir ? l.open : undefined}
              aria-selected={isSel(l.e.path)}
              tabIndex={l.e.path === tabTo ? 0 : -1}
              data-p={l.e.path}
              className={`ft-row${isSel(l.e.path) ? " sel" : ""}${l.top ? " top" : ""}`}
              title={l.e.path}
              onFocus={() => setAt(l.e.path)}
              onClick={() => (l.e.dir ? toggle(l.e) : onPick(l.e.path))}
            >
              <span className="ft-g">{guide(l)}</span>
              <span className={`ft-n ${tint(l.e)}`}>{l.top ? wrapAt(l.e.name) : l.e.name}{l.e.dir ? "/" : ""}</span>
              <span className="ft-z">{l.e.dir ? (!l.open && l.count != null ? `+${l.count}` : "") : short(l.e.size)}</span>
            </button>
          ),
        )}
      </div>
      <div className="ft-foot">{roots ? tally(lines) : ""}</div>
    </div>
  );
}

