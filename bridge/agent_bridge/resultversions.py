"""The earlier versions of a result card, each in its own records (the owner, 2026-12-19: "the inbox message need a
versioning in the done session too, the result need to visible so user can check the log like the history but do
pagination to optimize the load"; picks "Log list, 5 per page", note "use the list but only load title, the body will
load only when clicked", and "Own records, loaded on open").

  inboxVersions/<item id>-v<n>       the log row: itemId, n, at, title, status, verdict, answer, sessionId (small;
                                     the Done section reads 5 at a time, newest first)
  inboxVersionBodies/<item id>-v<n>  the work: text, files, changes, written, report (read when its row is opened)

The card keeps only its newest version and its number; no version is cut (the card used to keep the last 20)."""

from __future__ import annotations

HEADS, BODIES = "inboxVersions", "inboxVersionBodies"
HEAD_KEYS = ("title", "status", "verdict", "answer", "sessionId")
BODY_KEYS = ("text", "files", "changes", "written", "report", "deliveredAt", "deliveredVia")


def vid(item_id: str, n: int) -> str:
    return f"{item_id}-v{int(n)}"


def save(store, item_id: str, v: dict) -> None:
    """One version as its log row and its body; v holds n, at and the kept fields of the card at that version."""
    n, key = int(v.get("n") or 1), vid(item_id, int(v.get("n") or 1))
    store.put_many({
        f"{HEADS}/{key}": {"id": key, "itemId": item_id, "n": n, "at": v.get("at") or "", **{k: v.get(k) for k in HEAD_KEYS}},
        f"{BODIES}/{key}": {"id": key, "itemId": item_id, "n": n, **{k: v.get(k) for k in BODY_KEYS}},
    })


def move_out(store, item: dict) -> int:
    """A card that still carries a versions list (written before 2026-12-19) gets each one as its own records, then
    drops the list. Returns the card's own version number.

    The old list was oldest first, but its numbers stuck once it reached its 20 cap (n = len + 1 = 21, so several
    rows say v22 and the card says v22 for ever): the rows are numbered again in order from the first one, and the
    card gets the number after the last."""
    item = store.get(f"inbox/{item['id']}") or item  # read again: an edit may have moved it since the list was read
    vs = [v for v in item.get("versions") or [] if isinstance(v, dict)]
    first = int(vs[0].get("n") or 1) if vs else 0
    for i, v in enumerate(vs):
        save(store, item["id"], {**v, "n": first + i})
    own = max(int(item.get("version") or 1), first + len(vs)) if vs else int(item.get("version") or 1)
    if item.get("versions") is not None:
        store.update(f"inbox/{item['id']}", {"versions": None, **({"version": own} if vs else {})})
    return own


def move_all(store) -> dict:
    """Every result card that still carries a versions list, moved (at bridge start)."""
    cards = [i for i in store.where("inbox", "kind", "result") if i.get("versions")]
    moved = sum(len(i["versions"]) for i in cards)
    for i in cards:
        move_out(store, i)
    return {"cards": len(cards), "versions": moved}


def heads(store, item_id: str) -> list[dict]:
    """The log rows of one card, newest first."""
    return sorted(store.where(HEADS, "itemId", item_id), key=lambda r: -int(r.get("n") or 0))


def body(store, item_id: str, n: int) -> dict | None:
    return store.get(f"{BODIES}/{vid(item_id, n)}")
