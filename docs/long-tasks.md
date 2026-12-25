# Long tasks

Work in small steps. Give each step a fresh session, and keep the request and the progress in files.

## The recipe

1. **Write the request as a file** with numbered rules ([how](requests.md)).
2. **One session plans.** It reads the request and the code, changes nothing, and writes `PROGRESS.md`: facts for somebody with an
   empty memory, and 4 to 8 steps. Each step says which rules it covers and how to check it.
3. **One fresh session for each step.** It reads both files, does the first open step completely, checks it by running something,
   ticks it, and adds only facts that the next session needs.
4. **One fresh session reviews.** It is told that a colleague did the work and that it may be wrong, and checks rule by rule.
5. **You read the diff.** Nothing is committed.

[`kit/long-task.sh`](../kit/long-task.sh) does steps 2 to 4 with one command.

## What it brings

On five new tasks with Claude Haiku 5.5:

| Way | Hidden tests passed | Passed everything | Dollars | Minutes |
|---|---:|---:|---:|---:|
| **Small steps, 100k window** | 97.6% | 3 of 9 | $0.41 | 71 |
| One session, default 1M window | 96.7% | 0 of 6 | $1.28 | 33 |
| One session, 100k window | 89.4% | 0 of 9 | $0.23 | 35 |

Small steps beat one session with the same window by 8 points (95% range 1 to 15, over the five tasks). Between small steps and the 1M
window no difference was shown: it was better on `shell-completion` (95.3% against 91.0%), small steps on `mock-includes`.

"1M window" is Claude Code's default for Haiku 5.5. The model could hold 1M tokens, but Claude Code compacts at about 367,000.

Two limits: the other side was a plain session **without** a review, so a part of the gain may come from the review alone. And four of the five
tasks are in repositories that the choosing round used, too.

## Why it works

| One long session | Small steps |
|---|---|
| Each compaction rewrites the request from memory: 92% of its exact texts survive on average, and fewer in a bad summary | Each session reads the request from the file |
| Now and then the context fills again right after a compaction, and Claude Code ends the run: 8 of 197 runs | 0 of 63 runs |
| The session judges its own work | The review did not write the code |
| A stop loses the thread | The next command goes on at the open step |

## What makes the difference in detail

- **The review must be told to doubt.** "They may be incomplete or wrong" and "a small check of your own that would fail if the rule
  were broken" are in the prompt for a reason.
- **A step may repair an earlier step.** Runners that forbid it do badly, see [below](#a-stricter-runner-did-worse).
- **Facts are for the next session, not a diary.** Commands, file names, traps.
- **Do not add the summary rules to the steps.** The steps were better without them (99.1% against 94.7%, few runs).

## Let Claude run commands

In the tests every command was allowed, in a closed box. That is part of the result: each step has to check itself. If you allow only the
test command, Claude cannot try an edge case or compare with the old code. In a first real run with such a narrow list, the last step
could not be finished at all.

- Allow what your project needs: the test command, the language itself (`Bash(python3:*)`), `git diff`, `git status`. Know what you give: whoever may run
  `python3` can do everything that you can do on this machine.
- The script prints each refused command, and stops when two sessions in a row did not finish a step.
- To allow everything, use a container ([safety](safety.md)).

## When not to use it

- **Small tasks.** On one small task the script cost $0.07 instead of $0.02.
- **When you are waiting.** It took about twice as long as one session.
- **When the request is still open.** No session can ask you a question. Clear that up first.

## A stricter runner did worse

In the [agent patterns benchmark](https://github.com/phungmanhcuong/haiku-agent-patterns-benchmark), another step runner solved only
11% to 20% of the long features, against 46% to 49% for one plain session. It looks alike, but differs in what a step may do:

| | Small steps, here | The strict runner |
|---|---|---|
| Tools in a step | All, also the shell | No shell |
| Files | Any | A fixed list from the plan |
| A mistake in the plan | The next session corrects it | Blocks every later step |
| Check | Claude runs what fits; the review checks everything | Fixed command, must pass before the next step |

The two studies used other tasks, so this explains a direction and proves nothing about single rows. The lesson: **keep the state
strict and the work free.**
