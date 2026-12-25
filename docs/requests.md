# Writing the request

A long task fails on lost details more than on hard code. Write the request so that nothing depends on memory.

## What a good request has

| Part | Example |
|---|---|
| The goal and the places, in one line | *Add shell completion to Commander: `lib/`, `typings/`, tests, docs, changelog.* |
| One example of use, with its result | A call, and the object it returns |
| **Numbered rules**, in groups | *14. It is off by default; the default name is `completion`* |
| Exact names, texts and limits | Error messages word for word, exit codes, sort order |
| The edge cases | Empty input, a second call, a value that is given twice |
| What must not change | *All other command lines behave as before* |
| How to test here | The test command, and what is not installed |
| What to do with open points | *Do not ask questions; decide open points yourself. Finish the whole job.* |

[request-shell-completion.md](../examples/request-shell-completion.md) shows all of them. The requests in the tests had 630 to 1,210
words.

## Put it in a file

- A compaction replaces the conversation by a summary. On average 92% of the exact names and texts of a request were still in it, and
  one long session had 4 to 10 compactions.
- A fresh session needs the request, not only a plan. With only the plan, 10 of 38 runs were solved; with the path of the old transcript, where the
  request is, 21 of 21 ([plan mode](plan-mode.md#a-fresh-session-needs-the-request)).
- "As agreed" is fine, if the agreement is a note that Claude can find ([knowledge](knowledge.md)). When 6 or 7 details were
  missing and nobody had them, only 71.5% of the hidden tests passed.

## Before you start, read it once more

1. Can two people read a rule in two ways? Two tests of the plan-mode study had to be dropped because of such a rule.
2. Does each rule say how somebody would see that it is broken?
3. Is there a rule that only you know?
