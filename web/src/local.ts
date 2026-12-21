// Local mode (the owner's words, 2026-12-21: "in local I mean using localhost and without the cloudflared, without
// firestore, etc,... so only local dashboard, local bridge, local credential"): the bridge started with `watch --local`
// (start-local.ps1, start-local.sh) serves this page on http://localhost and signs in its own .env account (bridge localauth.py).
// The page knows it is in local mode by asking its own address for /local/status; the hosted page never asks.
import { auth } from "./firebase";

export type LocalStatus = { local: true; login: "on" | "off" | "no-account"; machine: string; hours: number };
type Kept = { token: string; user: string; expires: number };

const KEY = "aad.local"; // this tab only (sessionStorage): a closed tab signs out
const HOSTS = ["localhost", "127.0.0.1", "[::1]"];
let status: LocalStatus | null = null;

export const isLocal = (): boolean => status !== null;
export const localMachine = (): string => status?.machine ?? "";

export async function probeLocal(): Promise<LocalStatus | null> {
  if (!HOSTS.includes(location.hostname)) return null;
  try {
    const r = await fetch("/local/status", { cache: "no-store" });
    if (!r.ok || !(r.headers.get("content-type") ?? "").includes("json")) return null; // `npm run dev` answers with the page
    const j = (await r.json()) as LocalStatus;
    status = j.local === true ? j : null;
  } catch {
    status = null;
  }
  return status;
}

function kept(): Kept | null {
  try {
    const k = JSON.parse(sessionStorage.getItem(KEY) ?? "null") as Kept | null;
    return k && k.token && k.expires * 1000 > Date.now() ? k : null;
  } catch {
    return null;
  }
}
export const localUser = (): string | null => kept()?.user ?? null;

// The name and password go to this machine's bridge only (same address as the page); the answer is a session.
export async function localLogin(user: string, password: string): Promise<void> {
  let r: Response;
  try {
    r = await fetch("/local/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user, password }) });
  } catch {
    throw new Error("The bridge does not answer: is it still running?");
  }
  const j = (await r.json().catch(() => ({}))) as Partial<Kept> & { error?: string };
  if (!r.ok || !j.token) throw new Error(j.error ?? `The bridge answered ${r.status}.`);
  sessionStorage.setItem(KEY, JSON.stringify({ token: j.token, user: j.user, expires: j.expires }));
}

export function localSignOut(): void {
  sessionStorage.removeItem(KEY);
  location.reload();
}

// The sign-in every call to a bridge carries: the local session in local mode, else the owner's Google sign-in.
export async function idToken(): Promise<string | undefined> {
  if (status) return kept()?.token;
  return auth?.currentUser?.getIdToken();
}

// A bridge refused the sign-in: in local mode the session is over (12 hours, a new password, the toggle off).
export function localRefused(): void {
  if (status && sessionStorage.getItem(KEY)) localSignOut();
}
