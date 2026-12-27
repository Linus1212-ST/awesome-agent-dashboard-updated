import { useEffect, useRef, useState } from "react";
import { bridgePostEach } from "./bridge";
import { db } from "./firebase";
import { collection, getDocs, query, where } from "./fs";

// The rows a bridge-backed list's filter works on (bridge filterrows.py, POST /usage {what: "filter", list}): every row
// of the list, slim. A list on the page holds 10 rows at a time, so the filter asks the bridge for them all in one
// answer, only while the filter is open or holds a pick, and again each minute so a state on screen is the state now.
export type SlimSession = { id: string; t: string; at: string; workType: string; machine: string; cwd: string; models: string[]; subagents: number;
  costUsd: number; project: string; running: boolean; held: boolean; byHand: boolean; personal: boolean };
export type SlimRun = { id: string; t: string; at: string; status: string; action: string; model: string; effort: string; mode: string; machine: string;
  costUsd: number; kind: string; personal: boolean; planId: string; project: string };
export type SlimInbox = { id: string; t: string; at: string; kind: string; status: string; topic: string; machine: string; workType: string; planId: string; project: string };
export type FilterRows<T> = { rows: T[] | null; plans: { id: string; title: string }[]; error: string; stamp: number };

const EVERY_MS = 60000;
export function useFilterRows<T extends { id: string; at: string }>(list: "sessions" | "runs" | "inbox", on: boolean): FilterRows<T> {
  const [got, setGot] = useState<FilterRows<T>>({ rows: null, plans: [], error: "", stamp: 0 });
  useEffect(() => {
    if (!on) return;
    let live = true;
    const read = () => bridgePostEach<{ rows?: T[]; plans?: Record<string, string> }>("/usage", { what: "filter", list }).then((all) => {
      if (!live) return;
      const good = all.filter((a) => Array.isArray(a.got?.rows));
      if (!good.length) {
        const why = all.map((a) => a.error ?? "").find(Boolean) ?? "";
        // a bridge that runs code older than this page does not know the question yet
        const old = /ask for claude, firestore/.test(why);
        setGot((g) => ({ ...g, error: old ? "The bridge runs older code: the filter works after the bridge restarts." : `The rows to filter did not come: ${why || "no bridge answered"}` }));
        return;
      }
      const by = new Map<string, T>();
      const plans = new Map<string, string>();
      for (const a of good) {
        for (const r of a.got?.rows ?? []) if (!by.has(r.id) || by.get(r.id)!.at < r.at) by.set(r.id, r);
        for (const [id, title] of Object.entries(a.got?.plans ?? {})) plans.set(id, title);
      }
      setGot({ rows: [...by.values()].sort((a, b) => (a.at < b.at ? 1 : a.at > b.at ? -1 : 0)), plans: [...plans].map(([id, title]) => ({ id, title: title || `plan ${id.slice(0, 8)}` })), error: "", stamp: Date.now() });
    }, (e) => { if (live) setGot((g) => ({ ...g, error: `The rows to filter did not come: ${String((e as Error).message ?? e)}` })); });
    void read();
    const t = setInterval(() => { if (!document.hidden) void read(); }, EVERY_MS);
    return () => { live = false; clearInterval(t); };
  }, [list, on]);
  return got;
}

// Every row of a small collection the page holds only a page of (plans): read once when the filter turns on, and again
// each minute while it is on.
export function useAllRows<T extends { id: string }>(coll: string, on: boolean): T[] | null {
  const [rows, setRows] = useState<T[] | null>(null);
  useEffect(() => {
    if (!on) return;
    let live = true;
    const read = () => getDocs(collection(db, coll)).then((s) => { const out: T[] = []; s.forEach((d) => out.push({ ...(d.data() as T), id: d.id })); if (live) setRows(out); }).catch(() => undefined);
    void read();
    const t = setInterval(() => { if (!document.hidden) void read(); }, EVERY_MS);
    return () => { live = false; clearInterval(t); };
  }, [coll, on]);
  return rows;
}

// The whole records of the rows on screen, by their ids (one search by the id key for the ids not read yet; all of them
// again when the slim rows are read again, so a row's state follows). Rows come back in the order of the ids.
const CHUNK = 30;
export function useRowsById<T extends { id: string }>(coll: string, ids: string[] | null, stamp: number): { rows: T[]; loading: boolean } {
  const have = useRef(new Map<string, { row: T; stamp: number }>());
  const [, draw] = useState(0);
  const [loading, setLoading] = useState(false);
  const key = (ids ?? []).join(",");
  useEffect(() => {
    if (!ids?.length) return;
    const need = ids.filter((id) => (have.current.get(id)?.stamp ?? -1) < stamp);
    if (!need.length) return;
    let live = true;
    setLoading(true);
    const chunks = Array.from({ length: Math.ceil(need.length / CHUNK) }, (_, i) => need.slice(i * CHUNK, (i + 1) * CHUNK));
    void Promise.all(chunks.map((c) => getDocs(query(collection(db, coll), where("id", "in", c))))).then((snaps) => {
      for (const s of snaps) s.forEach((d) => have.current.set(d.id, { row: { ...(d.data() as T), id: d.id }, stamp }));
      for (const id of need) if (!have.current.has(id)) have.current.set(id, { row: null as unknown as T, stamp }); // gone since the slim read
    }).catch(() => undefined).finally(() => { if (live) { setLoading(false); draw((n) => n + 1); } });
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [coll, key, stamp]);
  const rows = (ids ?? []).map((id) => have.current.get(id)?.row).filter((r): r is T => !!r);
  return { rows, loading };
}
