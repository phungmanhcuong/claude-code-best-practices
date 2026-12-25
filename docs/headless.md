# Headless runs

`claude -p "..."` runs one session without a person. What to set, and what was seen when it was tried:

| Need | Flag | Seen |
|---|---|---|
| Take tools away | `--tools "Read,Grep,Glob"` | Only these are left. **`--allowedTools` takes nothing away**: it only approves in advance |
| Take single tools away | `--disallowedTools "Edit,Write"` | Gone, but back after `--resume` unless you give the flag again |
| Never wait for a person | `--permission-mode dontAsk` | Runs what is approved, denies the rest |
| Edit files without asking | `--permission-mode acceptEdits` | Edits run; commands still need approval |
| A spending limit | `--max-budget-usd 2` | Ends with `error_max_budget_usd` and exit code 1 |
| A limit on turns | `--max-turns 25` | Ends with `error_max_turns` and exit code 1. It is not in `--help` |
| An answer for a program | `--json-schema '{...}'` | The checked JSON is in `structured_output` |
| Its own copy of the code | `--worktree name` | Works on its own branch |
| Long input | A file path in the prompt | More than 10 MB on standard input is refused |

Without a mode, a headless run starts in the normal mode and an edit that nobody approved is denied, not done.

## Rules for a script around Claude

- **Read `is_error` and the exit code**, not only the text.
- **Let the script run the tests**, not Claude alone. Give its own exit code when a step failed or was blocked: a run that ends with 0
  shows green in CI.
- **Set a time limit** in the script. No flag above ends a call that hangs.
- **Wait after a rate limit** and repeat the same step. In the tests here, 11 runs were ruined by one and had to be repeated.
- **Look at the model that answered.** With `--model haiku --permission-mode plan`, Sonnet answered in 3 of 3 runs. The reason was not
  examined.

[`long-task.sh`](../kit/long-task.sh) stops at the first error and goes on from there when you start it again. It has no time limit and no
spending limit of its own; `--max-budget-usd` behind the request applies to each session.
