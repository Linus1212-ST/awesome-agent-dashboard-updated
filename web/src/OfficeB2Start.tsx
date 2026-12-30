// G5 (builder 2; the owner, 2026-12-30: G5 "A. Build in the Office", "B. Office-made controls per gap"): the parts the
// Start sheet of the Office lacked against the backoffice Start form (Runs.tsx StartForm): the files a local model run
// takes (FilePicker), the projects a free session asks (AskProjects.tsx: folded on every open, the count on its head;
// the owner, 2026-12-22: "this default collapsed") and Add a work folder (AddFolder, addRoot). Drawn in the Office's look.
import { useEffect, useState } from "react";
import { addRoot } from "./data";
import { postTo, registry } from "./bridge";
import { boxFor } from "./eachBox";
import { askHead } from "./AskProjects";
import { useDraft } from "./OfficeOrch";
import "./office-b2.css";

type Listing = { folder: string; parent: string | null; entries: { name: string; path: string; dir: boolean; size?: number }[]; more?: number };
// that machine's bridge lists its work folders (bridge /list, files.py); secret files are never listed
async function listOn(machine: string, folder: string): Promise<Listing> {
  const kept = await registry();
  const list = kept.some((b) => b.name === machine) ? kept : await registry(true);
  return postTo<Listing>(boxFor(list, machine).url, "/list", { folder });
}
const kb = (n?: number) => (n == null ? "" : n < 1024 ? `${n} B` : n < 1048576 ? `${(n / 1024).toFixed(1)} KB` : `${(n / 1048576).toFixed(1)} MB`);

/** the files a local model run takes, from that bridge's work folders */
export function FilePick({ machine, picked, onChange }: { machine: string; picked: string[]; onChange: (p: string[]) => void }) {
  const [open, setOpen] = useState(false), [folder, setFolder] = useState(""), [list, setList] = useState<Listing | null>(null), [error, setError] = useState("");
  useEffect(() => {
    if (!open || !machine) return;
    let live = true; setError(""); setList(null);
    listOn(machine, folder).then((l) => live && setList(l), (e) => live && setError(String((e as Error).message ?? e)));
    return () => { live = false; };
  }, [open, machine, folder]);
  const tog = (p: string) => onChange(picked.includes(p) ? picked.filter((x) => x !== p) : [...picked, p]);
  return (
    <div className="ob2-fold2" data-part="files">
      <button className="oo-b oo-st oo-small" aria-expanded={open} data-act="files" onClick={() => setOpen(!open)}>{open ? "▾" : "▸"} Files for the model · {picked.length}</button>
      {picked.map((p) => <p key={p} className="ob2-line"><button className="oo-b oo-st oo-small" title="Take it out" onClick={() => tog(p)}>✕</button> {p}</p>)}
      {open && <div className="ob2-files">
        <p className="ob2-line">{list?.folder || "work folders"}{list && list.parent !== null && <> <button className="oo-b oo-st oo-small" onClick={() => setFolder(list.parent ?? "")}>Up</button></>}</p>
        {error && <p className="oo-bad">{error}</p>}
        {!list && !error && <p className="oo-note">Asking {machine}</p>}
        {(list?.entries ?? []).map((e) => e.dir
          ? <p key={e.path} className="ob2-line"><button className="oo-b oo-st oo-small" onClick={() => setFolder(e.path)}>{e.name} ›</button></p>
          : <label key={e.path} className="ob2-check"><input type="checkbox" checked={picked.includes(e.path)} onChange={() => tog(e.path)} /> {e.name} <em>{kb(e.size)}</em></label>)}
        {!!list?.more && <p className="oo-note">{list.more} more not shown</p>}
      </div>}
    </div>
  );
}

/** the projects a free session asks: read-only, their records go with the first message; folded on every open */
export function AskChips({ projects, picked, onChange }: { projects: { id: string; name: string }[]; picked: string[]; onChange: (ids: string[]) => void }) {
  const [open, setOpen] = useState(false);
  const rows = [...projects].sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()));
  return (
    <div className="ob2-fold2" data-part="ask-projects">
      <button className="oo-b oo-st oo-small" aria-expanded={open} data-act="ask-open" title="The session stays free: it reads these projects' records, read-only"
        onClick={() => setOpen(!open)}>{open ? "▾" : "▸"} Ask projects ({picked.length}) · {askHead(picked, projects)}</button>
      {open && <div className="ob2-chips" role="group" aria-label="Projects this session asks">
        {rows.map((p) => { const on = picked.includes(p.id); return (
          <button key={p.id} type="button" role="checkbox" aria-checked={on} data-ask={p.id} className={"oo-b oo-small " + (on ? "oo-go" : "oo-st")}
            onClick={() => onChange(on ? picked.filter((x) => x !== p.id) : [...picked, p.id])}>{p.name}</button>); })}
      </div>}
    </div>
  );
}

/** Add a work folder on a bridge: the bridge checks it (no drive root, user folder, AppData, .ssh) and adds it, no restart */
export function AddFolderPart({ machines, onAdded }: { machines: string[]; onAdded?: () => void }) {
  const [open, setOpen] = useState(false), [machine, setMachine] = useState("");
  const [name, setName] = useDraft("addfolder.name"), [path, setPath] = useDraft("addfolder.path");
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null), [busy, setBusy] = useState(false);
  const m = machines.includes(machine) ? machine : machines[0] ?? "";
  const add = async () => {
    if (!m || !name.trim() || !path.trim()) return setNote({ ok: false, text: "Pick a bridge, give a name and the whole path." });
    setBusy(true); setNote({ ok: true, text: "asking the bridge" });
    const sent = Date.now();
    try {
      await addRoot(m, name.trim(), path.trim(), (ok, why) => {
        setBusy(false); setNote({ ok, text: ok ? `Added ${why} in ${((Date.now() - sent) / 1000).toFixed(1)} s` : why });
        if (ok) { setName(""); setPath(""); onAdded?.(); }
      });
    } catch (e) { setBusy(false); setNote({ ok: false, text: String((e as { code?: string }).code ?? e) }); }
  };
  return (
    <div className="ob2-fold2" data-part="add-folder">
      <button className="oo-b oo-st oo-small" aria-expanded={open} data-act="addfolder-open" onClick={() => setOpen(!open)}>{open ? "▾" : "▸"} Add a work folder</button>
      {open && <div className="ob2-add">
        {machines.length > 1 && <select value={m} aria-label="Bridge" onChange={(e) => setMachine(e.target.value)}>{machines.map((x) => <option key={x} value={x}>{x}</option>)}</select>}
        <input type="text" value={name} placeholder="name, such as labs" aria-label="Folder name" onChange={(e) => { setName(e.target.value); setNote(null); }} />
        <input type="text" value={path} placeholder="whole path" aria-label="Whole path" title="The bridge refuses a drive root, your user folder, AppData and .ssh" onChange={(e) => { setPath(e.target.value); setNote(null); }} />
        <button className="oo-b oo-go2 oo-small" data-act="addfolder" disabled={busy} onClick={add}>Add</button>
        {note && <p className={note.ok ? "oo-note" : "oo-bad"}>{note.text}</p>}
      </div>}
    </div>
  );
}
