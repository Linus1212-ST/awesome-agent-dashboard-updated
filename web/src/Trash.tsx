// The Trash (the owner, 2026-12-15: "Xoá mềm có thùng rác 7 ngày cho các bảng moneyEntries, plans, records, inbox";
// "có option xóa vĩnh viễn"): every box's trash and the money trash on Firestore, newest first. Restore puts every
// record of an entry back; Delete forever removes it now (a plan's .plan_data folder too). An entry older than 7 days
// is deleted for good by its box (dataapi.sweep) or, for money, when this view opens (moneyData.moneyTrash).
import { useEffect, useState } from "react";
import { Clamp } from "./Clamp";
import { dt } from "./fmt";
import { askEveryBox, collection, getDocs, limit, orderBy, query, useUpKey } from "./fs";
import { db } from "./firebase";
import { moneyTrash, purgeMoney, restoreMoney, type TrashEntry } from "./moneyData";

const left = (untilTs: number) => {
  const h = Math.max(0, Math.round((untilTs - Date.now() / 1000) / 3600));
  return h >= 48 ? `${Math.round(h / 24)} days left` : `${h} h left`;
};

export function TrashView() {
  const [rows, setRows] = useState<TrashEntry[] | null>(null);
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");
  const upKey = useUpKey();

  async function load() {
    setMsg("");
    const got: TrashEntry[] = [];
    const errs: string[] = [];
    try {
      const snap = await getDocs(query(collection(db, "trash"), orderBy("deletedAt", "desc"), limit(200)));
      snap.docs.forEach((d) => got.push({ ...(d.data() as TrashEntry), id: d.id, where: "box" }));
    } catch (e) {
      errs.push(`Boxes: ${String((e as Error).message ?? e)}`);
    }
    try {
      got.push(...(await moneyTrash()));
    } catch (e) {
      errs.push(`Money (Firestore): ${String((e as Error).message ?? e)}`);
    }
    got.sort((a, b) => (a.deletedAt < b.deletedAt ? 1 : -1));
    setRows(got);
    if (errs.length) setMsg(errs.join(" · "));
  }
  useEffect(() => void load(), [upKey]);

  async function act(e: TrashEntry, what: "restore" | "purge") {
    if (what === "purge" && !window.confirm(`Delete "${e.label}" (${e.count} records) forever? This cannot be undone.`)) return;
    setBusy(e.id);
    try {
      const money = e.where !== "box";
      const ok = money
        ? what === "restore" ? await restoreMoney(e.id) : (await purgeMoney(e.id), true)
        : await askEveryBox({ op: what, id: e.id });
      setMsg(ok ? (what === "restore" ? `Restored ${e.count} records of "${e.label}".` : `Deleted "${e.label}" forever.`)
        : "Not found: it was restored or deleted already.");
      await load();
    } catch (err) {
      setMsg(String((err as Error).message ?? err));
    }
    setBusy("");
  }

  return (
    <article>
      <h1>Trash</h1>
      <p className="meta">
        Deleted plans, inbox items, records (KB) and money entries stay here for 7 days, then they are deleted for good.
        {rows && ` · ${rows.length} entries`}
      </p>
      {msg && <p className="small">{msg}</p>}
      {rows === null ? (
        <p className="muted">Loading the trash…</p>
      ) : rows.length === 0 ? (
        <p className="muted">The trash is empty.</p>
      ) : (
        <ul className="list trash-list">
          {rows.map((e) => (
            <li key={e.where + e.id} className="row">
              <div className="grow">
                <div className="title">{e.label}</div>
                <div className="muted small">
                  {e.count} {e.count === 1 ? "record" : "records"} · deleted {dt(e.deletedAt)} · <b>{left(Number(e.untilTs))}</b> · {e.where}
                </div>
                <div className="small">
                  <Clamp lines={2}>{(e.paths ?? []).join(", ")}</Clamp>
                </div>
                <div className="row-btns">
                  <button disabled={!!busy} onClick={() => act(e, "restore")}>{busy === e.id ? "Working" : "Restore"}</button>
                  <button className="danger" disabled={!!busy} onClick={() => act(e, "purge")}>Delete forever</button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </article>
  );
}
