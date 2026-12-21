"""Local mode: one account from this bridge's .env, checked on this machine. No Google, no Firestore, no tunnel.

The owner's words (2026-12-21): "add the login box with username and password and login will keep disabled via a
feature toggle so config can enable it with the account in config file with the password, and encryption will be
needed to cover security"; "in local I mean using localhost and without the cloudflared, without firestore, etc,...
so only local dashboard, local bridge, local credential"; "local only, I'll need a local script to run this mode".

- The .env holds LOCAL_LOGIN (on | off, the toggle; anything but "on" is off), LOCAL_USER and LOCAL_PASS_HASH. The
  password itself is never in the file: `python -m agent_bridge local-account` asks for it and writes a one-way scrypt
  hash (the owner's pick: "A. One-way hash (scrypt), set by a command"). The .env is read on every login, so the
  toggle and a new password work with no restart.
- A login gives a session of SESSION_HOURS, signed (HMAC-SHA256) with a key that stays in the OS key store, or in a
  file only this user can read when the machine has none. A new password ends every older session.
- TRIES wrong passwords within WINDOW_SECONDS lock the login for LOCK_SECONDS.
- Only this machine may ask: the Host is localhost and no proxy or tunnel header is on the request (local_request).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

from .config import REPO, data_dir, read_env, save_env_line

N, R, P = 2 ** 17, 8, 1  # scrypt cost: 128 MB and about 0.3 s a try on a desktop
MAXMEM = 2 ** 28
SESSION_HOURS = 12
TRIES, WINDOW_SECONDS, LOCK_SECONDS = 5, 15 * 60, 15 * 60
SERVICE, KEY_USER = "awesome-agent-dashboard", "local-session-key"
LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]")
PROXY_HEADERS = ("CF-Ray", "CF-Connecting-IP", "CDN-Loop", "X-Forwarded-For", "X-Forwarded-Host", "Forwarded", "Via")


class Locked(Exception):
    """Too many wrong passwords: .seconds until the next try."""

    def __init__(self, seconds: int):
        super().__init__(f"locked for {seconds} s")
        self.seconds = seconds


class Off(Exception):
    """LOCAL_LOGIN is not on, or no account is set."""


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def hash_password(password: str, n: int = N, r: int = R, p: int = P) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32, maxmem=MAXMEM)
    return f"scrypt$n={n},r={r},p={p}${_b64(salt)}${_b64(h)}"


def check_password(password: str, stored: str) -> bool:
    """True only for the password the hash was made from. A broken or foreign line is False, never an error."""
    try:
        kind, cost, salt, want = stored.split("$")
        if kind != "scrypt":
            return False
        c = dict(x.split("=") for x in cost.split(","))
        n, r, p = int(c["n"]), int(c["r"]), int(c["p"])
        if not (2 ** 14 <= n <= 2 ** 20 and 1 <= r <= 16 and 1 <= p <= 4):  # a line that asks for no work, or for all of it
            return False
        got = hashlib.scrypt(password.encode("utf-8"), salt=_unb64(salt), n=n, r=r, p=p, dklen=32, maxmem=MAXMEM)
        return hmac.compare_digest(got, _unb64(want))
    except (ValueError, KeyError, TypeError):
        return False


def local_request(headers) -> bool:
    """The request came from a browser on this machine, to this machine's own name: the Host is localhost (a page that
    points another name at 127.0.0.1 is refused) and nothing on the way added a proxy header (a tunnel does)."""
    host = (headers.get("Host") or "").strip().lower()
    name = host.split("]")[0] + "]" if host.startswith("[") else host.split(":")[0]
    return name in LOCAL_HOSTS and not any(headers.get(h) for h in PROXY_HEADERS)


def _keyring():
    try:
        import keyring
        from keyring.backends import fail

        kr = keyring.get_keyring()
        return None if isinstance(kr, fail.Keyring) else kr
    except Exception:
        return None


def session_key() -> bytes:
    """The key that signs local sessions: made once, kept in the OS key store, else in a file only this user reads."""
    kr = _keyring()
    if kr is not None:
        try:
            got = kr.get_password(SERVICE, KEY_USER)
            if not got:
                got = secrets.token_hex(32)
                kr.set_password(SERVICE, KEY_USER, got)
            return bytes.fromhex(got)
        except Exception:
            pass
    path = data_dir() / "local-session-key"
    try:
        return bytes.fromhex(path.read_text().strip())
    except (OSError, ValueError):
        got = secrets.token_hex(32)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(got)
        return bytes.fromhex(got)


def set_account(user: str, password: str, env_path: Path | None = None) -> None:
    """LOCAL_USER and LOCAL_PASS_HASH into the .env. The toggle LOCAL_LOGIN is written as off only when the file has
    none: turning the login on is the owner's own edit."""
    user = user.strip()
    if not user or any(c in user for c in "\r\n=#\"'") or len(user) > 64:
        raise ValueError("the name is 1 to 64 characters, with no quote, = or #")
    if len(password) < 8:
        raise ValueError("the password is at least 8 characters")
    path = env_path or REPO / ".env"
    if "LOCAL_LOGIN" not in read_env(path):
        save_env_line("LOCAL_LOGIN", "off", path)
    save_env_line("LOCAL_USER", user, path)
    save_env_line("LOCAL_PASS_HASH", hash_password(password), path)


class LocalAuth:
    def __init__(self, key: bytes, env_path: Path | None = None, clock=time.time):
        self.key, self.env_path, self.clock = key, env_path or REPO / ".env", clock
        self.fails: list[float] = []
        self.locked_until = 0.0
        self.lock = threading.Lock()

    def _env(self) -> tuple[bool, str, str]:
        env = read_env(self.env_path)
        return env.get("LOCAL_LOGIN", "").lower() == "on", env.get("LOCAL_USER", ""), env.get("LOCAL_PASS_HASH", "")

    def state(self) -> str:
        """on, off (the toggle), or no-account (the toggle is on and no name or hash is set)."""
        on, user, stored = self._env()
        return "off" if not on else "on" if user and stored else "no-account"

    def _sign(self, body: str, stored: str) -> str:
        # the hash is part of the key: a new password ends every session made with the old one
        return _b64(hmac.new(self.key + stored.encode(), body.encode(), hashlib.sha256).digest())

    def login(self, user: str, password: str) -> dict:
        on, want, stored = self._env()
        if not (on and want and stored):
            raise Off("local login is off")
        now = self.clock()
        with self.lock:
            if now < self.locked_until:
                raise Locked(int(self.locked_until - now) + 1)
        # the hash is always worked, whatever the name: a wrong name answers as slowly as a wrong password
        ok = check_password(password, stored) & hmac.compare_digest(user.strip().encode(), want.encode())
        with self.lock:
            if not ok:
                self.fails = [t for t in self.fails if now - t < WINDOW_SECONDS] + [now]
                if len(self.fails) >= TRIES:
                    self.fails, self.locked_until = [], now + LOCK_SECONDS
                    raise Locked(LOCK_SECONDS)
                raise PermissionError("wrong name or password")
            self.fails = []
        exp = int(now) + SESSION_HOURS * 3600
        body = _b64(json.dumps({"u": want, "exp": exp}).encode())
        return {"token": f"{body}.{self._sign(body, stored)}", "user": want, "expires": exp}

    def verify(self, token: str) -> dict:
        """The claims of a session this bridge gave, or PermissionError. No auth_time: a local session never counts as
        a fresh Google sign-in, so the risky .env keys (dataapi.py) are not written from it."""
        on, want, stored = self._env()
        if not (on and want and stored):
            raise PermissionError("local login is off")
        body, _, sig = token.partition(".")
        if not sig or not hmac.compare_digest(sig, self._sign(body, stored)):
            raise PermissionError("not a session of this bridge")
        try:
            c = json.loads(_unb64(body))
        except ValueError:
            raise PermissionError("not a session of this bridge") from None
        if c.get("u") != want or not isinstance(c.get("exp"), int) or c["exp"] <= self.clock():
            raise PermissionError("the session is over")
        return {"local": True, "user": want, "exp": c["exp"]}


class LocalSite:
    """What the file viewer's server needs in local mode: the login, and the built page's folder (dist/)."""

    def __init__(self, auth: LocalAuth, dist: Path, machine: str):
        self.auth, self.dist, self.machine = auth, Path(dist), machine

    def status(self) -> dict:
        return {"local": True, "login": self.auth.state(), "machine": self.machine, "hours": SESSION_HOURS}

    def page_file(self, url_path: str) -> Path | None:
        """The built page's file for a GET path; the page itself for a path with no file (its own routes). None when
        the page is not built."""
        root = self.dist.resolve()
        rel = url_path.lstrip("/")
        if rel:
            full = (root / rel).resolve()
            if (full == root or root in full.parents) and full.is_file():
                return full
            if "." in rel.rsplit("/", 1)[-1]:  # a missing file with an extension (an old script name) is a 404, not the page
                return None
        index = root / "index.html"
        return index if index.is_file() else None
