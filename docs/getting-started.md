# Getting started

You need Claude Code, git, Python 3.10 or later, and bash. The kit has no other needs; only search by meaning in `kb` loads a model.

```bash
git clone https://github.com/phungmanhcuong/claude-code-best-practices && cd claude-code-best-practices
```

Would you rather see everything in place first? [`blueprint/`](../blueprint/README.md) is a complete setup.

## 1. The step script, for long tasks

```bash
mkdir -p ~/.local/bin && cp kit/long-task.sh ~/.local/bin/
cd your-repository
long-task.sh request.md --allowedTools "Bash(npm test:*)" "Bash(node:*)" "Bash(git diff:*)"
```

`~/.local/bin` must be in your `PATH`. Name the commands that Claude needs to check its work, not only the test command
([why](long-tasks.md#let-claude-run-commands)). Next: [long tasks](long-tasks.md) and [writing the request](requests.md).

## 2. Settings, for normal sessions with Haiku 5.5

Merge [`kit/settings.json`](../kit/settings.json) into `~/.claude/settings.json`. It has two parts:

| Part | What it does |
|---|---|
| `modelSettings` | Medium effort and compaction for a 100k window, for Haiku 5.5 only |
| `PreCompact` hook | Tells Claude what a summary must keep ([why](context.md#summary-rules)) |

## 3. Guard and stop gate, for one project

```bash
mkdir -p .claude/hooks && cp <this repository>/kit/hooks/* .claude/hooks/
```

Merge [`kit/settings.guard.json`](../kit/settings.guard.json) into `.claude/settings.json`, and replace `npm test` with your check.
Read [safety](safety.md) first: a text filter is a seat belt, not a wall.

## 4. Notes and search, when you have many notes

```bash
python3 kit/kb.py setup               # or: setup --words-only, which loads nothing
```

Add the text of [`kit/CLAUDE.md`](../kit/CLAUDE.md) to `~/.claude/CLAUDE.md`, and give Claude
[access to the folder](knowledge.md#give-claude-access-to-the-folder). With a few hundred notes or fewer, grep is enough
([numbers](knowledge.md)).
