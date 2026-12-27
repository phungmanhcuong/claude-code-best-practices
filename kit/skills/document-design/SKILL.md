---
name: document-design
description: Suggested help for creating or restyling a document for a reader - an HTML report, a PDF, a Word file, slides, a workbook, or a page with diagrams or charts. Offers one colour theme for the whole document from Sanzo Wada's Dictionary of Color Combinations with enough contrast in light and dark, and a check of the finished page for text that is hard to read and labels that leave their box.
---

# Document design

These are recommendations, not rules. Take the parts that help, and leave them when the user, a brand or the content asks
for something else.

The tool is `doctheme`. If the command is not installed, run `python3 <this skill's folder>/doctheme.py`.

1. **Theme.** `doctheme make 161 --to css` (blue and brown) and paste the result into the page. For another mood pick a
   number from `doctheme list`. Keep one palette for the whole document, and for its next versions. Other colours are fine, too:
   the check in step 4 works with any.
2. **Write** with the variables:

   | Variable | For |
   |---|---|
   | `--paper`, `--surface` | page; cards, table heads, large boxes: most of the area |
   | `--ink`, `--muted` | text; captions and notes |
   | `--edge`, `--line` | arrows and borders that mean something; dividers and grid lines |
   | `--accent`, `--on-accent` | links, and **one** focal point in a figure: its fill, and the text on it |
   | `--s1` ... `--s4` | lines, bars, coloured borders. Never text |
   | `--f1` ... `--f4` | soft fills behind `--ink` text |

3. **Diagrams** (inline SVG): boxes with a soft fill, a border and `--ink` text. Set text colour with
   `style="fill:var(--ink)"`: SVG text is black by default and disappears in dark mode. Make a box wide enough:
   characters x font size x 0.6, plus 24 px; break longer labels into `<tspan>` lines. Never let colour alone carry a
   meaning: add a label, a dash pattern or a shape.
4. **Check.** `doctheme check page.html` looks at the page in light and dark. Correct what matters and run it
   again; a finding you leave on purpose is fine. It cannot see whether the content is right, or judge looks: open a screenshot for that.

Other formats take the same palette:

| Format | How |
|---|---|
| matplotlib | `doctheme make 161 --to matplotlib`, paste before the first plot |
| Word, PowerPoint, Excel | `doctheme make 161 --to json`, the `light` values, without `#` |
| Mermaid | `doctheme make 161 --to mermaid`, as the config file |
| PDF | print the checked HTML page |

A palette is named by its number in the book ("palette 161"). Do not invent names, moods or history for it.
