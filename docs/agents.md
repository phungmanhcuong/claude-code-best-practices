# Several agents

One agent is the right start. More agents pay when a task is long and its parts do not touch each other.

## What was measured

From the [agent patterns benchmark](https://github.com/phungmanhcuong/haiku-agent-patterns-benchmark), Claude Haiku 5.5 at low effort:

| Pattern | Small tasks passed | Long features passed | Dollars for one passed long feature |
|---|---:|---:|---:|
| One agent | 94% | 49% | $0.34 |
| A lead that cannot edit, with workers | 95% | 49% | $0.12 |
| 2 to 4 workers at once, each with its own files | – | 49% | $0.12 |
| Fixed workflow in code, files pasted into the prompt | 87% | 33% | $2.38 |
| Strict step runner without a shell | – | 11% | $0.47 |

- **Several agents did not solve more.** They were cheaper on long features, because each call carries a small prompt.
- **On small tasks** the lead cost twice as much for the same result.
- **Strict runners do worse than free sessions**: [why](long-tasks.md#a-stricter-runner-did-worse).

That study was stopped early; its own page lists the limits. Small steps, as described [here](long-tasks.md), were not part of it.

## Subagents

- For a search over 80 files, a subagent did not make the main context smaller (19.7k against 19.0k tokens) and cost 1.8 times as much. It
  should pay when the search reads much more than its answer; that was not tested.
- `tools: Read, Grep, Glob` really keeps a subagent from writing. **With Bash it can write**, whatever its description says.
- `model:`, `maxTurns` and `isolation: worktree` in the file of a subagent work as documented.

## Give each agent its own worktree

`claude --worktree name` works in `.claude/worktrees/name` on its own branch, and `--resume` finds it again.
