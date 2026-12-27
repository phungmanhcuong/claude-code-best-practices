"""The docs must not drift from the data and the kit: links resolve, generated pages equal what tools/gen_docs.py
produces now, and numbers quoted in the guides are computed here again."""

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES = [*sorted(ROOT.glob("*.md")), *sorted((ROOT / "docs").glob("*.md")), ROOT / "blueprint/README.md"]
sys.path.insert(0, str(ROOT / "tools"))
import gen_docs as g  # noqa: E402


def anchors(page: Path) -> set[str]:
    heads = re.findall(r"^#+ (.+)$", page.read_text(), re.M)
    return {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in heads}


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_links_and_images_resolve(page):
    text = page.read_text()
    targets = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:src|srcset|href)="([^"]+)"', text)
    for t in targets:
        if t.startswith(("http://", "https://")):
            continue
        path, _, frag = t.partition("#")
        target = (page.parent / path).resolve() if path else page
        assert target.exists(), f"{page.name}: broken link {t}"
        if frag:
            assert frag in anchors(target), f"{page.name}: no anchor #{frag} in {target.name}"


def test_the_readme_lists_every_guide():
    listed = set(re.findall(r"^\| \[[^]]+\]\(docs/([\w-]+\.md)\)", (ROOT / "README.md").read_text(), re.M))
    assert listed == {p.name for p in (ROOT / "docs").glob("*.md")}


@pytest.mark.parametrize("path", list(g.outputs()), ids=lambda p: p.relative_to(ROOT).as_posix())
def test_generated_files_are_up_to_date(path):
    assert path.read_text() == g.outputs()[path], f"run: uv run python tools/gen_docs.py ({path.name})"


def passed(stage, way):
    return f"{g.by_task(g.runs(stage, way), g.share):.1f}%"


def dollars(stage, way):
    return f"${g.by_task(g.runs(stage, way), g.number('dollars')):.2f}"


def test_numbers_of_the_long_tasks():
    readme, long, effort = ((ROOT / p).read_text() for p in ("README.md", "docs/long-tasks.md", "docs/effort.md"))
    for way in g.NEW_WAYS:
        assert passed("confirm", way) in readme and passed("confirm", way) in long
        solved = g.way_row("confirm", way)[3]
        minutes = g.way_row("confirm", way)[6]
        assert f"{passed('confirm', way)} | {solved} | {dollars('confirm', way)} | {minutes} |" in long
    assert f"{dollars('confirm', 'steps')} a run, against {dollars('confirm', 'one-session-1m')}" in readme
    d, low, high = g.interval("confirm", "steps", "one-session")
    assert f"by {d:.0f} points (95% range {low:.0f} to {high:.0f}, over" in long
    _, low, high = g.interval("confirm", "steps", "one-session-1m")
    assert low < 0 < high  # "no difference was shown"
    cells = [
        f"{passed('choose', w)}, {dollars('choose', w)}" for w in ("one-session-low", "one-session", "one-session-high")
    ]
    assert " | ".join(cells) in effort


def test_numbers_of_runs_that_gave_up():
    steps = [r for r in g.RUNS if "steps" in r["way"]]
    # other windows, and the answer limit that ends runs by itself, are not "one session at 100k"
    apart = {"one-session-1m", "one-session-133k", "one-session-high-133k", "summary-rules-answer-limit"}
    one = [r for r in g.RUNS if "steps" not in r["way"] and r["way"] not in apart]
    gave = [sum(int(r["gave_up"]) for r in rows) for rows in (steps, one)]
    text = (ROOT / "docs/long-tasks.md").read_text()
    assert f"{gave[1]} of {len(one)} runs | {gave[0]} of {len(steps)} runs" in text
    assert f"{gave[1]} of\n{len(one)} long one-session runs" in (ROOT / "docs/context.md").read_text()


def test_sizes_of_the_studies():
    readme = (ROOT / "README.md").read_text()
    plan = sum(r["status"] == "counted" for r in g.read("plan-mode.csv"))
    assert f"| Haiku 5.5 | {len(g.RUNS)} |" in readme and f"| Opus 5.6 | {plan} |" in readme
    facts = g.read("facts.csv")
    assert f"**{len(facts)} settings tried**" in readme and f"{len(facts)} statements" in readme
    totals = [int(r["tests_total"]) for r in g.RUNS]
    assert f"{min(totals)} to {max(totals)} for each task" in (ROOT / "docs/how-tested.md").read_text()


def test_numbers_of_plan_mode_and_knowledge():
    plan, know, context = ((ROOT / f"docs/{p}.md").read_text() for p in ("plan-mode", "knowledge", "context"))
    solved = {(r[0], r[1]): r[2] for r in g.plan_rows()}
    assert f"No plan | {solved['No plan', 'long']}" in plan
    assert f"**{solved['Fresh session, only the plan', 'long']}**" in plan
    hits = {r[0]: r for r in g.note_rows()}
    assert f"| Keywords | {hits['Keywords only'][1]} | **{hits['Keywords only'][2]}** |" in know
    for name in ("blink-code-16M (used by kb)", "embeddinggemma"):
        assert " | ".join(hits[f"Keywords and {name}"][1:]) in know
    for r in g.token_rows():
        assert f"{r[3]} | {r[4]} |" in know
    for way in ("notes-missing", "notes-pasted", "steps-notes-grep", "steps-notes-search"):
        assert passed("choose", way) in know
    kept = g.read("summaries.csv")
    for way in ("summary-rules", "one-session", "checklist"):
        share = 100 * g.mean([float(r["exact_texts_kept"]) for r in kept if r["way"] == way])
        assert f"| {share:.0f}% |" in context


def test_own_notes_are_compared_on_the_same_tasks():
    tasks = {r["task"] for r in g.runs("confirm", "steps-with-own-notes")}
    without = g.by_task([r for r in g.runs("confirm", "steps") if r["task"] in tasks], g.share)
    text = (ROOT / "docs/knowledge.md").read_text()
    assert f"{passed('confirm', 'steps-with-own-notes')} with them and {without:.1f}% without" in text


def test_the_review_prompt_in_the_docs_is_the_one_in_the_script():
    script = (
        (ROOT / "kit/long-task.sh").read_text().replace("$request", "REQUEST.md").replace(" (git status, git diff)", "")
    )
    quote = " ".join(
        line[2:]
        for line in (ROOT / "docs/checks.md").read_text().splitlines()
        if line.startswith("> ") and "[!" not in line
    )
    quote = quote[quote.index("A colleague") :]
    assert quote in script


def test_counts_of_similar_projects():
    page = (ROOT / "docs/similar-projects.md").read_text()
    projects = g.read("similar-projects.csv")
    assert len(projects) == 100 == len({r["project"] for r in projects})
    assert f"{sum(r['shows_a_number'] == 'yes' for r in projects)} of the 100 give a number" in page
    ideas = g.read("similar-ideas.csv")
    assert f"All {len(ideas)} mechanisms" in page
    counts = [int(n) for n in re.findall(r"^\| [^|]+ \| (\d+) \| [^|]+ \|$", page, re.M)]
    left = [int(r["projects"]) for r in ideas]
    for n in counts:
        left.remove(n)  # every count of the page is the count of an idea


def test_numbers_of_the_documents():
    text, readme = ((ROOT / p).read_text() for p in ("docs/documents.md", "README.md"))
    rows = g.read("documents.csv")
    kinds = ("contrast", "box", "outside", "overlap")
    names = {
        "no-skill": "| No skill |",
        "colour-skills": "no check that runs |",
        "document-design": "| **document-design** |",
    }
    for way, name in names.items():
        cells = []
        for model in ("claude-haiku-5-5", "claude-sonnet-5-6"):
            found = [sum(int(r[k]) for k in kinds) for r in rows if (r["model"], r["way"]) == (model, way)]
            cells += [f"{found.count(0)} of {len(found)}", str(sum(found))]
        line = next(x for x in text.splitlines() if name in x).replace("**", "")
        assert line.endswith(" | ".join(cells) + " |"), way
        assert sum(int(r["axe_contrast"]) > 0 for r in rows if r["way"] == way) == (way != "document-design")
    assert f"| Haiku 5.5, Sonnet 5.6 | {len(rows)} |" in readme
