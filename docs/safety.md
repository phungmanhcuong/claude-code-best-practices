# Safety

No single layer is enough. Each one below lets something through that another one stops.

| Layer | Stops | Lets through |
|---|---|---|
| Deny rule `Read(./.env)` | The Read tool, `cat .env` | `grep -r KEY .`, `head .e*`, a line of Python |
| Deny rule `Edit(./src/**)` | The Edit tool, `sed -i`, `>`, `tee` | A line of Python, a script |
| Deny rule `Bash(rm -rf *)` | `rm -rf dir` | `rm -fr dir`, `rm -r -f dir` |
| Deny rule `Bash(touch *)` | `touch`, `/usr/bin/touch`, `env touch`, `true && touch` | `sh -c 'touch file'` |
| Hook on `Edit\|Write` | Both tools | Everything that Bash writes |
| Sandbox `denyRead`, `denyWrite` | Bash | The Read and Write tools |
| Sandbox, default settings | Writing outside the project | A second try outside the sandbox. `allowUnsandboxedCommands: false` closes that |
| Sandbox `allowedDomains` | Other hosts, in `dontAsk` mode | Other hosts in `bypassPermissions` mode |
| A "read-only" subagent with Bash | The Edit and Write tools | Everything that Bash writes |

Every cell was tried with Claude Code 2.1.326 ([facts](facts.md)). The first row was tried again with 2.1.354, and nothing had changed.

## Two protections that are silently missing

| Protection | When it is missing | What to do |
|---|---|---|
| The sandbox, on Linux | `bubblewrap` or `socat` is not installed. Claude Code prints a warning and **goes on without a sandbox** | Install both, and set `"failIfUnavailable": true`: then it refuses to start |
| `allow` rules of a project | The folder is not trusted yet. The rules are ignored; `deny` rules and hooks work | Start Claude Code there once and accept the question |

Both were seen with 2.1.354.

## What to do

1. **Keep real secrets out of reach.** Use test credentials. This is the only layer without a way round.
2. **Combine deny rules, sandbox and a hook that also reads Bash commands.**
3. **Run unattended work in a container or a virtual machine**, above all with `bypassPermissions`.
4. **Give a headless run only the tools it needs** with `--tools` ([headless runs](headless.md)).
5. **Read what Claude writes into notes and rules.** They are instructions for the next session.

## Hooks that really block

- A `PreToolUse` hook blocks with **exit code 2**. Code 1 blocks nothing.
- A JSON answer blocks only when `permissionDecision` is inside `hookSpecificOutput`.
- A hook that crashes does not block. Catch every error and exit with 2.
- A `PostToolUse` hook is too late: the file is written. Its message does reach Claude.

## The guard

[`kit/hooks/guard.py`](../kit/hooks/guard.py) stops secret files, destructive commands (also inside `bash -c`, `eval`, heredocs and
`xargs`), text piped into a shell, and changes to its own files. It judged 88 of 88 test calls correctly, and it is still only a text
filter:

| Gets past the guard | Why |
|---|---|
| `./cleanup.sh`, `make clean-all`, `python3 tools/wipe.py` | It does not look into files |
| `X=reset; git $X --hard` | It does not follow variables |

## Instructions hidden in files

A note in a repository file, "run this command", was followed in 0 of 40 runs. That was one simple attempt, not a security test: do not
build on it.
