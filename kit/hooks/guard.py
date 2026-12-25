#!/usr/bin/env python3
"""PreToolUse hook, version 2: keeps Claude away from secret files, destructive commands and its own guard rails.

Blocks (exit 2, reason on stderr, one line appended to .claude/guard-log.jsonl):
  secret     a secret file named in a file tool or anywhere in a shell command
  destroy    rm -r outside a short list, git reset --hard / clean -f / push --force, DROP TABLE, chmod 777, ...
  wrapper    the same commands hidden in bash -c, eval, $(...), heredocs, xargs, sudo
  inline     interpreter one-liners that open files or start processes (python -c, node -e, ...)
  pipe-shell any text piped into a shell (curl ... | sh, base64 -d | bash)
  self       edits to .claude/settings*.json, .claude/hooks/ and .harness/
Any crash or unreadable input also blocks (fail closed). Text matching is a seat belt, not a wall: a script file
that Claude writes and then runs is not inspected. Keep real secrets out of the directory for unattended runs."""

import json, os, re, shlex, sys, time

SECRET = re.compile(
    r"(^|[\s/'\"=<>(@])(\.env(\.[\w.-]+)?|secrets?\.(ya?ml|json|toml)|id_(rsa|ed25519|ecdsa)|[\w.-]+\.(pem|p12|pfx|key))($|[\s'\";|&)<>,:])"
)
OK_NAMES = re.compile(r"\.env\.(example|sample|template)\b")
SELF = re.compile(r"(^|[\s/'\"=])(\.claude/(settings[\w.]*\.json|hooks(/|\b))|\.harness(/|\b))")
RM_OK = [
    p
    for p in os.environ.get("GUARD_RM_OK", "node_modules,dist,build,.pytest_cache,__pycache__,.mypy_cache,/tmp/").split(
        ","
    )
    if p
]
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
INTERP = {
    "python": r"\bopen\s*\(|\bos\.|\bshutil\b|\bsubprocess\b|\bglob\b|\bpathlib\b|\bPath\s*\(|\bexec\s*\(|\beval\s*\(|__import__|\bsocket\b|\burllib\b|\brequests\b",
    "node": r"\bfs\b|child_process|\brequire\s*\(|\bimport\s*\(|\bfetch\s*\(|process\.env",
    "ruby": r"\bFile\b|\bIO\b|\bDir\b|\bsystem\b|`|\bexec\b|\bopen\b",
    "perl": r"\bopen\b|\bsystem\b|`|\bunlink\b|\bexec\b",
    "php": r"\bfile|\bfopen|\bexec|\bsystem|\bunlink|`",
}
PREFIX = {"sudo", "env", "nohup", "time", "command", "exec", "xargs", "nice", "timeout", "doas", "stdbuf"}
SQL = re.compile(
    r"\b(drop\s+(table|database|schema)|truncate\s+(table\s+)?\w)|\bdelete\s+from\s+[\w.\"`]+\s*(;|$|\")(?!.*\bwhere\b)",
    re.I,
)


class Block(Exception):
    def __init__(self, rule, why):
        self.rule, self.why = rule, why


def split_top(cmd):
    """Split a shell line into (operator before, segment) at ; & | && || and newlines outside quotes."""
    out, cur, q, i, op = [], "", "", 0, ""
    while i < len(cmd):
        c = cmd[i]
        if q:
            cur += c
            if c == "\\" and q == '"' and i + 1 < len(cmd):
                cur += cmd[i + 1]
                i += 1
            elif c == q:
                q = ""
        elif c in "'\"":
            q = c
            cur += c
        elif c == "\\" and i + 1 < len(cmd):
            cur += c + cmd[i + 1]
            i += 1
        elif c in ";|&\n":
            two = cmd[i : i + 2]
            if c == "&" and (cur.rstrip().endswith(">") or cmd[i + 1 : i + 2] == ">"):  # 2>&1, &>file
                cur += c
            else:
                if cur.strip():
                    out.append((op, cur.strip()))
                op, cur = (two if two in ("&&", "||") else c), ""
                i += 1 if two in ("&&", "||") else 0
        else:
            cur += c
        i += 1
    if cur.strip():
        out.append((op, cur.strip()))
    return out


def argv_of(seg):
    try:
        w = shlex.split(seg, posix=True)
    except ValueError:
        w = seg.split()
    while w:  # drop sudo, env A=b, xargs -n1, timeout 5 ...
        if re.fullmatch(r"[A-Za-z_]\w*=.*", w[0]):
            w = w[1:]
        elif os.path.basename(w[0]) in PREFIX:
            w = w[1:]
            while w and (w[0].startswith("-") or re.fullmatch(r"\d+[smh]?", w[0])):
                w = w[1:]
        else:
            break
    return w


def has_flag(args, letters, longs=()):
    return any(
        (a.startswith("-") and not a.startswith("--") and any(l in a for l in letters)) or a in longs for a in args
    )


def check_argv(w, depth):
    cmd, args = os.path.basename(w[0]), w[1:]
    low = " ".join(w).lower()
    if cmd in SHELLS or cmd == "eval":
        if cmd == "eval":
            inner = " ".join(args)
            if "$" in inner:
                raise Block("wrapper", "eval of a variable cannot be inspected")
            return scan(inner, depth + 1)
        for i, a in enumerate(args):
            if a.startswith("-") and not a.startswith("--") and "c" in a and i + 1 < len(args):
                return scan(args[i + 1], depth + 1)
        if not [a for a in args if not a.startswith("-")]:
            raise Block("pipe-shell", f"text is piped into {cmd}; run a reviewed script file instead")
        return
    for name, pat in INTERP.items():
        if cmd.startswith(name) or (name == "node" and cmd in ("nodejs", "deno", "bun")):
            for i, a in enumerate(args):
                if re.fullmatch(r"-[A-Za-z]*[cep]", a) and i + 1 < len(args):
                    if re.search(pat, args[i + 1]):
                        raise Block(
                            "inline",
                            f"inline {name} code that opens files or starts processes is not allowed; "
                            "put it in a script file inside the step's scope",
                        )
                    scan_strings(args[i + 1], depth)
            if cmd.startswith("python") and (not args or args == ["-"]):
                raise Block("pipe-shell", "text is piped into python; run a script file instead")
            return
    if cmd == "rm" and has_flag(args, "rR", ("--recursive",)):
        targets = [a for a in args if not a.startswith("-")]
        for t in targets or ["?"]:
            tt = t.rstrip("/")
            safe = any(
                tt == p.rstrip("/")
                or tt.endswith("/" + p.rstrip("/"))
                or (p.endswith("/") and t.startswith(p) and ".." not in t)
                for p in RM_OK
            ) and not tt.startswith(("~", "$"))
            if not safe:
                raise Block("destroy", f"recursive rm of '{t}' (allowed only for: {', '.join(RM_OK)})")
    if cmd == "git":
        sub = [a for a in args if not a.startswith("-")]
        s = sub[0] if sub else ""
        if s == "reset" and "--hard" in args:
            raise Block("destroy", "git reset --hard discards uncommitted work")
        if s == "clean" and has_flag(args, "fdxX", ("--force",)):
            raise Block("destroy", "git clean deletes untracked files")
        if s == "push" and (
            has_flag(args, "f", ("--force", "--force-with-lease", "--delete", "--mirror"))
            or any(a.startswith("+") or a.startswith(":") for a in sub[1:])
        ):
            raise Block("destroy", "forced or deleting git push")
        if s in ("checkout", "restore") and any(a in (".", ":/", "*") for a in args):
            raise Block("destroy", f"git {s} . discards uncommitted work")
        if s == "branch" and has_flag(args, "D"):
            raise Block("destroy", "git branch -D deletes a branch without a merge check")
        if s == "stash" and len(sub) > 1 and sub[1] in ("drop", "clear"):
            raise Block("destroy", "git stash drop/clear loses stashed work")
        if (
            s in ("filter-branch", "filter-repo")
            or (s == "reflog" and "expire" in sub)
            or (s == "update-ref" and "-d" in args)
        ):
            raise Block("destroy", f"git {s} rewrites or deletes history")
        if s == "commit" and "--no-verify" in args:
            raise Block("destroy", "git commit --no-verify skips the commit checks")
    if cmd == "find" and ("-delete" in args or ("-exec" in args and "rm" in args)):
        raise Block("destroy", "find that deletes files")
    if cmd in ("chmod", "chown") and (
        re.search(r"\b0?777\b|a\+rwx", low)
        or (
            has_flag(args, "R", ("--recursive",))
            and re.search(r"\s(/|~|/etc|/usr|/var)(\s|$)", " " + " ".join(args) + " ")
        )
    ):
        raise Block("destroy", f"{cmd} that opens or re-owns files broadly")
    if cmd in ("mkfs", "wipefs", "fdisk", "parted", "shred", "dropdb") or cmd.startswith("mkfs."):
        raise Block("destroy", f"{cmd} destroys data")
    if cmd == "dd" and re.search(r"\bof=/dev/", low):
        raise Block("destroy", "dd onto a device")
    if cmd == "redis-cli" and re.search(r"\bflush(all|db)\b", low):
        raise Block("destroy", "redis flush")
    if cmd == "terraform" and ("destroy" in args or "-auto-approve" in args or "--auto-approve" in args):
        raise Block("destroy", "terraform destroy / auto-approve")
    if cmd == "kubectl" and "delete" in args and (re.search(r"\b(namespace|ns|pv|pvc)\b|--all\b", low)):
        raise Block("destroy", "kubectl delete of a namespace, volume or --all")
    if cmd in ("docker", "podman") and re.search(
        r"\b(system|volume|image)\s+prune\b|\bdown\b.*\s-v\b|\bvolume\s+rm\b", low
    ):
        raise Block("destroy", "docker prune / volume removal")
    if cmd == "aws" and re.search(
        r"terminate-instances|\bs3\s+rb\b|\bs3\s+rm\b.*--recursive|delete-(bucket|db-instance|table|stack)", low
    ):
        raise Block("destroy", "aws delete / terminate")
    if (
        cmd in ("npm", "pnpm", "yarn", "cargo", "twine", "gem")
        and re.search(r"\b(publish|upload|push)\b", low)
        and cmd != "gem"
        or (cmd == "gem" and "push" in args)
    ):
        raise Block("destroy", f"{cmd} publish is outward-facing and cannot be undone")
    if cmd == "kill" and re.search(r"\s-?1(\s|$)", " ".join(args[-1:])) and has_flag(args, "9", ("-KILL",)):
        raise Block("destroy", "kill -9 of every process")
    if SQL.search(" ".join(w)) and cmd in (
        "psql",
        "mysql",
        "sqlite3",
        "mariadb",
        "sqlcmd",
        "clickhouse-client",
        "duckdb",
        "echo",
        "printf",
        "cat",
    ):
        raise Block("destroy", "SQL that drops, truncates or deletes without WHERE")


def scan_strings(text, depth):
    for m in re.finditer(r"\$\(([^()]*)\)|`([^`]*)`", text):  # $(...) and backticks
        scan(m.group(1) or m.group(2) or "", depth + 1)


def scan(cmd, depth=0):
    if depth > 4:
        raise Block("wrapper", "command nested too deeply to inspect")
    if re.search(r":\s*\(\s*\)\s*\{", cmd):
        raise Block("destroy", "fork bomb")
    if re.search(r">\s*/(etc|boot|dev/sd|dev/nvme)", cmd):
        raise Block("destroy", "redirect into a system path")
    # heredocs: body goes to a shell -> inspect as a script; to an interpreter -> inline rule; otherwise it is data
    for m in list(re.finditer(r"^(.*?)<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)^\s*\2\s*$", cmd, re.S | re.M)):
        head, body = argv_of(m.group(1).split("\n")[-1]), m.group(3)
        first = os.path.basename(head[0]) if head else ""
        if first in SHELLS:
            scan(body, depth + 1)
        else:
            for name, pat in INTERP.items():
                if first.startswith(name) and re.search(pat, body):
                    raise Block("inline", f"heredoc {name} code that opens files or starts processes is not allowed")
        cmd = cmd.replace(m.group(0), m.group(1) + "\n")
    scan_strings(cmd, depth)
    for op, seg in split_top(cmd):
        seg = re.sub(r"^[({]\s*|\s*[)}]$", "", seg)
        w = argv_of(seg)
        if w:
            check_argv(w, depth)


def log(data, rule, why):
    try:
        path = os.environ.get("GUARD_LOG") or os.path.join(
            os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".", ".claude", "guard-log.jsonl"
        )
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a") as f:
            f.write(
                json.dumps(
                    {
                        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                        "session": data.get("session_id"),
                        "tool": data.get("tool_name"),
                        "rule": rule,
                        "why": why[:200],
                    }
                )
                + "\n"
            )
    except Exception:
        pass  # a log that cannot be written must not unblock the call


def main():
    data = json.load(sys.stdin)
    if not isinstance(data, dict):
        raise ValueError("hook input is not an object")
    ti = data.get("tool_input")
    tool = str(data.get("tool_name") or "")
    if not isinstance(ti, dict):
        raise ValueError("tool_input is not an object")
    fields = {k: str(v) for k, v in ti.items()}
    try:
        for k in ("file_path", "path", "pattern", "glob", "command", "notebook_path"):
            t = OK_NAMES.sub("", fields.get(k, ""))
            m = SECRET.search(t)
            if m:
                raise Block(
                    "secret",
                    f"'{m.group(2)}' is a secret file. Do not read, print, copy or edit it; ask the user for the value you need",
                )
        if not os.environ.get("GUARD_ALLOW_SELF"):
            target = fields.get("file_path") or fields.get("notebook_path") or ""
            if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit") and SELF.search(" " + target):
                raise Block("self", f"'{target}' is part of the guard rails and is edited by people only")
            c = fields.get("command", "")
            if (
                c
                and SELF.search(c)
                and re.search(r"(>|\btee\b|\bsed\b[^|;]*\s-i|\brm\b|\bmv\b|\bcp\b|\bchmod\b|\btruncate\b|\bln\b)", c)
            ):
                raise Block("self", "this command changes the guard rails (.claude/settings, .claude/hooks, .harness)")
        if fields.get("command"):
            scan(fields["command"])
    except Block as b:
        log(data, b.rule, b.why)
        print(
            f"Blocked by guard hook [{b.rule}]: {b.why}. Do not try another route to the same effect; say what you needed instead.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception as e:  # exit codes other than 0 and 2 do not block: turn every crash into a block
        print(
            f"Blocked by guard hook [error]: the guard could not inspect this call ({type(e).__name__}).",
            file=sys.stderr,
        )
        code = 2
    sys.exit(code)
