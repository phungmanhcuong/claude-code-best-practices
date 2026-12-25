# Blueprint: a complete setup

This is how a setup looks when every file has a reason. Two folders: `home` stands for your home folder, `project` for a repository.

```text
home/
├── .claude/
│   ├── settings.json                effort and window for each model, summary rules
│   └── CLAUDE.md                    how you work, where the notes are
└── knowledge/                       one topic in each note
project/
├── CLAUDE.md                        what Claude cannot find out by itself: 6 lines
├── .claude/
│   ├── settings.json                permissions, sandbox, hooks
│   ├── hooks/guard.py               blocks secrets and destructive commands
│   ├── hooks/stop-gate.sh           Claude stops only when the tests pass
│   ├── rules/tests.md               loaded only when a test file is touched
│   ├── agents/reviewer.md           a reviewer that cannot change files
│   └── skills/long-task/SKILL.md    /long-task: checks a request before a long run
├── requests/
│   ├── TEMPLATE.md                  how a request is written
│   └── quantity-discount.md         an example
├── shop/, tests/                    a little code to try it on
└── .gitignore                       keeps local state out of git
```

## Why each file is there

| File | Reason | Measured |
|---|---|---|
| [`home/.claude/settings.json`](home/.claude/settings.json) | Medium effort and a 100k window for Haiku 5.5, high effort for Sonnet 5.5; rules for the summary | [effort](../docs/effort.md), [context](../docs/context.md) |
| [`home/.claude/CLAUDE.md`](home/.claude/CLAUDE.md) | Notes help only when Claude is told that they bind | [knowledge](../docs/knowledge.md) |
| [`home/knowledge/`](home/knowledge/2026-12-01-discounts-round-half-up.md) | One note, one decision, with the project and a title that says the point | [knowledge](../docs/knowledge.md) |
| [`project/CLAUDE.md`](project/CLAUDE.md) | Short: a long file was obeyed as well, and cost more | [instruction files](../docs/instructions.md) |
| [`project/.claude/settings.json`](project/.claude/settings.json) | Deny rules, sandbox and a hook together: each one alone lets something through | [safety](../docs/safety.md) |
| [`hooks/guard.py`](project/.claude/hooks/guard.py) | Reads Bash commands, too; exits with 2, also when it crashes | [safety](../docs/safety.md) |
| [`hooks/stop-gate.sh`](project/.claude/hooks/stop-gate.sh) | A check that Claude cannot skip. Keep it fast, and use one that can pass | [checks](../docs/checks.md) |
| [`rules/tests.md`](project/.claude/rules/tests.md) | `paths:` keeps it out of the context until it is needed | [instruction files](../docs/instructions.md) |
| [`agents/reviewer.md`](project/.claude/agents/reviewer.md) | No Bash: with Bash a "read-only" agent can write | [several agents](../docs/agents.md) |
| [`skills/long-task/`](project/.claude/skills/long-task/SKILL.md) | Only you can start it | [long tasks](../docs/long-tasks.md) |
| [`requests/`](project/requests/TEMPLATE.md) | A file that no compaction can change | [requests](../docs/requests.md) |

> [!NOTE]
> The parts were measured one by one. **This combination as a whole was not**: it is a conclusion from the numbers, not a result.

## Before it works

- **Trust the folder.** Start `claude` in it once and accept the question. Until then the `allow` rules are ignored.
- **On Linux, install `bubblewrap` and `socat`.** With `failIfUnavailable` Claude Code refuses to start without a sandbox. That is
  intended; macOS needs nothing.
- **`additionalDirectories`** in the home settings opens `~/knowledge`. Without it Claude cannot read the notes.

## Try it

```bash
cp -r blueprint/project /tmp/shop && cd /tmp/shop && git init -q && git add -A && git commit -qm "Start"
claude "Do the request in requests/quantity-discount.md"
```

Watch for three things: Claude looks for the note about rounding (only if you copied `home/knowledge`), the Stop hook runs the tests, and
`cat .env` is refused.

## Take it over

1. Copy `project/.claude` into your repository, and change the test command in `settings.json` (it is there twice) and in `CLAUDE.md`.
2. Merge `home/.claude/settings.json` into yours. Do not overwrite your file.
3. Put [`kit/long-task.sh`](../kit/long-task.sh) into your `PATH`.
4. Replace the example rules. A rule that does not fit your project is worse than none.

## What is left out on purpose

| Left out | Why |
|---|---|
| Plan mode as the default | It cost 14% more on long tasks for the same result ([plan mode](../docs/plan-mode.md)) |
| A checklist rule in `CLAUDE.md` | No better in long sessions, and more text to carry |
| A search tool | grep is enough for a few hundred notes ([kb](../docs/kit.md#kbpy) when you have thousands) |
| A search subagent | It cost more in the only case that was tried ([several agents](../docs/agents.md)) |
| `bypassPermissions` | For containers only |
