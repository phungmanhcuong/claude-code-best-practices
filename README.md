<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img alt="Claude Code best practices" src="docs/assets/logo-light.svg" width="460">
  </picture>
</p>

<p align="center"><em>What works in Claude Code for long tasks, tested with real runs and hidden tests.</em></p>

<p align="center">
  <a href="https://github.com/phungmanhcuong/claude-code-best-practices/actions/workflows/tests.yml"><img src="https://github.com/phungmanhcuong/claude-code-best-practices/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/Claude%20Code-2.1.354-1a7f37" alt="Claude Code 2.1.354">
  <img src="https://img.shields.io/badge/python-3.10%20%7C%203.13%20%7C%203.14-3776AB?logo=python&logoColor=white" alt="Python 3.10 | 3.13 | 3.14">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="License: Apache-2.0"></a>
</p>

---

Most advice about Claude Code is opinion. This repository keeps what was measured: real runs of Claude Code on real
repositories, graded by tests that Claude never saw. It has the practices, the numbers behind them, four small tools and a skill to copy.

## Highlights

| | |
|---|---|
| 🪜 **Small steps for long tasks** | A plan file, a fresh session for each step, a review at the end: 97.6% of the hidden tests, against 89.4% in one long session with the same 100k window. Only 3 of 9 runs passed *every* test ([guide](docs/long-tasks.md)) |
| 💵 **A third of the price** | $0.41 a run, against $1.28 with the default 1M window, which passed 96.7%. It takes twice as long. The gap comes from the price step of Haiku 5.5 at 100k tokens |
| 📄 **The request is a file** | A compaction can lose rules of your request. A file cannot ([guide](docs/requests.md)) |
| 🗺️ **Plan mode is not a saving** | It cost 14% more on long tasks, and the work was solved as often ([guide](docs/plan-mode.md)) |
| 🎚️ **Effort depends on the model** | High effort helped Sonnet 5.5 and did not help Haiku 5.5 ([guide](docs/effort.md)) |
| 🔎 **Search words beat the embedding model** | Let Claude write 6 to 12 search words: the right note is in the first 3 for 92% of the questions, not 67% ([guide](docs/knowledge.md)) |
| 🛡️ **What a deny rule lets through** | `Read(./.env)` stops `cat .env`, but not `grep -r` or a line of Python ([guide](docs/safety.md)) |
| 🎨 **Let Claude check its pages** | With a skill that looks at the finished page, 10 of 10 pages had no text that is hard to read and no label outside its box; without it, 1 of 10 ([guide](docs/documents.md)) |
| 🧪 **67 settings tried** | Hooks, permission rules, the sandbox, skills, flags: [what each one really does](docs/facts.md) |

## Which way for which task

| Your task | Do this | Why |
|---|---|---|
| Small fix, up to about 100 lines | One session, no plan | Plan mode cost 1.4 times as much here and solved the same |
| Long feature with many rules, price matters | [Small steps](docs/long-tasks.md) with a 100k window | No difference in quality to the 1M window was shown, at a third of the price (Haiku 5.5) |
| Long feature with many rules, time matters | One session with the default window | Half the time of small steps |
| Long task in one session with a small window | [Summary rules](docs/context.md), **or** a review in a fresh session | Each alone passed about 97%. Both together did badly: 2 of 8 runs gave up |
| You are not sure what you want | [Plan mode](docs/plan-mode.md), and read the plan | Catching a wrong direction needs a person. This was not measured |
| The next, unrelated task | A fresh session | The old one cost twice as much for the same fix |
| Work without anybody watching | Limits, a check outside Claude, a container | [Safety](docs/safety.md) and [headless runs](docs/headless.md) |

A complete setup to copy, with every file in its place: [`blueprint/`](blueprint/README.md).

## A 30-second example

Write the request as a file, in a git repository, and start the script:

```bash
curl -fsSLO https://raw.githubusercontent.com/phungmanhcuong/claude-code-best-practices/main/kit/long-task.sh
bash long-task.sh request.md --allowedTools "Bash(python3:*)" "Bash(git diff:*)"    # commands Claude may run without asking
```

From a real run with a small request, shortened:

```text
== plan  08:09:38
   $0.009  4 turns  I wrote PROGRESS.md with a Facts section and seven steps. The repository is unchanged.
== step (7 open)  08:10:08
   $0.006  13 turns  Step 1 is done: ...
...
== review  08:12:32
   $0.020  24 turns  `slug()` now matches all five rules. One rule was broken, and I fixed it. ...
done: 9 sessions, $0.08. Look at git diff; nothing is committed.
```

You can stop it at any time and start the same command again: the state is in `.long-task/`.

> [!TIP]
> [request-shell-completion.md](examples/request-shell-completion.md) is a real request from the tests: 20 numbered rules with exact
> names, texts and limits.

## How it works

```mermaid
flowchart LR
    R[("REQUEST.md<br/>never changes")] --> P["session 1<br/>plan"]
    P --> N[("PROGRESS.md<br/>facts and steps")]
    N --> S["sessions 2 to n<br/>one step each"]
    R --> S
    S -->|"tick the step, add facts"| N
    S --> V["last session<br/>review against the request"]
    R --> V
    V --> D["git diff for you"]
```

Every session starts with an empty context and reads two files. A compaction can still happen inside a session (about one in each), but the
next session starts from the files again. Details:
[long tasks](docs/long-tasks.md).

## What was measured

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/new-tasks-dark.svg">
    <img alt="Dot plot: hidden tests passed on five new tasks for three ways of working" src="docs/assets/new-tasks-light.svg">
  </picture>
</p>

<p align="center"><em>Five long tasks that were not used to choose the way of working. All numbers:
<a href="docs/results.md">results</a>.</em></p>

**Why Haiku 5.5 and a 100k window?** For two reasons:

1. **It stands for tasks that are too big for any model.** Every model has a limit. With a small window, a task of one hour goes
   over it, so the tests show what happens beyond the limit without tasks that run for days.
2. **It is cheap.** A run cost $0.04 to $2.62, so each way could be tried on many tasks, and more than once.

That the same holds for a larger model with a much larger task is likely, but [not tested](docs/not-tested.md).

| Study | Model | Runs | Question |
|---|---|---:|---|
| Long tasks, December 2026 | Haiku 5.5 | 294 | Which way of working is best with a 100k window? |
| Plan mode, December 2026 | Opus 5.6 | 165 | Does a plan save money? |
| Setups on large repositories, November 2026 | Sonnet 5.5, Opus 5.5 | 1,412 | Do effort, plans, hooks and CLAUDE.md help? |
| Settings and behaviour, November 2026 | Haiku 5.5, Sonnet 5.5 | 406 | What does each setting really do? |
| Documents, December 2026 | Haiku 5.5, Sonnet 5.6 | 45 | Does a design skill make pages easier to read? |
| [Agent patterns](https://github.com/phungmanhcuong/haiku-agent-patterns-benchmark), December 2026 | Haiku 5.5 | 887 | One agent, or several? |

## Documentation

| Guide | What is in it |
|---|---|
| [Getting started](docs/getting-started.md) | Set up the kit in five minutes |
| [Long tasks](docs/long-tasks.md) | Small steps: how, why, and when not |
| [Writing the request](docs/requests.md) | What a request needs so that nothing gets lost |
| [Context](docs/context.md) | What a 100k window really gives you, what a compaction loses, and the price step at 100k |
| [Model and effort](docs/effort.md) | Where more effort pays, and where it does not |
| [Plan mode](docs/plan-mode.md) | What it costs, and the one way to use it that fails |
| [Knowledge and search](docs/knowledge.md) | Notes, grep, search words, embedding models |
| [Checks](docs/checks.md) | Stop hooks, reviews, tests that Claude cannot change |
| [Instruction files](docs/instructions.md) | CLAUDE.md, rules, skills: what is loaded, and when |
| [Several agents](docs/agents.md) | Subagents, leads and workers, step runners |
| [Documents and diagrams](docs/documents.md) | A suggested skill: colours that work, and a check of the finished page |
| [Safety](docs/safety.md) | What each layer stops, and what gets past it |
| [Headless runs](docs/headless.md) | `claude -p` in scripts: flags and limits that work |
| [The kit](docs/kit.md) | Every option of the four tools |
| [**Blueprint: a complete setup**](blueprint/README.md) | Every file of a good setup, in place: settings, hooks, rules, a skill, a reviewer, notes, a request |
| [Results](docs/results.md) | All tables, made from the data |
| [What settings, hooks and flags do](docs/facts.md) | 67 statements, each tried |
| [How it was tested](docs/how-tested.md) | Tasks, rules, grading, corrections |
| [Similar projects](docs/similar-projects.md) | 100 repositories with the same goal: their ideas, and which of them show a number |
| [What is not tested](docs/not-tested.md) | Open questions, and where these numbers may mislead |

## Contributing

Issues and pull requests are welcome, above all runs that disagree with a page here. See [CONTRIBUTING.md](CONTRIBUTING.md) for
the setup and how the generated pages are rebuilt. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

[Apache-2.0](LICENSE). Not affiliated with Anthropic; see [NOTICE](NOTICE).
