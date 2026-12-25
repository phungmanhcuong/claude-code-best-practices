# Contributing

Thanks for helping. A run that disagrees with a page here is the most useful thing you can send.

## Set up

```bash
git clone https://github.com/phungmanhcuong/claude-code-best-practices && cd claude-code-best-practices
uv sync
```

## Check your change

```bash
uv run ruff check . && uv run ruff format --check .   # lint and format
uv run mypy tools                                     # types (strict)
uv run pytest                                         # the kit, the data and the docs
```

The tests need no Claude, no network and no API key: a stand-in plays `claude`. CI runs them on Python 3.10, 3.13 and 3.14 and on macOS.

## Rules for changes

- **A practice needs a measurement.** Say which runs show it, how many there were, and what they do not show.
- **Data first.** Put the rows into `docs/data`, and let the page follow from them.
- **Report what did not work, too.** It saves others the same test.
- **Keep the kit small**, and its prompts as they were tested. A changed prompt is a new way of working and needs runs of its own.

## Docs

`docs/results.md`, `docs/facts.md` and the charts are generated. After a change in `docs/data`, run:

```bash
uv run python tools/gen_docs.py
```

`tests/test_docs.py` fails when a generated file is out of date, a link is broken, or a number on another page no longer matches the
data.
