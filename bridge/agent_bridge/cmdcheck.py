"""The parse check of the money and delete gate (the owner, 2026-12-23: "can do an AST check or something like that
idea?", then "So I need the text gate check and the AST check build up now. When done push it").

The text gate (dangerhook.py) searches its patterns in the command as it is written. A command can hide a listed
word from that search: quotes inside the word (r""m), a backslash (\\rm), a full path (/bin/rm), a variable
(X=rm; $X), a wrapper (bash -c, eval, env), a script file, or Python code that reaches the call by another name
(from os import remove as r). This module reads the command's structure instead and gives the same rules what the
shell or Python would really run. It adds asks; it never takes one away, and it holds no list of its own:

- Shell (Bash, job_start): the command is split into simple commands (shlex, operators kept). In each one quotes are
  removed, variables set in the same command are filled in, a leading path is cut to the program's name and wrappers
  (sudo, env, command, nohup, time, timeout, xargs, exec) are stepped over; the rules are searched in that plain form.
  A command given as text is read the same way, 3 levels deep: bash/sh/zsh -c, eval, ssh's command, $(...) and
  backticks, and a here-document.
- PowerShell: backticks inside words are removed and the rules searched again; -EncodedCommand is decoded and read.
- Python (python -c, a here-document to python or to a .py file, a .py file the command runs): the code is parsed
  (ast). Names are followed through imports and aliases; a call that the list's "deletes files (code)" rule names
  (os.remove, os.unlink, os.rmdir, os.removedirs, shutil.rmtree, any .unlink() .rmdir() .rmtree()) asks. A shell
  command given as a text to os.system, os.popen or subprocess.* is read as a shell command.
- A script file the command runs (python x.py, bash x.sh, ./x.sh, source x, node x.js, pwsh -File x.ps1), when it
  exists and is under MAX_FILE bytes: a .py file is parsed, any other one gets the text rules.
- What no reader can know before the run asks with that reason: a command name that is a variable or a substitution
  with no value in the command, eval of a variable, text decoded and piped into a shell (base64 -d | sh), Invoke-
  Expression, and in Python exec/eval of a value, getattr on os or shutil with a built name, __import__ of a built
  name.

Limits, said plainly: a value made at run time (a path read from a file, a name from the network) is not seen; a
script file that does not exist yet when the hook runs is read only if the same command writes it by a here-document;
only Python is parsed as code, other languages get the text rules. Standard library only; any error here gives no
answer, so the text gate decides alone.
"""

from __future__ import annotations

import ast
import base64
import os
import re
import shlex
from pathlib import Path

MAX_FILE = 1_000_000  # bytes of a script file that is read
MAX_DEPTH = 3
WRAPPERS = {"sudo", "env", "command", "nohup", "time", "exec", "builtin", "nice", "stdbuf", "winpty",
            "do", "then", "else", "elif", "if", "while", "until", "!", "{"}  # and the shell's own words before a command
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
PYTHONS = re.compile(r"^(python[\d.]*|py|pypy[\d.]*)(\.exe)?$", re.I)
PWSH = re.compile(r"^(pwsh|powershell)(\.exe)?$", re.I)
OPS = {";", "&&", "||", "|", "&", "|&", "(", ")", "{", "}", "\n", ";;"}
SCRIPT_EXT = (".sh", ".bash", ".ps1", ".js", ".mjs", ".cjs", ".ts", ".bat", ".cmd", ".pl", ".rb")
SHELL_EXT = (".sh", ".bash", ".ps1", ".bat", ".cmd", "")  # files whose words are commands; "" is no extension
# the rule that lists command words (rm, del, rd): in a code file (.js, .rb) those are names, not commands, so that
# one rule is searched only in shell files; the hook names it, this module holds no list
WORD_RULES = {"deletes files"}
_VAR = re.compile(r"\$(\w+)|\$\{(\w+)\}")
_SUBST = re.compile(r"\$\(|`")
_HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)", re.S)
_ASSIGN = re.compile(r"^(\w+)=(.*)$", re.S)

# Python calls the list's "deletes files (code)" rule names, as (module, name); and method names that delete on any
# object. remove alone is not here: list.remove and set.remove are not deletes.
PY_CALLS = {("os", "remove"), ("os", "unlink"), ("os", "rmdir"), ("os", "removedirs"), ("shutil", "rmtree")}
PY_METHODS = {"unlink", "rmdir", "rmtree", "removedirs"}
PY_SHELL = {("os", "system"), ("os", "popen"), ("subprocess", "run"), ("subprocess", "call"), ("subprocess", "Popen"),
            ("subprocess", "check_call"), ("subprocess", "check_output"), ("subprocess", "getoutput"),
            ("subprocess", "getstatusoutput")}
PY_GUARDED = {"os", "shutil", "subprocess", "pathlib"}


class Found(list):
    """The reasons, each once, in the order found."""

    def add(self, why: str) -> None:
        if why not in self:
            self.append(why)


def _rules_hit(text: str, rules, out: Found, where: str = "") -> None:
    for why, rx in rules:
        m = rx.search(text)
        if m:
            out.add(f"{why}: {m.group(0).strip()[:60]}{where}")


# ---- Python ----------------------------------------------------------------------------------------------------
def _dotted(node, names: dict) -> tuple[str, str] | None:
    """(module, name) a call's function stands for, through the imports and aliases seen; None when not known."""
    if isinstance(node, ast.Name):
        v = names.get(node.id)
        return v if isinstance(v, tuple) else None
    if isinstance(node, ast.Attribute):
        base = node.value
        if isinstance(base, ast.Name) and isinstance(names.get(base.id), str):
            return names[base.id], node.attr
        if isinstance(base, ast.Attribute) and isinstance(base.value, ast.Name) and names.get(base.value.id) == "os" \
                and base.attr == "path":
            return "os.path", node.attr
        if isinstance(base, ast.Call) and isinstance(base.func, ast.Name) and base.func.id == "__import__" and base.args \
                and _const(base.args[0]) is not None:
            return _const(base.args[0]).split(".")[0], node.attr
    return None


def _const(node) -> str | None:
    """A text the code writes in pieces, put together: "a" + "b", an f-string of fixed parts, "".join([...])."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _const(node.left), _const(node.right)
        return left + right if left is not None and right is not None else None
    if isinstance(node, ast.JoinedStr):
        parts = [_const(v.value if isinstance(v, ast.FormattedValue) else v) for v in node.values]
        return "".join(parts) if all(x is not None for x in parts) else None
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "join" and len(node.args) == 1 \
            and isinstance(node.args[0], (ast.List, ast.Tuple)):
        sep, parts = _const(node.func.value), [_const(e) for e in node.args[0].elts]
        return sep.join(parts) if sep is not None and all(x is not None for x in parts) else None
    return None


def _literal(node) -> str | None:
    """A command given to os.system or subprocess as one text or as a list of texts, as a shell line."""
    one = _const(node)
    if one is not None:
        return one
    if isinstance(node, (ast.List, ast.Tuple)) and node.elts:
        parts = [_const(e) for e in node.elts]
        if all(x is not None for x in parts):
            return " ".join(shlex.quote(x) for x in parts)
    return None


def python_code(code: str, rules, out: Found, depth: int = 0, where: str = "") -> None:
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return
    names: dict = {}  # a local name -> a module's name (str) or (module, function)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                names[a.asname or a.name.split(".")[0]] = a.name.split(".")[0] if not a.asname else a.name
        elif isinstance(n, ast.ImportFrom) and n.module:
            for a in n.names:
                names[a.asname or a.name] = (n.module.split(".")[0], a.name)
    for n in ast.walk(tree):  # x = os.remove, rm = shutil.rmtree, o = os
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            got = _dotted(n.value, names)
            if got:
                names[n.targets[0].id] = got
            elif isinstance(n.value, ast.Name) and n.value.id in names:
                names[n.targets[0].id] = names[n.value.id]
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        got = _dotted(f, names)
        if got in PY_CALLS:
            out.add(f"deletes files (code): {got[0]}.{got[1]}(){where}")
        elif isinstance(f, ast.Attribute) and f.attr in PY_METHODS:
            out.add(f"deletes files (code): .{f.attr}(){where}")
        elif got in PY_SHELL and n.args:
            text = _literal(n.args[0])
            if text is not None:
                shell(text, rules, out, depth + 1, where)
        elif isinstance(f, ast.Name) and f.id in ("exec", "eval") and f.id not in names and n.args:
            code_text = _const(n.args[0])
            if code_text is not None:
                python_code(code_text, rules, out, depth + 1, where)
            elif not isinstance(n.args[0], ast.Constant):
                out.add(f"runs code built at run time: {f.id}(){where}")
        elif isinstance(f, ast.Name) and f.id == "getattr" and len(n.args) >= 2:
            base, attr = n.args[0], _const(n.args[1])
            mod = names.get(base.id) if isinstance(base, ast.Name) else None
            if not isinstance(mod, str):
                continue
            if attr is None and mod.split(".")[0] in PY_GUARDED:
                out.add(f"runs code built at run time: getattr({mod}, ...){where}")
            elif (mod, attr) in PY_CALLS:
                out.add(f"deletes files (code): {mod}.{attr}(){where}")
        elif isinstance(f, ast.Name) and f.id == "__import__" and n.args and _const(n.args[0]) is None:
            out.add(f"runs code built at run time: __import__(){where}")


# ---- files ------------------------------------------------------------------------------------------------------
def _read(path: str, cwd: str) -> str | None:
    try:
        p = Path(path) if os.path.isabs(path) else Path(cwd or ".") / path
        if not p.is_file() or p.stat().st_size > MAX_FILE:
            return None
        return p.read_text(encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return None


def script_file(path: str, cwd: str, rules, out: Found, depth: int, written: dict | None = None) -> None:
    """A script the command runs: the text the same command writes to it by a here-document, else the file."""
    if depth > MAX_DEPTH:
        return
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    text = (written or {}).get(path)
    if text is None:
        text = _read(path, cwd)
    if text is None:
        return
    where = f" (in {name})"
    if name.lower().endswith((".py", ".pyw")):
        python_code(text, rules, out, depth + 1, where)
    else:
        ext = os.path.splitext(name)[1].lower()
        use = rules if ext in SHELL_EXT else [r for r in rules if r[0].removeprefix("money: ") not in WORD_RULES]
        _rules_hit(text, use, out, where)


# ---- shell ------------------------------------------------------------------------------------------------------
def _split(text: str) -> list[list[str]] | None:
    """The simple commands of a shell text, each a list of raw words (quotes kept); None when it cannot be read
    (a quote left open). Operators ; & | ( ) and line ends part the commands; $(...) and backticks stay in their
    word; a # at the start of a word opens a comment to the line's end."""
    cmds, cur, word, i, n = [], [], [], 0, len(text)

    def end_word():
        if word:
            cur.append("".join(word))
            word.clear()

    def end_cmd():
        end_word()
        if cur:
            cmds.append(list(cur))
            cur.clear()

    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            if text[i + 1] == "\n":  # a line carried on
                i += 2
                continue
            word.append(text[i:i + 2])
            i += 2
        elif ch == "'":
            j = text.find("'", i + 1)
            if j < 0:
                return None
            word.append(text[i:j + 1])
            i = j + 1
        elif ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            if j >= n:
                return None
            word.append(text[i:j + 1])
            i = j + 1
        elif ch == "`":
            j = text.find("`", i + 1)
            if j < 0:
                return None
            word.append(text[i:j + 1])
            i = j + 1
        elif ch == "$" and text[i + 1:i + 2] == "(":
            depth, j = 1, i + 2
            while j < n and depth:
                depth += text[j] == "("
                depth -= text[j] == ")"
                j += 1
            if depth:
                return None
            word.append(text[i:j])
            i = j
        elif ch == "#" and not word:
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif ch in ";&|()\n":
            if ch in "&|" and word and word[-1] in (">", "<") or (ch == "&" and text[i + 1:i + 2] == ">"):
                word.append(ch)  # 2>&1, >&2, &>file: a redirect, not an operator
                i += 1
                continue
            end_cmd()
            i += 1
        elif ch in " \t\r":
            end_word()
            i += 1
        else:
            word.append(ch)
            i += 1
    end_cmd()
    return cmds


def _unquote(word: str) -> tuple[str, bool]:
    """(the word as the shell passes it, whether an unquoted or double-quoted $ or a substitution is left in it)."""
    out, live, i, n = [], False, 0, len(word)
    while i < n:
        ch = word[i]
        if ch == "'":
            j = word.find("'", i + 1)
            j = n if j < 0 else j
            out.append(word[i + 1:j])
            i = j + 1
        elif ch == '"':
            j = i + 1
            while j < n and word[j] != '"':
                if word[j] == "\\" and j + 1 < n:
                    j += 1
                j += 1
            inner = re.sub(r'\\(["\\$`])', r"\1", word[i + 1:j])
            live = live or "$" in word[i + 1:j] or "`" in word[i + 1:j]
            out.append(inner)
            i = j + 1
        elif ch == "\\" and i + 1 < n:
            out.append(word[i + 1])
            i += 2
        else:
            live = live or ch in "$`"
            out.append(ch)
            i += 1
    return "".join(out), live


def _fill(word: str, env: dict) -> tuple[str, bool]:
    """Variables set in the same command filled in; True when one with no known value, or a substitution, is left."""
    left = [False]

    def one(m):
        k = m.group(1) or m.group(2)
        if k in env:
            return env[k]
        left[0] = True
        return m.group(0)

    filled = _VAR.sub(one, word)
    return filled, left[0] or bool(_SUBST.search(filled))


def _base(prog: str) -> str:
    b = prog.replace("\\", "/").rsplit("/", 1)[-1]
    return b[:-4] if b.lower().endswith(".exe") else b


def _substitutions(text: str) -> list[str]:
    """The texts inside $(...) and backticks, outermost only."""
    out, i = [], 0
    while True:
        i = text.find("$(", i)
        if i < 0:
            break
        depth, j = 1, i + 2
        while j < len(text) and depth:
            depth += text[j] == "("
            depth -= text[j] == ")"
            j += 1
        inner = text[i + 2:j - 1]
        if inner.startswith("("):  # $(( ... )): arithmetic, not a command; a substitution inside it still is one
            out += _substitutions(inner)
        else:
            out.append(inner)
        i = j
    out += re.findall(r"`([^`]+)`", text)
    return out


def shell(text: str, rules, out: Found, depth: int = 0, where: str = "", cwd: str = "") -> None:
    if depth > MAX_DEPTH or not text.strip():
        return
    written: dict[str, str] = {}  # a file this command writes by a here-document -> its text
    for m in _HEREDOC.finditer(text):
        head = text[text.rfind("\n", 0, m.start()) + 1:m.start()]
        tail = text[m.start():text.find("\n", m.start())]
        body = m.group(3)
        last = re.split(r"[;&|]+", head)[-1]  # the simple command the here-document feeds
        target = re.search(r"(?<![<\d&])>>?\s*([^\s;|&<>]+)", last + " " + tail.split("<<", 1)[-1].split(None, 1)[-1]
                           if len(tail.split("<<", 1)[-1].split(None, 1)) > 1 else last)
        words = re.findall(r"[^\s|;&<>]+", last)
        runner = next((_base(w) for w in words if PYTHONS.match(_base(w)) or _base(w) in SHELLS), "")
        if PYTHONS.match(runner):
            python_code(body, rules, out, depth + 1, where)
        elif runner in SHELLS:
            shell(body, rules, out, depth + 1, where, cwd)
        elif target:
            name = _unquote(target.group(1))[0]
            written[name] = body
            if name.lower().endswith((".py", ".pyw")):
                python_code(body, rules, out, depth + 1, f" (in {name.replace(chr(92), '/').rsplit('/', 1)[-1]})")
    plain = _HEREDOC.sub("\n", text)
    for inner in _substitutions(plain):
        shell(inner, rules, out, depth + 1, where, cwd)
    cmds = _split(plain)
    if cmds is None:
        return
    env: dict[str, str] = {}
    for i, raw in enumerate(cmds):
        words: list[str] = []
        k = 0
        while k < len(raw):  # leading NAME=value words set a variable
            m = _ASSIGN.match(raw[k])
            if not m or not re.fullmatch(r"\w+", m.group(1)):
                break
            val, live = _unquote(m.group(2))
            val, unknown = _fill(val, env) if live else (val, False)
            if not unknown:
                env[m.group(1)] = val
            else:
                env.pop(m.group(1), None)
            k += 1
        for w in raw[k:]:
            plain_w, live = _unquote(w)
            if live:
                plain_w = _fill(plain_w, env)[0]
            words.append(plain_w)
        if not words:
            continue
        # step over wrappers to the program that runs
        p = 0
        while p < len(words):
            b = _base(words[p])
            if b in WRAPPERS or (b in ("timeout", "xargs") and p + 1 < len(words)):
                p += 1
                while p < len(words) and (words[p].startswith("-") or _ASSIGN.match(words[p])
                                          or (b == "timeout" and re.fullmatch(r"[\d.]+[smhd]?", words[p]))):
                    p += 1
                continue
            break
        if p >= len(words):
            continue
        prog, args = _base(words[p]), words[p + 1:]
        if _VAR.fullmatch(words[p]) or (words[p].startswith(("$(", "`")) and not words[p].startswith("$((")):
            out.add(f"command name built at run time: {words[p][:40]}{where}")
        _rules_hit(" ".join([prog, *args]), rules, out, where)
        low = prog.lower()
        if low == "eval":
            joined = " ".join(args)
            if _VAR.search(joined) or _SUBST.search(joined):
                out.add(f"runs a command built at run time: eval {joined[:40]}{where}")
            shell(joined, rules, out, depth + 1, where, cwd)
        elif low in SHELLS or PWSH.match(prog):
            code = next((args[x + 1] for x, a in enumerate(args[:-1]) if a.lower() in ("-c", "-lc", "-ic", "-command")), None)
            enc = next((args[x + 1] for x, a in enumerate(args[:-1]) if a.lower() in ("-encodedcommand", "-enc", "-e", "-ec")
                        and PWSH.match(prog)), None)
            if code is not None:
                (powershell if PWSH.match(prog) else shell)(code, rules, out, depth + 1, where, cwd)
            elif enc is not None:
                powershell_encoded(enc, rules, out, depth + 1, where, cwd)
            else:
                files = [a for a in args if not a.startswith("-")]
                if "-n" in args:  # a syntax check: the file is read by the shell, not run
                    files = []
                if files:
                    script_file(files[0], cwd, rules, out, depth + 1, written)
                elif i and _decodes(cmds[i - 1]):
                    out.add(f"runs text decoded at run time: {' '.join(cmds[i - 1])[:40]} | {prog}{where}")
        elif PYTHONS.match(prog):
            code = next((args[x + 1] for x, a in enumerate(args[:-1]) if a == "-c"), None)
            if code is not None:
                python_code(code, rules, out, depth + 1, where)
            else:
                skip = False
                for a in args:
                    if skip:
                        skip = False
                    elif a in ("-m", "-W", "-X"):
                        skip = True
                        if a == "-m":
                            break
                    elif a == "-":
                        break
                    elif not a.startswith("-"):
                        script_file(a, cwd, rules, out, depth + 1, written)
                        break
        elif low in ("ssh",):
            rest = [a for a in args if not a.startswith("-")]
            if len(rest) >= 2:
                shell(" ".join(rest[1:]), rules, out, depth + 1, where, cwd)
        elif low in ("source", ".") and args:
            script_file(args[0], cwd, rules, out, depth + 1, written)
        elif low in ("node", "deno", "bun", "perl", "ruby") and args:
            f = next((a for a in args if not a.startswith("-")), None)
            if f and not any(a in ("-e", "--eval", "-p") for a in args):
                script_file(f, cwd, rules, out, depth + 1, written)
        elif words[p].lower().endswith(SCRIPT_EXT + (".py",)) or (("/" in words[p] or "\\" in words[p]) and words[p] in written):
            script_file(words[p], cwd, rules, out, depth + 1, written)


def _decodes(raw: list[str]) -> bool:
    words = [_unquote(w)[0] for w in raw]
    b = _base(words[0]).lower() if words else ""
    return (b in ("base64", "base32") and any(a in ("-d", "--decode", "-D") for a in words[1:])) or \
        (b == "xxd" and "-r" in words[1:]) or (b == "openssl" and "-d" in words[1:])


# ---- PowerShell -------------------------------------------------------------------------------------------------
_PS_TICK = re.compile(r"(?<=\w)`(?=\w)")
_PS_IEX = re.compile(r"(?<![\w\-])(iex|Invoke-Expression)(?![\w\-])", re.I)
_PS_ENC = re.compile(r"(?<![\w])-(?:EncodedCommand|enc|ec|e)\s+([A-Za-z0-9+/=]{16,})", re.I)
_PS_PY = re.compile(r"(?<![\w\-/\\])(?:python[\d.]*|py)(?:\.exe)?\s+(?:-\w+\s+)*-c\s+(\"(?:[^\"`]|`.|\"\")*\"|'(?:[^']|'')*')", re.I)
_PS_FILE = re.compile(r"(?<![\w\-/\\])(?:python[\d.]*|py|pwsh|powershell|node|bash|sh)(?:\.exe)?\s+(?:-(?:File|u|B)\s+)*"
                      r"[\"']?([^\s\"'|;&]+\.(?:py|ps1|sh|js|mjs))[\"']?", re.I)
_PS_OWN = re.compile(r"(?:^|[;&|\n(]\s*)(?:&\s*)?[\"']?([^\s\"'|;&]+\.(?:ps1|py|sh|bat|cmd))[\"']?", re.I)


def powershell_encoded(b64: str, rules, out: Found, depth: int, where: str, cwd: str) -> None:
    try:
        code = base64.b64decode(b64 + "=" * (-len(b64) % 4)).decode("utf-16-le")
    except (ValueError, UnicodeDecodeError):
        return
    powershell(code, rules, out, depth + 1, where + " (encoded)", cwd)


def powershell(text: str, rules, out: Found, depth: int = 0, where: str = "", cwd: str = "") -> None:
    if depth > MAX_DEPTH or not text.strip():
        return
    plain = _PS_TICK.sub("", text)
    if plain != text or depth:
        _rules_hit(plain, rules, out, where)
    m = _PS_IEX.search(plain)
    if m:
        out.add(f"runs a command built at run time: {m.group(0)}{where}")
    for m in _PS_ENC.finditer(plain):
        powershell_encoded(m.group(1), rules, out, depth, where, cwd)
    for m in _PS_PY.finditer(plain):
        q = m.group(1)
        code = q[1:-1].replace('""', '"').replace("`\"", '"') if q[0] == '"' else q[1:-1].replace("''", "'")
        python_code(code, rules, out, depth + 1, where)
    seen = set()
    for rx in (_PS_FILE, _PS_OWN):
        for m in rx.finditer(plain):
            if m.group(1) not in seen:
                seen.add(m.group(1))
                script_file(m.group(1), cwd, rules, out, depth + 1)
    for m in re.finditer(r"@'\r?\n(.*?)\r?\n'@\s*\|\s*(?:python[\d.]*|py)(?:\.exe)?\b", plain, re.S | re.I):
        python_code(m.group(1), rules, out, depth + 1, where)


def parse_check(tool: str, command: str, rules, cwd: str = "") -> list[str]:
    """The reasons the parse finds in one tool call's command; the text gate's own search is not repeated here."""
    out = Found()
    if tool == "PowerShell":
        powershell(command, rules, out, 0, "", cwd)
    else:
        shell(command, rules, out, 0, "", cwd)
    return list(out)
