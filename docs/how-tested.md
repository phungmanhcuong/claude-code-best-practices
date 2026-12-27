# How it was tested

## Long tasks (294 runs)

| | |
|---|---|
| Program | Claude Code 2.1.354 through the Agent SDK, Claude Haiku 5.5, 24 and 25 December 2026 |
| Why this model and window | A 100k window makes a task of one hour larger than the context, as a very long task is for every model. And a run costs little, so there could be many |
| A run | A fresh copy of a real repository in a box of its own: no network, no tests of the grader, nothing else visible |
| Tasks | Long features and repairs in Python and JavaScript: Jinja, marshmallow, Bottle, Python-Markdown, Commander, two AWS simulators, mockkit |
| Grading | Hidden tests, 13 to 174 for each task, and the repository's own tests. *Passed everything*: all hidden tests pass and no old test breaks |
| Questions from Claude | Answered with the first option |

**Two rounds.** Seven tasks chose the way of working. Five others, never used for a choice, checked it. Only the second round is a fair
estimate.

**Fixed before the first counted run:** the question, the ways, the tasks, the measures, and what counts. Later changes were written down
with a reason. The larger ones:

- Runs that Claude Code itself gave up count as they are: that is a result of the setting.
- Runs broken by the machine, a restart or a rate limit do not count and were repeated.
- One hidden test of `s3-events` allowed only one of two fair readings. It was corrected, and all runs were graded again.
- After the first round at high effort, the ways were compared at medium effort.

**The range.** 95% ranges are over the tasks (Student's t): they say what other tasks of this kind might show. An earlier version of this page drew
the runs again within each task. With one or two runs that gives ranges that are too narrow.

## Plan mode (165 runs)

Claude Opus 5.6 at high effort, eight long and two small tasks, three to five rounds. Plans were approved at once and unread. Tests that
the request did not decide were left out for all ways alike; counted with them, 35 of 38 runs were solved without a plan and 32 of 38
with one, which is no more than chance. The dollars of Claude Code agreed with a separate log of the API answers.

## Setups on large repositories (1,412 runs)

Claude Sonnet 5.5, and Opus 5.5 in one setup, on 100 tasks from the history of Django, Prometheus and Vite and with planted bugs: 28 to look for promising setups (476
runs), 72 held out to check them (936 runs). A run counts as solved when the tests of the repository pass.

## Settings and behaviour (406 runs)

Claude Code 2.1.326, headless, Haiku 5.5 and Sonnet 5.5. Each statement had a control: the same run without the setting. Each question on
behaviour had five runs for each case on a small project with planted bugs.

## Knowledge search

262 notes on eight projects, written for the test, and 2,042 with filler from public documentation. Questions were asked in three ways: by
name, in other words, and by a situation.

## Documents (45 runs)

Claude Code 2.1.354, 27 December 2026, in a box of its own. Five requests, three ways, Haiku 5.5 twice and Sonnet 5.6 once for each. The
requests were written before the first run, and every run counts. In the two ways with skills the prompt named them. The check was corrected on
other pages before the runs, not after them. It is part of the skill that it judges; axe-core 4.14 is the second judge.

## The kit and the blueprint

The tests of this repository use a stand-in for Claude. On 25 December 2026 the parts were also tried with real Claude Code 2.1.354 and
Haiku 5.5 on Linux: one complete run of `long-task.sh` with a small request (9 sessions, $0.08), the guard, the Stop hook, the reviewer
and the skill of the [blueprint](../blueprint/README.md). The first run of the script did not finish, and led to the rule that two idle
sessions end it. The sandbox was not running in these tries.

## Who did it

The tests were planned, run, graded and written up by Claude agents, with a person who set the questions and the budget. The numbers on
the pages are computed from [`data/`](data) by [`tools/gen_docs.py`](../tools/gen_docs.py), or checked against it by the tests. No
outside party has repeated them.

## The data

| File | One row is |
|---|---|
| [`long-tasks.csv`](data/long-tasks.csv) | One counted run of the long tasks; [`ways.csv`](data/ways.csv) explains the column `way` |
| [`summaries.csv`](data/summaries.csv) | One compaction, and how much of the request its summary kept |
| [`plan-mode.csv`](data/plan-mode.csv) | One run of the plan-mode study; also pilots and broken runs, marked in `status` |
| [`setups-screen.csv`](data/setups-screen.csv), [`setups-confirm.csv`](data/setups-confirm.csv) | One setup on large repositories |
| [`similar-projects.csv`](data/similar-projects.csv), [`similar-ideas.csv`](data/similar-ideas.csv) | One project, or one idea and how many projects have it |
| [`facts.csv`](data/facts.csv), [`behaviour.csv`](data/behaviour.csv) | One statement or question |
| [`documents.csv`](data/documents.csv) | One page: its findings in light and dark mode together |
| [`search-notes.csv`](data/search-notes.csv), [`search-code.csv`](data/search-code.csv) | One kind of search |
| [`search-tokens.csv`](data/search-tokens.csv) | One question answered by Claude Code |

The hidden tests are not in this repository.
