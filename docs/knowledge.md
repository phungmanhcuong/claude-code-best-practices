# Knowledge and search

Decisions, traps and commands belong in short notes. Two things matter: that Claude is told to look, and which words it searches for.

## Tell Claude that the notes bind

Seven long tasks, with 6 or 7 details of each request only in a folder of 262 notes:

| What Claude has | Hidden tests passed |
|---|---:|
| No notes, details missing | 71.5% |
| Notes and the instruction to look, small steps, grep | 96.9% |
| Notes and the instruction to look, small steps, `kb` | 97.3% |
| The right notes pasted into the request | 96.6% |

With the instruction, Claude found nearly every note it needed, with grep as well as with a search tool. The instruction is in
[`kit/CLAUDE.md`](../kit/CLAUDE.md).

## Give Claude access to the folder

Claude Code searches only in the project. A folder in your home is refused, by the Read tool and in the shell, until you add it to
`~/.claude/settings.json`:

```json
{ "permissions": { "additionalDirectories": ["~/knowledge"] } }
```

## Search words first, then the tool

How often the right note was in the first 3 results (786 questions):

| Search | Question as it is | 6 to 12 search words written by Haiku |
|---|---:|---:|
| Keywords | 66.7% | **92.4%** |
| Keywords and a small model (64 MB) | 72.8% | 93.6% |
| Keywords and the largest model tried | 76.6% | 96.2% |

Good words bring 26 points. A larger embedding model adds 0 to 3, and took 200 to 1,600 times as long to index.

Good search words are the words of the question, synonyms, and names that may occur in the answer: *retry limit attempts backoff
max_retries SQS*.

## Is a search tool worth it?

| Folder | Tool | Right | Tokens for one question |
|---|---|---:|---:|
| 262 notes | grep | 98% | 70k |
| 262 notes | `kb` | 94% | 56k |
| 2,042 notes | grep | 91% | 107k |
| 2,042 notes | `kb` | 88% | 60k |

- **Up to a few hundred notes, grep is enough.**
- **With thousands, `kb` saves 44% of the tokens.** grep was right a little more often; with 80 questions that is within the noise.

## Writing notes

- One topic in each note, and a title that says the point: *Retries stop after 3 attempts*, not *Notes on retries*.
- A line `Project: name`. `kb` then prefers notes of your own project.
- Keep decisions, causes of traps, and commands that are not obvious.
- Correct an old note instead of adding a second one.

> [!NOTE]
> Notes that Claude wrote after one task did little for the next task in the same repository: 98.0% with them and 97.0% without, on
> four tasks. Keep them for decisions and traps, not as a way to work faster.
