"""The question inside a KB record (the owner, 2026-12-29: "the knowledge base currently only save my answer without
the question, improve it by save the question inside so next time query can understand what is the question and what
is my answer, think about if two question is the same then what happen, if I change my answer in two questions then
what happen, and how to keep the context of the question (like 1 same question can ask for 2 or 3 different things)").

A record that names an answered inbox question (its id, whole or its first 8 letters or more, in the record's text,
words or source) gets that question copied in as `ask`: the question's id, title, whole text, every option, what it
was asked about (plan, review, session), the owner's pick and note, the date. The inbox item stays the source; the
copy makes the record readable alone, and it stays when the inbox item goes to the trash.

The owner's four picks (question batch 82f2d572f63e400baecd, 2026-12-29):
- "A. Same text + same about (Recommended)": two questions are the same question only when their text is the same and
  they were asked about the same thing: the same plan, else the same review card, else the same session (`key`).
- "A. One record, each ask listed (Recommended)": the same question answered again with the same answer makes no second
  record: the first record lists each ask (`asks`: question id, date, pick, note, and what each writer said of it).
- "B. Newest wins + tell you": the same question answered another way: the record takes the newest answer (`now`, the
  record's text gets a new version), the older answer stays inside (`before`), and one inbox note names the old and the
  new answer. `back` puts the older answer back (record_edit with note "answer back" and the owner's words).
- "A. Fill the 340, list first (Recommended)": `python -m agent_bridge.asks plan <database>` lists what every stored
  record would get and writes nothing; `fill <database>` writes it.

Only a decision (dec) that quotes the owner's pick or note joins another record; any other record that names a
question gets the question to read and joins nothing. A record that names several questions gets the first as `ask`
and the others as `askMore`, and joins nothing. No lookup key and no search by a new field: the records of one type
are read and matched here, so the database's lookup (lookup.py) does not change.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys

HEX = re.compile(r"\b[0-9a-f]{8,32}\b")
ID_LEN = 20  # an inbox item's id (inbox.py post)
BACK = "answer back"


def norm(s) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", str(s or "").lower()).split())


def answered(item: dict | None) -> bool:
    a = (item or {}).get("answer") or {}
    return bool(item) and item.get("kind") == "question" and not item.get("withdrawn") and bool(
        str(a.get("choice") or "").strip() or str(a.get("text") or "").strip())


def named(store, blob: str, questions: list[dict] | None = None) -> list[dict]:
    """The answered questions a text names, in the order it names them. A whole id is read by its id; a short one
    (8 letters or more) must be the start of exactly one question's id."""
    out, seen, short = [], set(), []
    for h in dict.fromkeys(HEX.findall(blob or "")):
        if len(h) == ID_LEN and questions is None:
            it = store.get(f"inbox/{h}")
            if answered(it) and h not in seen:
                seen.add(h)
                out.append((blob.index(h), it))
        elif len(h) <= ID_LEN:
            short.append(h)
    if short:
        qs = questions if questions is not None else store.find("inbox", [("kind", "EQUAL", "question")])
        for h in short:
            hits = [q for q in qs if str(q.get("id") or "").startswith(h) and answered(q)]
            if len(hits) == 1 and hits[0]["id"] not in seen:
                seen.add(hits[0]["id"])
                out.append((blob.index(h), hits[0]))
    return [it for _, it in sorted(out, key=lambda x: x[0])]


def about_of(item: dict) -> dict:
    return {k: v for k, v in (("plan", str(item.get("planId") or "")), ("review", str(item.get("reviewId") or "")),
                              ("session", str(item.get("sessionId") or ""))) if v}


def key_of_item(item: dict) -> str:
    """The same question: the same text, asked about the same plan, else the same review card, else in the same
    session."""
    a = about_of(item)
    where = ("plan " + a["plan"]) if a.get("plan") else ("review " + a["review"]) if a.get("review") else ("session " + a.get("session", ""))
    text = norm(item.get("text")) or norm(item.get("title"))
    return hashlib.sha256((text + "\x00" + where).encode("utf-8")).hexdigest()[:16]


def entry_of(item: dict) -> dict:
    a = item.get("answer") or {}
    return {"item": item["id"], "at": str(a.get("at") or item.get("createdAt") or ""), "choice": str(a.get("choice") or "").strip(),
            "note": str(a.get("text") or "").strip(), "said": []}


def lite(item: dict) -> dict:
    """The question as a record keeps it: whole text, every option with its one line, the pick and the note."""
    opts = [{k: str(o.get(k) or "") for k in ("label", "detail") if o.get(k)} for o in item.get("options") or [] if isinstance(o, dict)]
    rec = item.get("recommended")
    e = entry_of(item)
    return {"item": item["id"], "title": str(item.get("title") or ""), "question": str(item.get("text") or ""), "options": opts,
            "recommended": opts[rec].get("label", "") if isinstance(rec, int) and 0 <= rec < len(opts) else "",
            "about": about_of(item), "askedAt": str(item.get("createdAt") or ""), "choice": e["choice"], "note": e["note"], "at": e["at"]}


def block(item: dict, key: str = "") -> dict:
    q = lite(item)
    e = entry_of(item)
    return {"key": key, **{k: q[k] for k in ("item", "title", "question", "options", "recommended", "about", "askedAt")},
            "now": e, "before": [], "asks": [e]}


def same_answer(a: dict, b: dict) -> bool:
    return norm(a.get("choice")) == norm(b.get("choice")) and norm(a.get("note")) == norm(b.get("note"))


def quotes(item: dict, blob: str) -> bool:
    """True when the record's own text holds the owner's pick or note: it is a record of that answer, not a record
    that only mentions the question."""
    e, b = entry_of(item), norm(blob)
    return bool((e["choice"] and norm(e["choice"]) in b) or (e["note"] and norm(e["note"])[:60] in b))


def said_of(text: str, words: str, source: str, by: str, at: str, rid: str = "") -> dict:
    return {k: v for k, v in (("text", text), ("words", words), ("source", source), ("by", by), ("at", at), ("was", rid)) if v}


def answer_line(e: dict) -> str:
    return (e.get("choice") or "") + ("; note: " if e.get("choice") and e.get("note") else "") + (e.get("note") or "")


def absorb(ex: dict, item: dict, said: dict, at: str, by: str) -> str:
    """One more record of the same question goes into the record that holds it (ex, changed in place). Returns what
    happened: "written again" (the same ask), "asked again" (another ask, the same answer), "changed" (another
    answer that is newer: it is now the record's answer), "older answer" (another answer that is older)."""
    ask, e = ex["ask"], entry_of(item)
    old = next((x for x in ask["asks"] if x.get("item") == e["item"]), None)
    if old:
        old.setdefault("said", []).append(said)
        return "written again"
    e["said"] = [said]
    ask["asks"].append(e)
    ask["asks"].sort(key=lambda x: x.get("at") or "")
    now = ask["now"]
    if same_answer(now, e):
        return "asked again"
    if (e["at"] or "") < (now.get("at") or ""):
        ask["before"] = sorted(ask["before"] + [{k: e[k] for k in ("item", "at", "choice", "note")}], key=lambda x: x.get("at") or "")
        return "older answer"
    ask["before"] = ask["before"] + [{k: now.get(k, "") for k in ("item", "at", "choice", "note")}]
    ask["now"] = e
    q = lite(item)  # the newest ask's wording of the options and its id lead the record
    ask.update(item=q["item"], options=q["options"], recommended=q["recommended"], askedAt=q["askedAt"])
    text, words = said.get("text") or ex["text"], said.get("words") or ex.get("words", "")
    vers = ex.get("versions") or []
    ex["versions"] = vers + [{"v": len(vers) + 1, "text": text, "words": words, "at": at, "by": by,
                              "note": f"the owner changed the answer: before \"{answer_line(now)}\", now \"{answer_line(e)}\""}]
    ex.update(text=text, title=text.split("\n")[0][:200], words=words)
    return "changed"


def place(rec, type_: str, text: str, words: str, source: str, at: str, extra: dict | None = None,
          questions: list[dict] | None = None, rows: list[dict] | None = None):
    """Called for a new record before it is stored. Returns (fields to add to the new record, "") when it stays its
    own record, or ({}, the id of the record it went into) when it is one more record of a question a record holds."""
    blob = " ".join((text or "", words or "", source or ""))
    items = named(rec.store, blob, questions)
    if not items:
        return {}, ""
    if len(items) > 1 or type_ != "dec" or not quotes(items[0], blob):
        return {"ask": block(items[0]), **({"askMore": [lite(i) for i in items[1:]]} if len(items) > 1 else {})}, ""
    item, key = items[0], key_of_item(items[0])
    held = sorted((r for r in (rows if rows is not None else rec.all("dec"))
                   if (r.get("ask") or {}).get("key") == key and r.get("status") == "active"), key=lambda r: r.get("n", 0))
    if not held:
        b = block(item, key)
        b["now"]["said"] = [said_of(text, words, source, rec.by, at)]
        return {"ask": b}, ""
    ex = held[0]
    before = dict(ex["ask"]["now"])
    what = absorb(ex, item, said_of(text, words, source, rec.by, at), at, rec.by)
    fields = {"ask": ex["ask"], "updatedAt": at}
    if (extra or {}).get("importKey"):  # the import never reads this log row again (records.py import_feedback)
        fields["importKeys"] = list(dict.fromkeys((ex.get("importKeys") or []) + [extra["importKey"]]))
    if what == "changed":
        fields.update({k: ex[k] for k in ("text", "title", "words", "versions")})
    rec.store.update(f"records/{ex['id']}", fields)
    if what == "changed":
        rec._vec(ex["id"], ex["text"], ex.get("words", ""), ex["ask"])
        if rec.notify:
            try:
                rec.notify(ex, before, ex["ask"]["now"])
            except Exception as e:  # noqa: BLE001: the note is a courtesy; the record is right without it
                rec.store.update(f"records/{ex['id']}", {"askNoteError": f"{type(e).__name__}: {str(e)[:200]}"})
    rec.last = f"{ex['id']} already holds this question ({what}); nothing new was made"
    return {}, ex["id"]


def back(rec, rid: str, words: str) -> int:
    """The owner takes a changed answer back: the answer before becomes the record's answer again, the taken-back one
    goes to `before`. A new version with the owner's words; the text is the text the older answer was written with."""
    r = rec.get(rid)
    ask = (r or {}).get("ask") or {}
    if not ask.get("before"):
        raise ValueError(f"{rid} holds no earlier answer to put back")
    if not (words or "").strip():
        raise ValueError(f"{rid}: putting an answer back needs the owner's words for it (words=...)")
    old, now = ask["before"][-1], ask["now"]
    full = next((x for x in ask["asks"] if x.get("item") == old.get("item")), None) or dict(old, said=[])
    said = (full.get("said") or [{}])[0]
    text = said.get("text") or next((v["text"] for v in reversed(r.get("versions") or [])
                                     if v["text"] != r["text"]), r["text"])
    ask["before"] = ask["before"][:-1] + [{k: now.get(k, "") for k in ("item", "at", "choice", "note")}]
    ask["now"] = full
    from .records import now_iso
    at, vers = now_iso(), r.get("versions") or []
    ver = {"v": len(vers) + 1, "text": text, "words": words, "at": at, "by": rec.by,
           "note": f"the owner put the answer back: \"{answer_line(full)}\" (not \"{answer_line(now)}\")"}
    rec.store.update(f"records/{rid}", {"ask": ask, "text": text, "title": text.split("\n")[0][:200], "words": words,
                                        "versions": vers + [ver], "updatedAt": at})
    rec._vec(rid, text, words, ask)
    return ver["v"]


# -- reading -----------------------------------------------------------------------------------------------------------
def read_text(r: dict) -> str:
    """The question and the answer as searched words: the title, the question, the option labels, the answers."""
    ask = (r or {}).get("ask")
    if not ask:
        return ""
    more = " ".join(f"{m.get('title', '')} {m.get('question', '')} {m.get('choice', '')} {m.get('note', '')}" for m in r.get("askMore") or [])
    return " ".join(x for x in (ask.get("title", ""), ask.get("question", ""), " / ".join(o.get("label", "") for o in ask.get("options") or []),
                                answer_line(ask.get("now") or {}), more) if x).strip()


def vec_words(r: dict) -> str:
    """What goes into a record's search vector beside its text: the owner's words, then the question's title and
    text (records.py vec_text)."""
    ask = (r or {}).get("ask") or {}
    q = " ".join(x for x in (ask.get("title", ""), ask.get("question", "")) if x)[:1500]
    return ((r.get("words") or "").strip() + ("\n" if (r.get("words") or "").strip() and q else "") + q).strip()


def short(r: dict, cut: int = 500) -> dict | None:
    """The question and answer of a record for a search row (record_query): the question, the options, the answer
    now, each answer before, how many times it was asked. The whole block is in the record itself (id=...)."""
    ask = (r or {}).get("ask")
    if not ask:
        return None
    out = {"question": (ask.get("title", "") + ": " if ask.get("title") else "") + (ask.get("question") or "")[:cut],
           "options": [o.get("label", "") for o in ask.get("options") or []], "about": ask.get("about") or {},
           "answer": answer_line(ask.get("now") or {}), "answeredAt": (ask.get("now") or {}).get("at", ""),
           "asked": len(ask.get("asks") or []), "questionId": ask.get("item", "")}
    if ask.get("before"):
        out["before"] = [f"{b.get('at', '')[:10]}: {answer_line(b)}" for b in ask["before"]]
    if not ask.get("key"):
        out["note"] = "this record names the question; it may not be the record of its answer"
    if r.get("askMore"):
        out["more"] = [{"question": m.get("title", ""), "answer": answer_line(m), "questionId": m.get("item", "")} for m in r["askMore"]]
    return out


def line(r: dict) -> str:
    """One short piece for a run's KB line: the question's title and the answer now, and that it changed."""
    ask = (r or {}).get("ask")
    if not ask or not ask.get("key"):
        return ""
    was = f"; before \"{answer_line(ask['before'][-1])[:80]}\"" if ask.get("before") else ""
    return f" (question \"{(ask.get('title') or ask.get('question') or '')[:100]}\": the owner answered \"{answer_line(ask['now'])[:120]}\"{was})"


# -- the inbox note of a changed answer ---------------------------------------------------------------------------------
def note_text(r: dict, old: dict, new: dict) -> tuple[str, str]:
    ask = r["ask"]
    title = f"KB: your answer changed on \"{(ask.get('title') or ask.get('question') or '')[:80]}\""
    where = ", ".join(f"{k} {v}" for k, v in (ask.get("about") or {}).items() if k != "session") or "no plan, no review"
    body = "\n".join([
        f"- Record: {r['id']}",
        f"- Question: {ask.get('title', '')}",
        f"- Asked about: {where}",
        f"- Before ({str(old.get('at', ''))[:10]}, question {old.get('item', '')}): \"{answer_line(old)}\"",
        f"- Now ({str(new.get('at', ''))[:10]}, question {new.get('item', '')}): \"{answer_line(new)}\"",
        "- The knowledge base now gives the new answer; the old one stays inside the record as \"before\".",
        f"- A slip: tell any session \"put the answer of {r['id']} back\" (it calls record_edit with note \"{BACK}\" and your words).",
        "", "The question, whole:", "", ask.get("question", "")])
    return title, body


def teller(store):
    """The way a changed answer reaches the owner: one result card, posted by the bridge's own inbox code."""
    def tell(r: dict, old: dict, new: dict) -> str:
        from pathlib import Path

        from .config import Config
        from .inbox import Inbox
        from .push import pusher
        cfg = Config.load()
        title, body = note_text(r, old, new)
        item_id, _ = Inbox(store, cfg.machine, cfg.roots, "kb-answers", str(Path.home()),
                           pusher(store, cfg.owner_email)).result(title, body, new=True)
        return item_id
    return tell


# -- the stored records (the owner's pick "A. Fill the 340, list first") ------------------------------------------------
def plan_fill(records: list[dict], questions: list[dict], at: str) -> tuple[list[dict], dict[str, dict]]:
    """What every stored record with no question would get, computed in memory: (rows for the owner's list, the
    changed records by id). Records are taken oldest answer first, so a later answer is the changed one. A record
    that joins another keeps everything it holds and gets the status duplicate with a link, as any duplicate."""
    class _Mem:
        by, notify, last = "fill", None, ""

        def __init__(self):
            self.store = self

        def get(self, path):
            return None

        def find(self, *a, **k):
            return questions

        def update(self, path, fields):
            pass

        def _vec(self, *a):
            pass

    mem, rows, changed = _Mem(), [], {}
    live = {r["id"]: r for r in records}
    todo = []
    for r in records:
        if r.get("ask") or r.get("status") in ("duplicate", "superseded"):
            continue
        items = named(mem, " ".join((r.get("text") or "", r.get("words") or "", r.get("source") or "")), questions)
        if items:
            todo.append(((items[0].get("answer") or {}).get("at") or "", r.get("n", 0), r))
    for _, _, r in sorted(todo, key=lambda x: (x[0], x[1])):
        decs = [x for x in live.values() if x.get("type") == "dec"]
        fields, into = place(mem, r["type"], r.get("text", ""), r.get("words", ""), r.get("source", ""),
                             r.get("createdAt") or at, None, questions, decs)
        if into:
            ex = live[into]
            for a in ex["ask"]["asks"]:
                for s in a.get("said") or []:
                    if s.get("by") == "fill" and s.get("text") == r.get("text") and not s.get("was"):
                        s.update(by=r.get("by", ""), was=r["id"])
            ex["links"] = {**(ex.get("links") or {}), "duplicates": (ex.get("links") or {}).get("duplicates", []) + [r["id"]]}
            ex["updatedAt"] = at
            if r.get("importKey"):  # the log row this record came from is never imported again (records.py import_feedback)
                ex["importKeys"] = list(dict.fromkeys((ex.get("importKeys") or []) + [r["importKey"]]))
            r.update(status="duplicate", links={**(r.get("links") or {}), "duplicateOf": into}, updatedAt=at)
            changed[into], changed[r["id"]] = ex, r
            what = mem.last.split("(")[1].split(")")[0]
            rows.append({"record": r["id"], "action": f"joins {into} ({what})", "question": ex["ask"].get("title", ""),
                         "answer": answer_line(next(a for a in ex["ask"]["asks"] if any(s.get("was") == r["id"] for s in a.get("said") or []))),
                         "item": ex["ask"]["item"], "text": r.get("text", "")})
            continue
        ask = fields["ask"]
        for s in ask["now"].get("said") or []:
            s.update(by=r.get("by", ""))
        r.update(fields, updatedAt=at)
        changed[r["id"]] = r
        more = len(fields.get("askMore") or [])
        rows.append({"record": r["id"], "action": "gets its question" + (f" and {more} more it names" if more else "") if ask.get("key")
                     else "gets the question to read" + (f" and {more} more it names" if more else ""),
                     "question": ask.get("title", ""), "answer": answer_line(ask["now"]), "item": ask["item"], "text": r.get("text", "")})
    return rows, changed


def main(argv: list[str]) -> int:
    """python -m agent_bridge.asks plan <database> [out.json]: the list, nothing written.
    python -m agent_bridge.asks fill <database>: writes it (the changed records, then their search vectors)."""
    if len(argv) < 2 or argv[0] not in ("plan", "fill"):
        print(main.__doc__)
        return 2
    from pathlib import Path

    from .localdb import LocalStore
    from .records import Records, now_iso
    rec = Records(LocalStore(Path(argv[1])), by="fill")
    records = rec.all()
    questions = rec.store.find("inbox", [("kind", "EQUAL", "question")])
    rows, changed = plan_fill(records, questions, now_iso())
    count: dict[str, int] = {}
    for x in rows:
        k = re.sub(r"dec:\d+", "a record", x["action"])
        count[k] = count.get(k, 0) + 1
    print(f"records {len(records)}, answered questions {sum(1 for q in questions if answered(q))}, records that change {len(changed)}")
    for k, n in sorted(count.items(), key=lambda kv: -kv[1]):
        print(f"  {n:5d}  {k}")
    if argv[0] == "plan":
        if len(argv) > 2:
            Path(argv[2]).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"list written: {argv[2]} ({len(rows)} rows)")
        return 0
    rec.store.put_many({f"records/{rid}": {k: v for k, v in r.items() if not k.startswith("__")} for rid, r in changed.items()})
    print(f"written: {len(changed)} records; embedded again: {rec.reindex()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
