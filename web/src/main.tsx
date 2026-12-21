import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { onAuthStateChanged, signInWithPopup, type User } from "firebase/auth";
import { auth, google } from "./firebase";
import { checkOwner } from "./owner";
import { localLogin, localUser, probeLocal, type LocalStatus } from "./local";
import { Dashboard } from "./Dashboard";
import { Crash } from "./Crash";
import { watchPhoneBoxes } from "./phoneBox";
import { reloadForNewDeploy } from "./reload";
import "./styles.css";
import "./ui.css";

// A page opened before a deploy still asks for the old file names of its lazy parts; the site answers those with the
// page itself (text/html), so the part cannot load (the owner, 2026-12-16: "The drawing could not start: TypeError:
// 'text/html' is not a valid JavaScript MIME type."). Load the new page once instead; a second miss within a minute
// is a real error and stays shown.
window.addEventListener("vite:preloadError", (e) => { if (reloadForNewDeploy()) e.preventDefault(); });

type State =
  | { kind: "loading" }
  | { kind: "out"; refused: boolean; error?: string }
  | { kind: "local"; status: LocalStatus } // local mode, not signed in: the name and password card
  | { kind: "in"; user: User | null }; // null: the local account

const NAME_KEY = "aad.local.name"; // the typed name is kept for the next visit; the password never is
const LOGIN_OFF = {
  off: "Local login is off. Set LOCAL_LOGIN=on in the bridge's .env, then load this page again.",
  "no-account": "No local account is set. Run: python -m agent_bridge local-account",
};

// Local mode's sign-in (the owner, 2026-12-21: "just use the username + password box and login button").
function LocalLogin({ status, onIn }: { status: LocalStatus; onIn: () => void }) {
  const [name, setName] = useState(() => localStorage.getItem(NAME_KEY) ?? "");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const off = status.login !== "on";
  const go = (e: React.FormEvent) => {
    e.preventDefault();
    if (off || busy) return;
    setBusy(true);
    setError("");
    localLogin(name, password).then(onIn, (err: Error) => {
      setPassword("");
      setError(err.message);
      setBusy(false);
    });
  };
  return (
    <main className="card">
      <h1>Agent dashboard</h1>
      <p className="muted small" data-local-box>Local mode · {status.machine}</p>
      {off && <p className="bad" data-login-off>{LOGIN_OFF[status.login as "off" | "no-account"]}</p>}
      <form className="login" onSubmit={go}>
        <label>
          <span>Username</span>
          <input name="username" autoComplete="username" autoCapitalize="none" spellCheck={false} required disabled={off} value={name}
            autoFocus={!name} onChange={(e) => { setName(e.target.value); localStorage.setItem(NAME_KEY, e.target.value); }} />
        </label>
        <label>
          <span>Password</span>
          <input name="password" type="password" autoComplete="current-password" required disabled={off} value={password}
            autoFocus={!!name} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <p className="bad" role="alert" data-login-error>{error}</p>}
        <button className="primary" type="submit" disabled={off || busy || !name || !password}>{busy ? "Checking" : "Log in"}</button>
      </form>
    </main>
  );
}

function App() {
  const [state, setState] = useState<State>({ kind: "loading" });
  useEffect(() => watchPhoneBoxes(), []); // phones: every text box fits its text, up to a share of the screen

  useEffect(() => {
    let stop = () => {};
    let gone = false;
    void probeLocal().then((local) => {
      if (gone) return;
      if (local) return setState(localUser() ? { kind: "in", user: null } : { kind: "local", status: local });
      if (!auth) return setState({ kind: "out", refused: false, error: "this build has no Firebase values; for local mode run start-local.ps1 or start-local.sh" });
      stop = onAuthStateChanged(auth, async (user) => {
        if (!user) return setState((s) => ({ kind: "out", refused: s.kind === "out" && s.refused }));
        const gate = await checkOwner(user);
        setState(gate === "owner" ? { kind: "in", user } : { kind: "out", refused: true });
      });
    });
    return () => {
      gone = true;
      stop();
    };
  }, []);

  if (state.kind === "loading") return <main className="card">Loading</main>;
  if (state.kind === "local") return <LocalLogin status={state.status} onIn={() => setState({ kind: "in", user: null })} />;
  if (state.kind === "out")
    return (
      <main className="card">
        <h1>Agent dashboard</h1>
        {state.refused && <p className="bad">This account is not allowed.</p>}
        {state.error && <p className="bad">Sign-in failed: {state.error}</p>}
        <button
          onClick={() =>
            signInWithPopup(auth, google).catch((e: { code?: string; message?: string }) =>
              setState({ kind: "out", refused: false, error: e.code ?? e.message ?? "unknown error" }),
            )
          }
        >
          Sign in with Google
        </button>
      </main>
    );
  return <Dashboard />;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Crash>
      <App />
    </Crash>
  </StrictMode>,
);
