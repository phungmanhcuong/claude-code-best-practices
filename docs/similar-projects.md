# Similar projects

204 public repositories about work that is too long for one session were read, and the 100 that fit best were chosen. The question: what do
they do that [small steps](long-tasks.md) do not, and who has shown that it helps?

**The short answer: many good mechanisms, hardly any test.** 17 of the 100 give a number. In what was read, two repeat every case against a
plain agent (three runs each), and neither shows more solved coding tasks.

## What they add to small steps

A count says how many projects describe the idea, not that it works.

| Mechanism | Of 100 | What it does |
|---|---:|---|
| Hard limits for money and rounds | 24 | Ends a run that goes in circles |
| A check after every step | 23 | A fresh session checks each step before the next builds on it |
| Review, repair, check again | 23 | The repair of the review is checked, too |
| Parallel steps in separate copies | 20 | Saves time |
| The checker needs its own evidence | 19 | A fault counts only with a command that shows it |
| The runner runs the tests, not Claude | 18 | "Done" is an exit code |
| State that only a tool may change | 16 | Nobody ticks a step by mistake |
| Several reviewers | 13 | Each looks at something else |
| One verdict for each requirement | 12 | No rule can be forgotten unseen |

All 40 mechanisms: [similar-ideas.csv](data/similar-ideas.csv). The 100 projects with commit, stars and license:
[similar-projects.csv](data/similar-projects.csv).

> [!NOTE]
> Some of these ideas are being tested here on larger tasks: a check after every step, a divided review, tests by the runner, and checks
> written before the code. The results will be on their own page, also if nothing helps.

## Numbers they give

These are the projects' own numbers, compared with the source at the commit in the table. They were not repeated here.

| Project | What it says | What to keep in mind |
|---|---|---|
| [LongHorizon-Harness](https://github.com/AMAP-ML/LongHorizon-Harness) | Terminal-Bench 2.1: 69.7 → 77.2, with 24% fewer tokens, against Claude Code with the same model | The README names no number of runs and no range |
| [LoopX](https://github.com/loopx-project/loopx) | Mean reward 0.49 against 0.42 for plain Codex on 46 long tasks | Solved by the strict measure: 7 of 46 for both |
| [har](https://github.com/os-factory/har) | 17 of 26 solved against 15 of 26, at 1.7 times the cost | It says itself that this does not show a gain (p = 0.625) |
| [planning-with-files](https://github.com/OthmanAdi/planning-with-files) | 5.0 turns to go on after a lost context, against 13.3 without files | Three runs a case; it saves turns, not faults |
| [Frame](https://github.com/kaanozhan/Frame) | 18.5% fewer input tokens | 16 of 16 solved with and without; one run each |
| [oh-my-agent](https://github.com/first-fluke/oh-my-agent) | 1.7 to 3.5 times the cost of plain Claude Code | One request |
| [agy-staff](https://github.com/keli-wen/agy-staff) | 13 to 26 minutes a task instead of 2 to 8 | Solved the same or one fewer |
| [ai-prd-workflow](https://github.com/nurettincoban/ai-prd-workflow) | On one of two projects, a check script made two of three runs worse | The agents trusted its silence |

The last four are the most useful: **more agents cost more, and a check that says nothing is easily taken for a yes.**

## How they were read

- One call of Claude Haiku 5.5 for each repository. Every statement needed a short quote, and a script looked for it in the named file: 95%
  were found, the rest was dropped. For 20 random projects all 188 quotes were compared again with GitHub, and all were there.
- Only the main documents and prompts were read. An idea that is only in the code can be missing.
- Link lists and tools for other purposes were left out.
- Nothing was installed or run. What the projects can do in real use is **not judged here**.
