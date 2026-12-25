#!/usr/bin/env python3
"""kb - search and keep the knowledge of a project: notes (Markdown) and code, by words and by meaning, all on this machine.

  python3 kb.py setup           once: installs the command kb (with --words-only: no packages, no model)
  kb search WORDS...            words of the question + synonyms + names that may occur (6 to 12 words work best)
     -n 6                       number of results        --notes / --code   only one kind
     --words / --meaning        only keyword search / only search by meaning (default: both, fused)
  kb add "Title" [--kind decision|howto|incident|fact] [--project NAME] < text      keep a new note (looks for a similar one first)
  kb past WORDS...              search in the earlier work of this project (transcripts of Claude Code, also what a compaction dropped)
  kb status                     what is indexed
  kb hook [PAGE]                for Claude Code's UserPromptSubmit hook: finds the notes that belong to a long request
Settings: ~/.kb.json {"notes": ["~/knowledge"], "code": ["."], "model": "..."}; the index is in ~/.cache/kb and follows changed files by itself.
Needs Python 3.10+. Search by words needs nothing else; search by meaning needs numpy, tokenizers, safetensors and a static model folder (model2vec format)."""

import argparse, ast, datetime, hashlib, json, os, re, sqlite3, sys, time

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
CODE = (
    ".py",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".jsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".rb",
    ".php",
    ".c",
    ".h",
    ".cpp",
    ".cs",
    ".sh",
    ".sql",
    ".tf",
    ".yaml",
    ".yml",
    ".toml",
)
DOC = (".md", ".rst", ".txt")
SKIP = re.compile(r"/(\.[^/]+|node_modules|__pycache__|fixtures|dist|build|vendor|target|venv)/")
STOP = set(
    "a an the of to in on for and or is are was be been being it its this that these those what which who how why when where does do did can could should would may might must i my me we our you your they their he she with without from by as at into if then than so not no only one some any all there here have has had will about after before over under out up off just while during each other between because".split()
)


# ------------------------------------------------------------------ words
def parts(w):
    return [x.lower() for x in re.findall(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+", w)]


def words(s):
    out = []
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+", s):
        out.append(w.lower().strip("_") or w)
        p = parts(w)
        if len(p) > 1:
            out += p
    return out


# ------------------------------------------------------------------ pieces of a file
def windows(a, b, size=50, over=10):
    while True:
        yield a, min(b, a + size - 1)
        if a + size - 1 >= b:
            return
        a += size - over


def py_units(src, n):
    units = []
    t = ast.parse(src)

    def walk(body, prefix):
        for x in body:
            if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                a = min([x.lineno] + [d.lineno for d in x.decorator_list])
                name = (prefix + "." if prefix else "") + x.name
                if isinstance(x, ast.ClassDef) and x.end_lineno - a > 45:
                    units.append((a, name))
                    walk(x.body, name)
                else:
                    units.append((a, name))

    walk(t.body, "")
    return units


def units(path, src, lines):
    try:
        if path.endswith(".py"):
            return py_units(src, len(lines))
    except (SyntaxError, ValueError, RecursionError):
        return []
    if path.endswith(DOC):
        return [
            (i + 1, re.sub(r"^#+ ", "", l).strip()[:90])
            for i, l in enumerate(lines)
            if re.match(r"#{1,4} \S", l)
            or (l.strip() and i + 1 < len(lines) and re.fullmatch(r'([=\-~^"*])\1{3,}\s*', lines[i + 1]))
        ]
    r = re.compile(
        r'\s{0,4}(?:export |default |public |private |static |async |pub |abstract )*(?:function|class|def|func|fn|interface|type|struct|impl|const|resource)\s+["\']?(\w+)|^\s{0,4}(?:async |static |get |set )*(\w+)\([^;]*\)\s*\{\s*$'
    )
    return [
        (i + 1, m[1] or m[2])
        for i, l in enumerate(lines)
        if (m := r.match(l)) and (m[1] or m[2]) not in ("if", "for", "while", "switch", "catch")
    ]


def pieces(path, src, note):
    lines = src.split("\n")
    if note and len(src) < 6000:
        return [(1, len(lines), re.sub(r"^#+ ", "", lines[0]).strip()[:120], src)]
    u = units(path, src, lines)
    out = []
    marks = [(1, "")] + [x for x in u if x[0] > 1]
    if u and u[0][0] == 1:
        marks[0] = u[0]
    for (a, s), (b, _) in zip(
        marks, marks[1:] + [(len(lines) + 1, "")]
    ):  # small units are put together, large ones are cut
        if out and b - out[-1][0] <= 45:
            out[-1] = (out[-1][0], b - 1, (out[-1][2] + " " + s.split(".")[-1]).strip()[:160])
        else:
            out += [(x, y, s) for x, y in windows(a, b - 1)] if b > a else []
    return [(a, b, s, t) for a, b, s in out if len((t := "\n".join(lines[a - 1 : b])).strip()) >= 20]


# ------------------------------------------------------------------ meaning
class Model:
    def __init__(s, folder):
        import numpy as np
        from tokenizers import Tokenizer
        from safetensors.numpy import load_file

        t = load_file(f"{folder}/model.safetensors")
        s.np = np
        s.w = t["embeddings"].astype(np.float32)
        s.wt = t.get("weights")
        s.map = t.get("mapping")
        s.tok = Tokenizer.from_file(f"{folder}/tokenizer.json")

    def enc(s, texts):
        np = s.np
        out = np.zeros((len(texts), s.w.shape[1]), np.float32)
        for i, e in enumerate(s.tok.encode_batch(texts, add_special_tokens=False)):
            ids = np.array(e.ids, int)
            if len(ids):
                v = s.w[s.map[ids] if s.map is not None else ids]
                v = v * s.wt[ids][:, None] if s.wt is not None else v
                out[i] = v.mean(0)
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def model(cfg):
    f = os.path.expanduser(os.environ.get("KB_MODEL") or cfg.get("model") or f"{HERE}/models/default")
    try:
        return Model(f)
    except Exception as e:
        if os.environ.get("KB_DEBUG"):
            print("no search by meaning:", e, file=sys.stderr)
        return None


# ------------------------------------------------------------------ index
def config():
    c = dict(notes=["~/knowledge"], code=["."], project="")
    for p in (f"{HOME}/.kb.json", ".kb.json"):
        if os.path.exists(p):
            c.update(json.load(open(p)))
    top = os.getcwd()
    while top != "/" and not os.path.exists(top + "/.git"):
        top = os.path.dirname(top)
    if top == "/":
        top = os.getcwd()
    c["project"] = (c["project"] or os.path.basename(top)).lower()
    for k in ("notes", "code"):
        c[k] = [os.path.realpath(os.path.join(top, os.path.expanduser(x))) for x in c[k]]
    return c


def listing(c):
    seen = {}
    for kind in ("notes", "code"):
        for root in c[kind]:
            for d, ds, fs in os.walk(root):
                ds[:] = [x for x in ds if not SKIP.search(f"/{x}/")]
                for f in fs:
                    p = f"{d}/{f}"
                    if f.endswith(DOC if kind == "notes" else CODE + DOC) and p not in seen:
                        try:
                            st = os.stat(p)
                        except OSError:
                            continue
                        if st.st_size < 600_000:
                            seen[p] = (kind, f"{st.st_mtime_ns}-{st.st_size}")
    return seen


def opendb(c):
    d = os.environ.get("KB_CACHE") or f"{HOME}/.cache/kb"
    os.makedirs(d, exist_ok=True)
    key = hashlib.sha1(
        json.dumps([c["notes"], c["code"], os.environ.get("KB_MODEL") or c.get("model")]).encode()
    ).hexdigest()[:12]
    db = sqlite3.connect(f"{d}/{key}.db", timeout=60)
    db.executescript(
        "create table if not exists f(path text primary key,kind text,sig text);create table if not exists p(id integer primary key,path text,kind text,a int,b int,sym text,body text,vec blob);create index if not exists pp on p(path);create virtual table if not exists t using fts5(head,body,tokenize='porter unicode61');"
    )
    return db


def refresh(c, m=None):
    db = opendb(c)
    now = listing(c)
    old = dict(db.execute("select path,sig from f"))
    if any(now.get(p, (0, 0))[1] != old.get(p) for p in {*now, *old}):
        db.execute("begin immediate")
        old = dict(db.execute("select path,sig from f"))  # one writer; a second one waits and finds the work done
    gone = [p for p in old if p not in now or now[p][1] != old[p]]
    new = [p for p in now if now[p][1] != old.get(p)]
    if gone or new:
        if 1:
            for p in gone:
                ids = [r[0] for r in db.execute("select id from p where path=?", (p,))]
                db.executemany("delete from t where rowid=?", [(i,) for i in ids])
                db.execute("delete from p where path=?", (p,))
                db.execute("delete from f where path=?", (p,))
            rows = []
            for p in new:
                try:
                    src = open(p, encoding="utf8", errors="replace").read()
                except OSError:
                    continue
                rows += [(p, now[p][0], a, b, s, t) for a, b, s, t in pieces(p, src, now[p][0] == "notes")]
                db.execute("insert or replace into f values(?,?,?)", (p, *now[p]))
            m = m or (model(c) if rows else None)
            V = m.enc([f"{os.path.basename(r[0])} {r[4]}\n{r[5][:4000]}" for r in rows]) if m and rows else None
            for i, r in enumerate(rows):
                k = db.execute(
                    "insert into p(path,kind,a,b,sym,body,vec) values(?,?,?,?,?,?,?)",
                    (*r, V[i].tobytes() if V is not None else None),
                ).lastrowid
                db.execute(
                    "insert into t(rowid,head,body) values(?,?,?)",
                    (k, " ".join(words(short(r[0], c) + " " + r[4])), " ".join(words(r[5]))),
                )
    db.commit()
    return db, m


def short(p, c):
    for k in ("code", "notes"):
        for r in c[k]:
            if p.startswith(r + "/"):
                return p[len(r) + 1 :] if k == "code" else os.path.basename(p)
    return p


# ------------------------------------------------------------------ search
OTHER = 0.7  # weight of a note that names another project


def same(a, b):
    a, b = a.lower(), b.lower()
    return a == b or a in b or b in a or a in ("all", "company", "team", "general")


WEIGHT = dict(words=1.0, meaning=0.35)  # measured: words chosen by the model carry most


def search(q, c, n=6, kind=None, mode="both", m=None, db=None):
    m = m or (model(c) if mode != "words" else None)
    L = []
    if mode == "meaning" and not m:
        print("no local model: run kb setup; searching by words")
        mode = "words"
    if db is None:
        db, m = refresh(c, m)
    w = [x for x in dict.fromkeys(words(q)) if x not in STOP and len(x) > 1]
    if mode != "meaning" and w:
        L.append(
            (
                WEIGHT["words"],
                [
                    r[0]
                    for r in db.execute(
                        f"select t.rowid from t join p on p.id=t.rowid where t match ? {'and p.kind=?' if kind else ''} order by bm25(t,2.0,1.0) limit 60",
                        (" OR ".join(f'"{x}"' for x in w), *([kind] if kind else [])),
                    )
                ],
            )
        )
    if mode != "words" and m:
        import numpy as np

        R = db.execute(
            f"select id,vec from p where vec is not null {'and kind=?' if kind else ''}", ([kind] if kind else [])
        ).fetchall()
        if R:
            s = np.frombuffer(b"".join(r[1] for r in R), np.float32).reshape(len(R), -1) @ m.enc([q])[0]
            L.append((WEIGHT["meaning"] if mode == "both" else 1.0, [R[i][0] for i in np.argsort(-s)[:60]]))
    sc = {}
    for wt, l in L:
        for r, i in enumerate(l):
            sc[i] = sc.get(i, 0) + wt / (60 + r + 1)
    if c.get("project") and sc and kind != "code":  # a note that names another project comes later
        for i, b in db.execute(
            f"select id,substr(body,1,400) from p where kind='notes' and id in ({','.join(map(str, sc))})"
        ):
            if (x := re.search(r"^(?:Project|project): *([\w.-]+)", b, re.M)) and not same(x[1], c["project"]):
                sc[i] *= OTHER
    out = []
    per = {}
    for i in sorted(sc, key=lambda i: -sc[i]):
        p = db.execute("select path,kind,a,b,sym,body from p where id=?", (i,)).fetchone()
        per[p[0]] = per.get(p[0], 0) + 1
        if per[p[0]] <= 3:
            out.append(p)
        if len(out) >= n:
            break
    return out, w


def snippet(body, w, k=3):
    ls = body.split("\n")
    s = [sum(x in set(words(l)) for x in w) for l in ls]
    best = sorted(range(len(ls)), key=lambda i: -s[i])[:k]
    return [(i, ls[i].strip()[:170]) for i in sorted(best) if s[i]] or [
        (i, l.strip()[:170]) for i, l in enumerate(ls) if l.strip()
    ][:2]


def show(res, w, c, full=3):
    if not res:
        print("nothing found; try other words (synonyms, names of functions or options)")
        return
    for i, (p, kind, a, b, sym, body) in enumerate(res, 1):
        if kind == "notes":
            ls = body.strip().split("\n")
            print(f"{i}. NOTE {p}\n   {ls[0].lstrip('# ')}")
            if i <= full and len(body) < 2600:
                print("\n".join("   | " + l for l in ls[1:] if l.strip()))
            else:
                print("\n".join(f"   | {t}" for _, t in snippet(body, w)))
        else:
            print(f"{i}. {short(p, c)}:{a}-{b}  {sym[:110]}")
            print("\n".join(f"   {a + j}: {t}" for j, t in snippet(body, w)))


def add(title, text, kind, project, c):
    d = c["notes"][0]
    os.makedirs(d, exist_ok=True)
    near, _ = search(title + " " + text[:300], c, 2, "notes")
    day = datetime.date.today().isoformat()
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    p = f"{d}/{day}-{s}.md"
    k = 2
    while os.path.exists(p):
        p = f"{d}/{day}-{s}-{k}.md"
        k += 1  # never write over a note
    open(p, "w").write(
        f"# {title}\n\n{'Project: ' + project + ' | ' if project else ''}{kind} | {day}\n\n{text.strip()}\n"
    )
    print("kept:", p)
    for r in near:
        print("similar note, correct it instead if it says the same or is out of date:", r[0])


def past(q, n=6):
    """words search in the transcripts of Claude Code for this project: what was said, run and answered before (also before a compaction)"""
    d = f"{HOME}/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", os.getcwd())
    fs = []
    while not fs and len(d) > len(HOME) + 18:
        fs = [f"{r}/{f}" for r, _, x in os.walk(d) for f in x if f.endswith(".jsonl")]
        d = d.rpartition("-")[0]
    db = sqlite3.connect(":memory:")
    db.execute("create virtual table t using fts5(body,tokenize='porter unicode61')")
    T = []
    for f in sorted(fs, key=os.path.getmtime):
        for l in open(f, errors="replace"):
            try:
                j = json.loads(l)
            except ValueError:
                continue
            who = j.get("type")
            c = (
                (j.get("message") or {}).get("content")
                if who in ("user", "assistant") and not j.get("isCompactSummary")
                else None
            )
            at = str(j.get("timestamp", ""))[:16]
            for b in [dict(type="text", text=c)] if isinstance(c, str) else c or []:
                k = b.get("type")
                x = (
                    b.get("text")
                    if k == "text"
                    else json.dumps(b.get("input"), ensure_ascii=False)
                    if k == "tool_use"
                    else (
                        b["content"]
                        if isinstance(b.get("content"), str)
                        else "\n".join(y.get("text", "") for y in b.get("content") or [] if isinstance(y, dict))
                    )
                    if k == "tool_result"
                    else ""
                )
                if k == "tool_use" and "kb past" in x:
                    continue
                for i in range(0, min(len(x or ""), 60000), 1500):
                    T.append((at, f"{who} {k}", x[i : i + 1700]))
                    db.execute("insert into t(rowid,body) values(?,?)", (len(T) - 1, " ".join(words(x[i : i + 1700]))))
    w = [x for x in dict.fromkeys(words(q)) if x not in STOP and len(x) > 1]
    seen = set()
    i = 0
    for (r,) in (
        db.execute(
            "select rowid from t where t match ? order by bm25(t) limit 60", (" OR ".join(f'"{x}"' for x in w),)
        ).fetchall()
        if w
        else []
    ):
        ls = [t for _, t in snippet(T[r][2].replace("\\n", "\n"), w, 8) if t not in seen]
        if len(ls) < 2 and i:
            continue  # the same text again
        seen.update(ls)
        i += 1
        print(f"{i}. {T[r][0]} {T[r][1]}\n" + "\n".join("   | " + t for t in ls))
        if i >= n:
            break
    if not i:
        print("nothing found; try other words")


def rules(t):
    """the rules of a long request: list items and paragraphs, each with the first line of the request for context"""
    t = re.sub(r"```.*?```", "", t, flags=re.S)
    out = []
    for l in t.split("\n"):
        if not l.strip() or re.match(r"\s*([-*]|\d+[.)])\s", l) or not out or out[-1] is None:
            out.append(l.strip() or None)
        else:
            out[-1] += " " + l.strip()
    return [x for x in out if x and len(x) > 25][:60]


def pick(prompt, c, limit, mode="both", per=2):
    m = model(c) if mode != "words" else None
    db, m = refresh(c, m)
    sc = {}
    for r in rules(prompt):
        for k, p in enumerate(search(r, c, per, "notes", mode, m, db)[0]):
            sc.setdefault(p[0], [0, p])
            sc[p[0]][0] += 1 / (k + 1)
    out = []
    n = 0
    for s, p in sorted(sc.values(), key=lambda x: -x[0]):
        if n + len(p[5]) > limit:
            continue
        out.append(p)
        n += len(p[5])
    return out


def hook(c, page, pages=2, size=9000):
    """UserPromptSubmit hook: looks every rule of the request up and puts the best notes into the conversation.
    Claude Code keeps at most 10,000 characters of one hook, so the notes come in pages: one hook entry for each page"""
    try:
        t = json.load(sys.stdin).get("prompt", "")
    except ValueError:
        return
    if len(t) < 200:
        return
    P = [[]]
    n = 0
    for p in pick(t, c, size * pages, os.environ.get("KB_MODE") or "both", 3):
        x = f'<note file="{p[0]}">\n{p[5].strip()}\n</note>'
        if n + len(x) > size and P[-1]:
            P.append([])
            n = 0
        P[-1].append(x[:size])
        n += len(x)
    if len(P) >= page and P[page - 1]:
        print(
            "Notes of the team that may belong to this request (found by a search for each of its rules; some do not fit; more with: kb search ...):\n"
        )
        print("\n\n".join(P[page - 1]))


MODEL = "https://huggingface.co/minishlab/blink-code-16M/resolve/7cdb353564dc53be1fb7e039f4bb9ad793cec015/"  # MIT licence, 64 MB, static: a table of word pieces, no neural network runs
FILES = {
    "model.safetensors": "0ed06d11fb406a1292d0d06841742dc67292879edc25154217e29e546c901248",
    "tokenizer.json": "e045b2a8f3fefb32d2a3e3a0b50ef7c9bfa019387513d80cbb17bc4368d964d1",  # gitleaks:allow (a public checksum)
}


def setup(only_words):
    """copies this file to ~/.local/share/kb, makes the command ~/.local/bin/kb; with meaning: own Python environment with 3 packages, and the model"""
    import subprocess, shutil, urllib.request

    d = f"{HOME}/.local/share/kb"
    b = f"{HOME}/.local/bin"
    os.makedirs(f"{d}/models/default", exist_ok=True)
    os.makedirs(b, exist_ok=True)
    if os.path.abspath(__file__) != f"{d}/kb.py":
        shutil.copy(os.path.abspath(__file__), f"{d}/kb.py")
    open(f"{b}/kb", "w").write(
        f'#!/bin/sh\nd="{d}"; if [ -x "$d/venv/bin/python" ]; then p="$d/venv/bin/python"; else p=python3; fi\nexec "$p" "$d/kb.py" "$@"\n'
    )
    os.chmod(f"{b}/kb", 0o755)
    print("command:", f"{b}/kb")
    if not only_words:
        pk = ["numpy", "tokenizers>=0.20,<1", "safetensors"]
        ok = False
        for c in (
            [
                ["uv", "venv", "-q", "--allow-existing", f"{d}/venv"],
                ["uv", "pip", "install", "-q", "-p", f"{d}/venv/bin/python", *pk],
            ]
            if shutil.which("uv")
            else [],
            [
                [sys.executable, "-m", "venv", f"{d}/venv"],
                [f"{d}/venv/bin/python", "-m", "pip", "install", "-q", "--disable-pip-version-check", *pk],
            ],
        ):
            if c and not ok:
                try:
                    ok = all(subprocess.run(x).returncode == 0 for x in c)
                except OSError as x:
                    print(x)
        for f, h in FILES.items():
            t = f"{d}/models/default/{f}"
            try:
                if not os.path.exists(t) or hashlib.sha256(open(t, "rb").read()).hexdigest() != h:
                    print("loading", f)
                    x = urllib.request.urlopen(MODEL + f, timeout=300).read()
                    if hashlib.sha256(x).hexdigest() != h:
                        raise ValueError("the file is not the expected one")
                    open(t, "wb").write(x)
            except Exception as x:
                ok = False
                print(f, "not loaded:", x)
        print("search by meaning:", "ready" if ok else "NOT ready; search by words works. Run kb setup again later")
    if b not in os.environ.get("PATH", "").split(":"):
        print(f"put {b} into your PATH")


def main():
    a = argparse.ArgumentParser(prog="kb", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("search")
    x.add_argument("q", nargs="+")
    x.add_argument("-n", type=int, default=6)
    x.add_argument("--notes", action="store_true")
    x.add_argument("--code", action="store_true")
    x.add_argument("--words", action="store_true")
    x.add_argument("--meaning", action="store_true")
    x = s.add_parser("add")
    x.add_argument("title")
    x.add_argument("--kind", default="fact")
    x.add_argument("--project", default="")
    s.add_parser("status")
    x = s.add_parser("setup")
    x.add_argument("--words-only", action="store_true")
    x = s.add_parser("past")
    x.add_argument("q", nargs="+")
    x = s.add_parser("hook")
    x.add_argument("page", type=int, nargs="?", default=1)
    o = a.parse_args()
    if o.cmd == "setup":
        return setup(o.words_only)
    c = config()
    if o.cmd == "search":
        mode = os.environ.get("KB_MODE") or ("words" if o.words else "meaning" if o.meaning else "both")
        kind = "notes" if o.notes and not o.code else "code" if o.code and not o.notes else None
        r, w = search(" ".join(o.q), c, o.n, kind, mode)
        show(r, w, c)
    elif o.cmd == "past":
        past(" ".join(o.q))
    elif o.cmd == "hook":
        hook(c, o.page)
    elif o.cmd == "add":
        add(o.title, sys.stdin.read(), o.kind, o.project, c)
    else:
        t = time.time()
        db, _ = refresh(c)
        print(
            "\n".join(
                f"{k}: {f} files, {n} pieces, {v} with meaning"
                for k, f, n, v in db.execute(
                    "select kind,count(distinct path),count(*),sum(vec is not null) from p group by kind"
                )
            ),
            f"\nrefreshed in {time.time() - t:.1f} s; notes in {c['notes']}, code in {c['code']}",
        )


if __name__ == "__main__":
    main()
