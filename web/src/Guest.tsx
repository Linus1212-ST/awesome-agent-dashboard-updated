// The guest page, /guest (the owner, 2026-12-08: "another sub url which no need to login ... So guest is a view only
// with the replay"; "when a senior high level (old guys) come to see, they not technically strong enough to do the
// coding or the work but I need to make impress with them"). View only, no button that acts: it plays a replay in plain
// words on the same field as the Office tab.
import { useEffect, useState } from "react";
import { onAuthStateChanged, signInWithPopup } from "firebase/auth";
import { auth, google } from "./firebase";
import { checkOwner } from "./owner";
import { GuestTown, OfficeWarm } from "./OfficeWarm";

// /guest (plan 0fc31c73 s6; the owner, 2026-12-16: "I don't want pixel anymore"): the 2.5D town, no theme pick. Same
// content rules as before (dec:677, dec:688): a visitor sees the sample town, invented by code (10 projects, 3 plans
// each); the owner, signed in, sees the real town too. Nothing is stored for guests, so nothing of the owner's is public.
type Show = "real" | "sample";
export function Guest() {
  const [who, setWho] = useState<"loading" | "owner" | "guest">("loading");
  const [error, setError] = useState("");
  const [pick, setPick] = useState<Show | null>(() => (new URLSearchParams(location.search).get("show") === "sample" ? "sample" : null));
  useEffect(() => onAuthStateChanged(auth, async (user) => setWho(user && (await checkOwner(user)) === "owner" ? "owner" : "guest")), []);
  if (who === "loading") return <main className="card">Loading</main>;
  const show: Show = who === "owner" && pick !== "sample" ? "real" : "sample";
  const choose = (id: Show) => { setPick(id); const u = new URL(location.href); u.searchParams.set("show", id); history.replaceState(null, "", u); };
  return (
    <main className="guest-page" data-guest-kind={show}>
      {who === "owner" && <nav className="g-tabs" role="tablist">{(["real", "sample"] as Show[]).map((x) => <button key={x} role="tab" aria-selected={show === x} className={show === x ? "on" : ""} onClick={() => choose(x)}>{x === "real" ? "Your town" : "Sample town"}</button>)}</nav>}
      {show === "sample" && <p className="g-sample">Sample town: invented projects, not real work. Each tower is a project, each floor a plan; a lit window is an AI agent at work.</p>}
      {show === "real" ? <OfficeWarm plans={[]} /> : <GuestTown />}
      {who !== "owner" && <p className="muted small">
        <button onClick={() => signInWithPopup(auth, google).catch((e: { code?: string; message?: string }) => setError(e.code ?? e.message ?? "unknown error"))}>Owner: sign in for your town</button>
        {error && <span className="bad"> Sign-in failed: {error}</span>}
      </p>}
    </main>
  );
}
