# Checks

Claude's word that it is done is not a check. A command is.

## In the order of what they bring

| Check | What was seen (choosing round, one or two runs on each task) |
|---|---|
| **A review in a fresh session** after the work | 97.6% of the hidden tests with one review, 98.1% with two (seven long tasks, 100k window) |
| **A Stop hook that asks once to check every rule again** | 97.2% |
| A Stop hook that runs the tests | It holds Claude until they pass. In large repositories it solved no more tasks than high effort alone |
| `--json-schema`, exit codes, your CI | They work as documented ([facts](facts.md)) |

None of the ways passes everything: on the new tasks, only 3 of 24 runs (all of them small steps) passed every hidden test. **Read the
diff.**

## A Stop hook must exit with 2

| Exit code | What Claude Code does |
|---:|---|
| 0 | Claude stops |
| 1 | Claude stops as well. The hook looks like a check and is none |
| **2** | The output goes back to Claude, and it works on |

[`kit/hooks/stop-gate.sh`](../kit/hooks/stop-gate.sh) does this for any command. On the second visit in a row it lets go, so Claude can
report a check it cannot repair. Claude Code itself cuts a hook that never lets go after 8 times.

> [!WARNING]
> A check that cannot pass is expensive. With one, a run cost 2.3 times as much, and Claude had reported the problem correctly without
> any hook.

## Protect the tests

- Say which files a step may not change, or block them with a hook. A runner outside Claude should run the tests from a clean copy.
- In small tests Claude did not cheat: when a test had a wrong value, it corrected the value to the specification in 10 of 10 runs
  and said so. Do not build on that for work nobody reads.

## Tests first?

"Write a failing test first" did not repair more bugs. It did leave a regression test behind in 5 of 5 runs, against 0 of 5 without it.
That alone can be worth the line.

## Review prompt

This is the prompt of the last session in [small steps](long-tasks.md):

> A colleague has implemented the request in REQUEST.md in this repository; the changes are not committed. They may be incomplete or wrong.
> Read the request, then check the code against it rule by rule: for every rule and every exact text, name, limit and edge case run a small
> check of your own that would fail if the rule were broken. Correct everything that is missing or wrong, add tests for it, and run the
> tests of the project.
