# Documents and diagrams

Claude writes a good page and then does not look at it. Labels run out of their boxes, and text disappears in dark mode. The skill
[`document-design`](../kit/skills/document-design/SKILL.md) offers two things: colours that work together, and a command that looks at the
finished page.

It is a **suggestion**, not a rule. Claude loads it when it fits the task, or when you name it. If you have a brand, keep your colours and use only
the check.

## What was seen

Five documents (a system, an incident, a sales report, a decision, a process), each as one HTML page with diagrams, in light and dark mode.
A page is *clean* when the check finds nothing in either mode.

| Way | Haiku 5.5: clean pages | Findings | Sonnet 5.6: clean pages | Findings |
|---|---:|---:|---:|---:|
| No skill | 1 of 10 | 85 | 3 of 5 | 9 |
| Two skills with a palette and colour rules, no check that runs | 3 of 10 | 38 | 4 of 5 | 3 |
| **document-design** | **10 of 10** | 0 | **5 of 5** | 0 |

A page cost about the same each way: $0.01 with Haiku, $0.09 to $0.11 with Sonnet.

> [!WARNING]
> **The skill uses the same check that counts the findings.** So the table shows that Claude corrects what a command points out, not that the
> pages are better in every way. A second tool (axe-core) looks only at the contrast of HTML text: it found a fault on one page without a skill,
> on one with the two skills, and on none with this one. Nobody rated the looks. With five Sonnet pages for each way, that gap may be chance.

**Rules about colour are not enough.** The second way told Claude to keep a contrast of 4.5 : 1. It had no command to find out whether
the page does.

## Use it

```bash
cp -r kit/skills/document-design ~/.claude/skills/        # or into .claude/skills of a project
pip install playwright                                    # only for the check; it uses Google Chrome, or: playwright install chromium
```

| Command | What it does |
|---|---|
| `python3 doctheme.py list` | Palettes whose colours stay apart, also with red-green colour blindness |
| `python3 doctheme.py make 161 --to css` | One theme for light and dark. Also `json` (Office files), `matplotlib`, `mermaid` |
| `python3 doctheme.py check page.html` | Looks at the page in both modes. Exit code 1 when it finds something |

| The check finds | It does not see |
|---|---|
| Text below the contrast of WCAG AA, also inside SVG | Text on a picture or a gradient (it says how many) |
| A label that is wider than its box | A box that is not a `<rect>` |
| A label that leaves the drawing | A line or a bar that crosses a label |
| Two labels on top of each other | Whether the content is right, and whether it looks good |

## If you want it always

A skill is a request. For a team that needs the check on every page, there is a hook. We suggest starting without it:

```json
{"hooks": {"PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command",
  "command": "python3 ~/.claude/skills/document-design/doctheme.py check --hook"}]}]}}
```

It exits with 2, so Claude reads the findings. A checker that exits with 1 looks like a check and is none
([the same as for a Stop hook](checks.md#a-stop-hook-must-exit-with-2)). This hook was tested alone, not in the runs above.

## Where the colours come from

The 348 palettes are those of Sanzo Wada's *A Dictionary of Color Combinations*, volume 1, from an
[open data set](https://github.com/mattdesl/dictionary-of-colour-combinations). Printed colours are often too light for text or
lines, so `make` changes their lightness until they pass, and keeps the hue.

**Check such data against its source.** We started from a guide written by an AI. It listed 36 "authentic" palettes of this book with their
numbers. Not one is in the data set.
