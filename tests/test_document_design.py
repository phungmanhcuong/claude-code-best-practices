"""The document skill: every theme has the promised contrast, and the check finds planted faults and nothing else."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "kit/skills/document-design"
sys.path.insert(0, str(SKILL))
import doctheme as d  # noqa: E402

PAGE = """<!doctype html><html lang=en><meta charset=utf-8><title>t</title><style>%s
body{background:var(--paper);color:var(--ink);font:16px sans-serif;margin:24px} a{color:var(--accent)}
.b{background:var(--accent);color:var(--on-accent)}</style><h1>Page</h1><p>A <a href="#x">link</a>.</p><p class=b>Focus</p>
<svg viewBox="0 0 600 160" width="600"><rect x="10" y="20" width="160" height="60" style="fill:var(--f1);stroke:var(--s1)"/>
<text x="90" y="55" text-anchor="middle" font-size="14" style="fill:var(--ink)">Orders in</text></svg>%s"""
INK = 'style="fill:var(--ink)"'
FINE = {
    "nothing added": "",
    "a table that scrolls": '<div style="width:200px;overflow-x:auto"><table style="width:900px"><tr><td>1<td>2</table></div>',
    "a bar on its track": f'<svg width=300 height=60><rect x=10 y=5 width=200 height=30 style="fill:var(--surface)"/>'
    f'<rect x=10 y=5 width=115 height=30 style="fill:var(--f1)"/><text x=60 y=25 font-size=14 {INK}>54 of 100 done</text></svg>',
    "a backing without a border": f'<svg width=300 height=60><rect x=60 y=5 width=60 height=30 style="fill:var(--paper)"/>'
    f"<text x=90 y=25 text-anchor=middle font-size=14 {INK}>label with a backing</text></svg>",
}
FAULTS = {
    "contrast": '<p style="color:#aaa">faint</p>',
    "contrast ": "<svg width=300 height=60><text x=5 y=30>black text in dark mode</text></svg>",
    "contrast  ": '<p style="opacity:.4">faded</p>',
    "box": f'<svg width=400 height=60><rect x=100 width=80 height=50 style="fill:var(--f1);stroke:var(--s1)"/>'
    f"<text x=140 y=30 text-anchor=middle font-size=14 {INK}>Much too long for it</text></svg>",
    "outside": f"<svg width=200 height=60><text x=120 y=30 font-size=14 {INK}>runs off the right side</text></svg>",
    "overlap": f"<svg width=300 height=60><text x=20 y=30 {INK}>first label</text><text x=50 y=33 {INK}>second</text></svg>",
}


def test_the_book_is_complete():
    book = d.BOOK
    assert len(book["colors"]) == 159 and [int(n) for n in book["palettes"]] == list(range(1, 349))
    assert all(name in book["colors"] for names in book["palettes"].values() for name in names)
    assert [sum(len(p) == n for p in book["palettes"].values()) for n in (2, 3, 4)] == [120, 120, 108]


def test_every_theme_has_the_contrast_in_both_modes():
    for number in d.BOOK["palettes"]:
        for mode, theme in d.theme(number).items():
            assert not d.failures(theme), (number, mode)
    assert d.failures({**d.theme(161)["light"], "ink": "#aaaaaa"})  # control: the test can say no


def test_known_contrasts():
    assert round(d.contrast("#000000", "#ffffff"), 2) == 21
    assert round(d.contrast("#aaaaaa", "#ffffff"), 2) == 2.32


@pytest.mark.parametrize("kind", ["css", "json", "matplotlib", "mermaid"])
def test_make_writes_every_format(kind):
    r = subprocess.run(
        [sys.executable, SKILL / "doctheme.py", "make", "161", "--to", kind], capture_output=True, text=True
    )
    assert r.returncode == 0 and d.theme(161)["light"]["paper"] in r.stdout
    if kind in ("json", "mermaid"):
        json.loads(r.stdout)


def findings(tmp_path, extra):
    pytest.importorskip("playwright", reason="the check needs Playwright and a browser")
    page = tmp_path / "page.html"
    page.write_text(PAGE % (d.export("161", "css"), extra))
    return page, {f[0] for _, _, r in d.check([str(page)], 1200) for f in r["found"]}


@pytest.mark.parametrize("name", FINE)
def test_the_check_is_quiet_on_a_good_page(tmp_path, name):
    assert findings(tmp_path, FINE[name])[1] == set()


@pytest.mark.parametrize("kind", FAULTS)
def test_the_check_finds_a_planted_fault(tmp_path, kind):
    assert findings(tmp_path, FAULTS[kind])[1] == {kind.strip()}


def test_as_a_hook_it_exits_with_2(tmp_path):
    page, _ = findings(tmp_path, FAULTS["contrast"])
    call = json.dumps({"tool_input": {"file_path": str(page)}})
    r = subprocess.run(
        [sys.executable, SKILL / "doctheme.py", "check", "--hook"], input=call, capture_output=True, text=True
    )
    assert r.returncode == 2 and "faint" in r.stderr
