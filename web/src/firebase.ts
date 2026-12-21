import { initializeApp } from "firebase/app";
import { getAuth, GoogleAuthProvider, type Auth } from "firebase/auth";
import { initializeFirestore, persistentLocalCache, persistentMultipleTabManager, type Firestore } from "firebase/firestore";

// Public config by design: the Firestore rules are the lock. The owner's email is never in the web build.
// A build with no Firebase values (a local-only install, local.ts) makes no Firebase app: auth and db are then empty
// and nothing in local mode reads them.
const has = !!import.meta.env.VITE_FIREBASE_API_KEY;
const app = !has ? null : initializeApp({
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
});

export const auth = (app ? getAuth(app) : null) as Auth;
// The persistent cache (IndexedDB), shared by every open tab (the owner's words, 2026-11-13: "build the cache too"): one
// tab's listeners feed all tabs, and a reload or a return re-reads only the documents that changed since the cache
// saw them. The home-screen app keeps it too. Show more pages still read from the server.
export const db = (app ? initializeFirestore(app, { localCache: persistentLocalCache({ tabManager: persistentMultipleTabManager() }) }) : null) as Firestore;

// Google is the only sign-in this page offers.
export const google = new GoogleAuthProvider();
google.setCustomParameters({ prompt: "select_account" });
