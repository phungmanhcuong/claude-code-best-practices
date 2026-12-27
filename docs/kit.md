# The kit

Four tools and a skill. Each works alone; copy what you need.

| File | What it is |
|---|---|
| [`long-task.sh`](../kit/long-task.sh) | One long task in small, fresh sessions |
| [`settings.json`](../kit/settings.json) | Medium effort, a 100k window and summary rules for Haiku 5.5 |
| [`kb.py`](../kit/kb.py), [`CLAUDE.md`](../kit/CLAUDE.md) | Search and keep notes; the text that tells Claude to use it |
| [`hooks/`](../kit/hooks), [`settings.guard.json`](../kit/settings.guard.json) | A guard for commands and files, and a gate that holds Claude until a check passes |
| [`skills/document-design/`](../kit/skills/document-design/SKILL.md) | A suggestion for pages and diagrams: colours, and a check of the finished page ([guide](documents.md)) |

## long-task.sh

```bash
long-task.sh REQUEST.md [more options for claude]
```

| Variable | Default | Meaning |
|---|---|---|
| `MODEL` | `claude-haiku-5-5` | Model of all sessions |
| `EFFORT` | `medium` | Effort of the plan and the steps |
| `REVIEW_EFFORT` | as `EFFORT` | Effort of the review |
| `WINDOW` | `100000` | Compaction window |
| `MAXSTEPS` | `12` | Most step sessions in one start |
| `CLAUDE` | `claude` | The command to run |

- The state is in `.long-task/` of your repository, which git is told to ignore. Delete that folder to begin again.
- It runs with `acceptEdits` and commits nothing. Commands need your approval in advance with `--allowedTools`
  ([which ones](long-tasks.md#let-claude-run-commands)); refused ones are printed.
- Commit your own work first. The script tells you when it finds changes, because the review cannot tell them apart.
- Another request in the same repository is refused while one is under way.
- It stops when a session fails, and when two sessions in a row did not finish a step.
- Exit code 0: done. 1: stopped or steps are still open; start the same command again. 2: wrong call.

> [!NOTE]
> The prompts are word for word those of the tests. The tests drove Claude through the Agent SDK; the script does the same with `claude -p`.

## kb.py

```bash
kb search retry limit attempts backoff     # 6 to 12 words work best
echo "Retries stop after 3 attempts." | kb add "How often we try again" --kind decision --project shop
kb past error text or decision             # search earlier sessions of this project, also what a compaction dropped
kb status
```

| Setting in `~/.kb.json` or `.kb.json` | Default |
|---|---|
| `notes` | `["~/knowledge"]` |
| `code` | `["."]` |
| `model` | The small model that `setup` loads |

- `setup` installs three Python packages in a folder of its own and loads one 64 MB model
  ([blink-code-16M](https://huggingface.co/minishlab/blink-code-16M), MIT license), whose checksum it compares. `setup --words-only`
  loads nothing.
- After that nothing leaves your machine. The index is one SQLite file in `~/.cache/kb` and follows changed files by itself.
- `kb hook` can add notes to each long request by itself. In the tests this was no better than letting Claude search.

## hooks

| File | Event | Exit code |
|---|---|---|
| [`guard.py`](../kit/hooks/guard.py) | `PreToolUse` | 2 blocks the call and tells Claude why; also on a crash |
| [`stop-gate.sh`](../kit/hooks/stop-gate.sh) | `Stop` | 2 while the check fails, 0 on the second visit in a row |

`GUARD_RM_OK` lists folders that `rm -r` may remove. Each blocked call is one line in `.claude/guard-log.jsonl`.
`STOP_GATE_TIMEOUT` is the time limit of the check in seconds (300); macOS has no `timeout` command, so there the check has no limit.
