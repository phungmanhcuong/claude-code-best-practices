# Instruction files

## What is loaded, and when

| File | Loaded |
|---|---|
| `CLAUDE.md`, `CLAUDE.local.md` in the project | At the start |
| `~/.claude/CLAUDE.md` | At the start, also with `--setting-sources project,local`. `claudeMdExcludes` keeps it out |
| `CLAUDE.md` in a subfolder | When a file in that folder is read |
| `.claude/rules/*.md` without `paths:` | At the start |
| `.claude/rules/*.md` with `paths:` | When a matching file is touched |
| `AGENTS.md` | Only when there is no `CLAUDE.md` beside it |
| `@path` imports | Up to four levels deep |
| `CLAUDE.md` of a folder from `--add-dir` | Only with `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1` |

Each line was tried ([facts](facts.md#instruction-files)).

## Keep it short

Anthropic recommends [fewer than 200 lines](https://code.claude.com/docs/en/memory). What the tests add:

- A file of 409 lines was obeyed as well as one of 11 lines, but **cost 1.8 times as much** on a short task.
- On large repositories, neither a short file, a long one nor the one from `/init` solved visibly more tasks (28 tasks, one run each: only
  a large effect would have shown).
- A line that asks for a checklist file made long sessions no better: more text to carry through each compaction.

So write down what Claude cannot find out by itself: decisions, traps, the test command. Leave out what the code already says.

## What must always happen belongs in a hook

A sentence in CLAUDE.md is a request. A hook or a permission rule is a rule ([safety](safety.md)).

| Need | Use |
|---|---|
| Claude should know it | `CLAUDE.md` |
| Only for some files | A rule with `paths:` |
| A procedure that is needed now and then | A skill |
| It must happen, or must not | A hook or a permission rule |
| It runs without you | A script around `claude -p` |

A skill with `disable-model-invocation: true` is started by you only, never by Claude.
