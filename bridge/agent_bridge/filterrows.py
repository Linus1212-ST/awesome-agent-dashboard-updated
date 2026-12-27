"""The rows the page's list filter works on (POST /usage {what: "filter", list}; web/src/filterRows.ts).

The owner, 2026-12-28: "in session and run and all list view where has search feature need to have filter feature too",
"like in session I want filter by projects", "create the dynamic multi select filter so I can filter and see what I
want to see". His picks on the preview (review d0f973cd): "A + C. Filter button and typed", "Build these fields".

A list on the page holds 10 rows at a time and a search through the data API stops at 500 (dataapi.py MAX_LIMIT), so a
filter over the rows on screen would miss the rest. One answer holds every row of the list, each with only the fields
the filter splits by and a short title: the page ticks values, counts them and picks the rows that pass, then reads the
whole records of the rows it shows by their ids. Nothing is written. Runs and inbox items come with the plans'
titles (plans: {id: title}), so a Plan value shows its name.

The project of a row: a session's is its sessionLinks row (projects.py _count); a run's and an inbox item's is the
plan's project, else its own, else its session's; "" is no project.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .projects import default_project
from .redact import redact

TITLE = 120  # characters of a row's title
LISTS = ("sessions", "runs", "inbox")


def _title(*texts) -> str:
    for t in texts:
        if isinstance(t, dict):
            t = t.get("now") or t.get("text") or ""
        t = " ".join(str(t or "").split())
        if t:
            return redact(t, TITLE)
    return ""


def filter_rows(store, what: str) -> dict:
    if what not in LISTS:
        raise ValueError("ask for the filter rows of sessions, runs or inbox")
    fallback = default_project(store)
    plans = store.find("plans", with_id=True)
    plan_pj = {str(p.get("id") or p["__id"]): str(p.get("project") or "") or fallback for p in plans}
    links = {str(r.get("id") or r["__id"]): r for r in store.find("sessionLinks", with_id=True)}

    def project(d: dict) -> str:
        return plan_pj.get(str(d.get("planId") or ""), "") or str(d.get("project") or "") or str((links.get(str(d.get("sessionId") or "")) or {}).get("project") or "")

    out = []
    if what == "sessions":
        for s in store.find("sessions", with_id=True):
            sid = str(s.get("id") or s["__id"])
            link, tokens = links.get(sid) or {}, s.get("tokens") if isinstance(s.get("tokens"), dict) else {}
            out.append({"id": sid, "t": _title(s.get("title"), s.get("firstPrompt")), "at": s.get("lastAt") or "",
                        "workType": s.get("workType") or "", "machine": s.get("machine") or "", "cwd": s.get("cwd") or "",
                        "models": sorted(s["models"]) if isinstance(s.get("models"), dict) else [], "subagents": int(s.get("subagents") or 0),
                        "costUsd": float(tokens.get("costUsd") or 0), "project": str(link.get("project") or ""),
                        "running": bool(link.get("running")), "held": bool(link.get("held")), "byHand": bool(link.get("byHand")),
                        "personal": bool(s.get("personal"))})
    elif what == "runs":
        for c in store.find("commands", with_id=True):
            out.append({"id": str(c.get("id") or c["__id"]), "t": _title(c.get("ownerText"), c.get("prompt"), c.get("headline"), c.get("action")),
                        "at": c.get("createdAt") or "", "status": c.get("status") or "", "action": c.get("action") or "",
                        "model": c.get("model") or "", "effort": c.get("effort") or "", "mode": c.get("permissionMode") or "",
                        "machine": c.get("machine") or "", "costUsd": float(c.get("costUsd") or 0), "kind": c.get("kind") or "",
                        "personal": bool(c.get("personal")), "planId": str(c.get("planId") or ""), "project": project(c)})
    else:
        for i in store.find("inbox", with_id=True):
            out.append({"id": str(i.get("id") or i["__id"]), "t": _title(i.get("title"), i.get("text")), "at": i.get("createdAt") or "",
                        "kind": i.get("kind") or "", "status": i.get("status") or "", "topic": i.get("topic") or "",
                        "machine": i.get("machine") or "", "workType": i.get("workType") or "", "planId": str(i.get("planId") or ""),
                        "project": project(i)})
    out.sort(key=lambda r: str(r["at"]), reverse=True)  # newest first, as every list
    titles = {str(p.get("id") or p["__id"]): _title(p.get("title")) for p in plans} if what != "sessions" else {}
    return {"list": what, "rows": out, "plans": titles, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
