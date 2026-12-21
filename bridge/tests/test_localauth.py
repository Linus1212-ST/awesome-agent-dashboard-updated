"""Local mode (localauth.py): the .env account, its sessions, the lock, and the server's local routes."""

import json
import urllib.error
import urllib.request

import pytest

from agent_bridge import localauth
from agent_bridge.files import Files, serve
from agent_bridge.localauth import (LocalAuth, LocalSite, Locked, Off, check_password, hash_password, local_request,
                                    set_account)

FAST = dict(n=2 ** 14, r=8, p=1)  # the smallest cost check_password accepts: the tests stay quick


def env_file(tmp_path, login="on", user="khoa", password="correct horse"):
    path = tmp_path / ".env"
    lines = [f"LOCAL_LOGIN={login}"] if login else []
    if user:
        lines += [f"LOCAL_USER={user}", f"LOCAL_PASS_HASH={hash_password(password, **FAST)}"]
    path.write_text("\n".join(["WORK_ROOTS=", *lines]) + "\n", encoding="utf-8")
    return path


def test_hash_is_one_way_and_checks():
    h = hash_password("correct horse", **FAST)
    assert h.startswith("scrypt$n=16384,r=8,p=1$") and "correct horse" not in h
    assert check_password("correct horse", h)
    assert not check_password("correct horsf", h)
    assert hash_password("correct horse", **FAST) != h  # a new salt each time


@pytest.mark.parametrize("stored", ["", "plain", "scrypt$n=2,r=8,p=1$AAAA$AAAA", "scrypt$n=x$a$b", "md5$a$b$c",
                                    "scrypt$n=16384,r=8,p=1$!!$!!"])
def test_a_broken_hash_line_never_passes(stored):
    assert not check_password("anything", stored)


def test_set_account_writes_a_hash_and_leaves_the_toggle_off(tmp_path):  # at the real cost
    path = tmp_path / ".env"
    path.write_text("WORK_ROOTS=a=b\n", encoding="utf-8")
    set_account("khoa", "correct horse", path)
    env = localauth.read_env(path)
    assert env["LOCAL_LOGIN"] == "off" and env["LOCAL_USER"] == "khoa" and env["WORK_ROOTS"] == "a=b"
    assert "correct horse" not in path.read_text(encoding="utf-8")
    assert check_password("correct horse", env["LOCAL_PASS_HASH"])
    path.write_text(path.read_text(encoding="utf-8").replace("LOCAL_LOGIN=off", "LOCAL_LOGIN=on"), encoding="utf-8")
    set_account("khoa", "another one", path)  # the owner's toggle is kept
    assert localauth.read_env(path)["LOCAL_LOGIN"] == "on"
    for user, pw in (("", "correct horse"), ("a=b", "correct horse"), ("khoa", "short")):
        with pytest.raises(ValueError):
            set_account(user, pw, path)


def test_login_session_and_toggle(tmp_path):
    path = env_file(tmp_path)
    now = [1000.0]
    a = LocalAuth(b"k" * 32, path, clock=lambda: now[0])
    assert a.state() == "on"
    got = a.login("khoa", "correct horse")
    assert a.verify(got["token"])["user"] == "khoa" and "auth_time" not in a.verify(got["token"])
    with pytest.raises(PermissionError):
        a.login("khoa", "wrong")
    with pytest.raises(PermissionError):
        a.login("other", "correct horse")
    for bad in ("", "x.y", got["token"][:-2] + "AA", got["token"].split(".")[0]):
        with pytest.raises(PermissionError):
            a.verify(bad)
    with pytest.raises(PermissionError):  # a session signed with another key
        LocalAuth(b"z" * 32, path, clock=lambda: now[0]).verify(got["token"])
    now[0] += localauth.SESSION_HOURS * 3600 + 1
    with pytest.raises(PermissionError):
        a.verify(got["token"])
    # the toggle off: no login, and a live session stops at once, with no restart
    got = a.login("khoa", "correct horse")
    path.write_text(path.read_text(encoding="utf-8").replace("LOCAL_LOGIN=on", "LOCAL_LOGIN=off"), encoding="utf-8")
    assert a.state() == "off"
    with pytest.raises(Off):
        a.login("khoa", "correct horse")
    with pytest.raises(PermissionError):
        a.verify(got["token"])


def test_a_new_password_ends_old_sessions(tmp_path):
    path = env_file(tmp_path)
    a = LocalAuth(b"k" * 32, path)
    old = a.login("khoa", "correct horse")["token"]
    env_file(tmp_path, password="a new password")
    with pytest.raises(PermissionError):
        a.verify(old)
    assert a.verify(a.login("khoa", "a new password")["token"])


def test_no_account_and_no_toggle_are_off(tmp_path):
    assert LocalAuth(b"k" * 32, env_file(tmp_path, login="")).state() == "off"
    a = LocalAuth(b"k" * 32, env_file(tmp_path, user=""))
    assert a.state() == "no-account"
    with pytest.raises(Off):
        a.login("", "")


def test_five_wrong_tries_lock_the_login(tmp_path):
    now = [1000.0]
    a = LocalAuth(b"k" * 32, env_file(tmp_path), clock=lambda: now[0])
    for _ in range(localauth.TRIES - 1):
        with pytest.raises(PermissionError):
            a.login("khoa", "wrong")
    with pytest.raises(Locked):
        a.login("khoa", "wrong")
    with pytest.raises(Locked):  # the right password waits too
        a.login("khoa", "correct horse")
    now[0] += localauth.LOCK_SECONDS + 1
    assert a.login("khoa", "correct horse")["token"]
    # tries older than the window are forgotten
    for _ in range(localauth.TRIES - 1):
        with pytest.raises(PermissionError):
            a.login("khoa", "wrong")
    now[0] += localauth.WINDOW_SECONDS + 1
    with pytest.raises(PermissionError):
        a.login("khoa", "wrong")


@pytest.mark.parametrize("headers,ok", [
    ({"Host": "localhost:8793"}, True), ({"Host": "127.0.0.1:8793"}, True), ({"Host": "[::1]:8793"}, True),
    ({"Host": "LOCALHOST"}, True),
    ({"Host": "agent-files.example.com"}, False), ({"Host": "localhost.evil.example:8793"}, False), ({}, False),
    ({"Host": "localhost:8793", "CF-Ray": "abc"}, False), ({"Host": "localhost:8793", "X-Forwarded-For": "1.2.3.4"}, False),
])
def test_only_this_machine_may_ask(headers, ok):
    assert local_request(headers) is ok


# the server ----------------------------------------------------------------------------------------------------------
@pytest.fixture
def site(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>page</title>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("export {}", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("no", encoding="utf-8")
    path = env_file(tmp_path)
    auth = LocalAuth(b"k" * 32, path)
    work = tmp_path / "work"
    work.mkdir()
    (work / "a.txt").write_text("hello", encoding="utf-8")
    srv = serve(Files([("work", str(work))], auth.verify), [], 0, local=LocalSite(auth, dist, "box-1"))
    yield f"http://localhost:{srv.server_address[1]}", path, work
    srv.shutdown()


def call(base, path, body=None, token="", headers=None):
    h = {"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {}), **(headers or {})}
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, headers=h)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def test_the_page_and_status_come_from_the_bridge(site):
    base, _, _ = site
    s, h, b = call(base, "/")
    assert s == 200 and h["Content-Type"].startswith("text/html") and b"<title>page</title>" in b
    s, h, _ = call(base, "/assets/app.js")
    assert s == 200 and h["Content-Type"].startswith("text/javascript")
    assert call(base, "/plans/abc")[2].startswith(b"<!doctype html>")  # the page's own routes
    assert call(base, "/assets/old-name.js")[0] == 404  # a missing script is never answered with the page
    for sneaky in ("/../secret.txt", "/assets/../../secret.txt", "/%2e%2e/secret.txt"):
        s, _, b = call(base, sneaky)
        assert b != b"no"
    assert json.loads(call(base, "/local/status")[2]) == {"local": True, "login": "on", "machine": "box-1", "hours": 12}


def test_login_then_the_session_opens_the_bridge(site):
    base, path, work = site
    assert call(base, "/ticket", {"path": str(work / "a.txt")})[0] == 401
    assert call(base, "/ticket", {"path": str(work / "a.txt")}, token="made-up")[0] == 401
    s, _, b = call(base, "/local/login", {"user": "khoa", "password": "wrong"})
    assert s == 401 and b"token" not in b
    s, _, b = call(base, "/local/login", {"user": "khoa", "password": "correct horse"})
    token = json.loads(b)["token"]
    assert s == 200
    s, _, b = call(base, "/ticket", {"path": str(work / "a.txt")}, token=token)
    assert s == 200
    assert call(base, json.loads(b)["url"])[2] == b"hello"
    path.write_text(path.read_text(encoding="utf-8").replace("LOCAL_LOGIN=on", "LOCAL_LOGIN=off"), encoding="utf-8")
    assert call(base, "/local/login", {"user": "khoa", "password": "correct horse"})[0] == 403
    assert call(base, "/ticket", {"path": str(work / "a.txt")}, token=token)[0] == 401
    assert json.loads(call(base, "/local/status")[2])["login"] == "off"


def test_a_tunnel_or_another_site_cannot_log_in(site):
    base, _, _ = site
    good = {"user": "khoa", "password": "correct horse"}
    assert call(base, "/local/login", good, headers={"CF-Ray": "abc"})[0] == 404
    assert call(base, "/local/login", good, headers={"Host": "agent-files.example.com"})[0] == 404
    assert call(base, "/local/login", good, headers={"Origin": "https://evil.example"})[0] == 404
    assert call(base, "/", headers={"CF-Ray": "abc"})[0] == 404
    assert call(base, "/local/status", headers={"Host": "agent-files.example.com"})[0] == 404
    assert call(base, "/local/login", good, headers={"Origin": base})[0] == 200


def test_the_lock_answers_429(site):
    base, _, _ = site
    for _ in range(localauth.TRIES - 1):
        assert call(base, "/local/login", {"user": "khoa", "password": "wrong"})[0] == 401
    assert call(base, "/local/login", {"user": "khoa", "password": "wrong"})[0] == 429
    assert call(base, "/local/login", {"user": "khoa", "password": "correct horse"})[0] == 429


def test_a_normal_bridge_has_no_local_routes(tmp_path):
    def verify(token):
        raise PermissionError("no")

    srv = serve(Files([], verify), [], 0)
    base = f"http://localhost:{srv.server_address[1]}"
    try:
        assert call(base, "/local/login", {"user": "khoa", "password": "correct horse"})[0] == 404
        assert call(base, "/local/status")[0] == 404
        assert call(base, "/")[0] == 404
    finally:
        srv.shutdown()
