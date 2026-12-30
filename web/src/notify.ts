import { useEffect, useState } from "react";
import { deleteDoc, doc, getDoc, setDoc } from "./fs";
import { db } from "./firebase";

// Web Push on this device (the owner's choice, 2026-11-01: "do the web push"). The bridge sends a push when a run needs
// an approval and when a run ends; this page only subscribes and saves its push address to pushSubs. On iOS this works
// only in the Home Screen app (iOS 16.4 or newer).

export type PushState = "unsupported" | "home-screen" | "off" | "denied" | "on" | "no-key";

const standalone = () =>
  window.matchMedia?.("(display-mode: standalone)").matches || (navigator as { standalone?: boolean }).standalone === true;
const isIos = () => /iPhone|iPad|iPod/.test(navigator.userAgent);

const b64url = (s: string) => {
  const raw = atob((s + "=".repeat((4 - (s.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
};

async function idOf(endpoint: string) {
  const h = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(endpoint)));
  return [...h.slice(0, 10)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function current(): Promise<PushState> {
  if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window))
    return isIos() && !standalone() ? "home-screen" : "unsupported";
  const reg = await navigator.serviceWorker.getRegistration("/");
  if (await reg?.pushManager.getSubscription()) return "on";
  return Notification.permission === "denied" ? "denied" : "off";
}

// Must run from a tap: iOS asks for permission only on a user gesture.
export async function turnOn(): Promise<PushState> {
  if (Notification.permission === "denied") return "denied";
  if (Notification.permission !== "granted") {
    const answer = await Notification.requestPermission();
    if (answer !== "granted") return answer === "denied" ? "denied" : "off";
  }
  const key = (await getDoc(doc(db, "meta", "push"))).data()?.publicKey as string | undefined;
  if (!key) return "no-key";
  const reg = await navigator.serviceWorker.register("/sw.js", { scope: "/" });
  await navigator.serviceWorker.ready;
  const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64url(key) });
  const j = sub.toJSON();
  const id = await idOf(j.endpoint!);
  await setDoc(doc(db, "pushSubs", id), {
    id, kind: "webpush", endpoint: j.endpoint, keys: j.keys, device: navigator.userAgent.slice(0, 160), createdAt: new Date().toISOString(),
  });
  return "on";
}

export async function turnOff(): Promise<PushState> {
  const reg = await navigator.serviceWorker.getRegistration("/");
  const sub = await reg?.pushManager.getSubscription();
  if (!sub) return "off";
  await deleteDoc(doc(db, "pushSubs", await idOf(sub.endpoint)));
  if (!(await sub.unsubscribe())) throw new Error("The browser could not unsubscribe from push notifications.");
  return "off";
}

export function usePush(): [PushState | null, () => void, string | null, boolean] {
  const [state, setState] = useState<PushState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const refresh = () => {
      current().then((next) => {
        setState(next);
        if (next === "on" || next === "off") setError(null);
      }, (e) => { setState("unsupported"); setError(String(e?.message ?? e)); });
    };
    refresh();
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, []);
  const toggle = () => {
    if (busy) return;
    if (state === "denied") {
      setError("Notifications are blocked for this site. Allow them in your browser's site settings, then try again.");
      return;
    }
    if (state !== "on" && state !== "off") return;
    setBusy(true);
    setError(null);
    (state === "on" ? turnOff() : turnOn())
      .then(setState, (e) => setError(String(e?.message ?? e)))
      .finally(() => setBusy(false));
  };
  return [state, toggle, error, busy];
}
