# Plan mode

Plan mode is a tool for finding out what you want. It is not a way to save money.

## What it costs

Claude Opus 5.6 at high effort, 165 runs, every request clear and complete. All runs without a plan were solved, so a gain in quality had no room to
show; this measures the price:

| Way | Long tasks solved | Cost against no plan |
|---|---:|---:|
| No plan | 38 of 38 | 1.00 |
| Plan mode, then work in the same session | 38 of 38 | 1.14 (95% range 1.07 to 1.21) |
| Plan mode, then a fresh session with **only the plan** | **10 of 38** | the runs cost as much, but most are lost |
| The same, with the path of the old transcript | 21 of 21 | about 1.46 |

On two small tasks Plan mode cost 1.4 times as much. With Sonnet 5.5 in large repositories it solved 6 points more, but the range
starts at 0, and it cost 3.2 times as much; more effort brought more for less ([effort](effort.md)).

## When to use it

| | |
|---|---|
| ✅ The request is open, or a wrong direction would be expensive | Read the plan and correct it. That is its purpose, and **no test here measured it**: all plans were approved unread |
| ✅ You want to learn how Claude sees the code | |
| ❌ The request says exactly what is wanted | Start the work |
| ❌ A change of about 100 lines | The plan costs almost as much as the change |

## A fresh session needs the request

A plan says "the 13 points of the request are the specification". The fresh session does not have them, so names, error texts and
limits get lost.

If you move a plan into a new session yourself, **give it the request, too**. This is what [small steps](long-tasks.md) do, and there it
works. The menu entry that clears the context after a plan adds the path of the old transcript: that saved the result, not the money.
