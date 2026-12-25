# Context

## What a window of 100,000 tokens really gives you

| Part | Tokens, about |
|---|---:|
| Kept free by Claude Code for the answer and the summary | 33,000 |
| Start of each session: instructions, tools, the request | 21,000 |
| **Left for the work** | **46,000** |

So the compaction comes near 67,000, not near 100,000. With a window of 133,000 it comes near 100,000.

## Why stay small at all

**The price.** A Haiku 5.5 request with a prompt over 100,000 tokens costs five times as much for each token, cached ones included
([pricing](https://platform.claude.com/docs/en/about-claude/pricing), 24 December 2026). Claude Code compacts Haiku at about 367,000
tokens by default ([model configuration](https://code.claude.com/docs/en/model-config)). This is why the default window cost about
three times as much as small steps.

**The history.** In 14 long real sessions, 98.5% of all input tokens were the earlier conversation, read again with each call.

Set the window with `autoCompactWindow` in the [settings](../kit/settings.json) or `CLAUDE_CODE_AUTO_COMPACT_WINDOW`. 100,000 is the
smallest value.

> [!NOTE]
> The price step belongs to Haiku 5.5. Look at the price of your model before you make the window smaller: without such a step the 1M
> window is the simplest good way, if the task fits.

## What a compaction loses

The summary is written by the model. Of the exact names and texts of the request it kept on average:

| | Kept |
|---|---:|
| With the summary rules below | 98% |
| Without | 92% |
| With a checklist file as an extra | 86% |

Five of 2,175 summaries were no summary at all: the model refused or answered something else. That is rare, but a long session
has many.

## Summary rules

A `PreCompact` hook prints instructions for the summary. It is in [`kit/settings.json`](../kit/settings.json):

> Write the summary for someone who continues this work with nothing else: (1) every requirement of the request that is not yet proven
> done, word for word with its exact texts, names and limits; (2) what is done and which check proved it; (3) facts found about the
> code: file, line, name, behaviour; (4) what was tried and failed; (5) the next step. Leave out the story of how you got there.

It is one hook and costs nothing. With it, one session passed 97.4% of the hidden tests instead of 87.4%. A good part of that gap is one
run without the rules that gave up, so do not expect ten points. And it does not prevent giving up: two runs with the rules
and a review did as well.

## When Claude Code gives up

If the context is full again within three turns of a compaction, three times in a row, Claude Code ends the run. It happened in 8 of
197 long one-session runs, nearly always when one file of 4,600 lines was split up. At high effort Haiku can write 35,000 to 100,000
tokens of thinking in one answer: the window fills with its own thoughts, not with files.

What helps: medium effort, and [small steps](long-tasks.md). What does not: a limit on the length of an answer
(`CLAUDE_CODE_MAX_OUTPUT_TOKENS`), because Claude Code ends the run when an answer reaches it.

## One request, one session

For the next, unrelated task the old session cost twice as much as a fresh one ($0.114 and $0.056), and both fixed it in 5 of 5
runs.
