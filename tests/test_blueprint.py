"""The blueprint: its files are valid, they are the tested ones, and its page lists all of them."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLUE = ROOT / "blueprint"
PROJECT = BLUE / "project"


def settings(name):
    return json.loads((BLUE / name / ".claude/settings.json").read_text())


def front(path):
    return path.read_text().split("---")[1]


def test_hooks_are_those_of_the_kit():
    for name in ("guard.py", "stop-gate.sh"):
        assert (PROJECT / ".claude/hooks" / name).read_bytes() == (ROOT / "kit/hooks" / name).read_bytes()
    kit = json.loads((ROOT / "kit/settings.json").read_text())
    assert settings("home")["hooks"] == kit["hooks"]
    assert settings("home")["modelSettings"].items() >= kit["modelSettings"].items()


def test_the_layers_are_all_there():
    s = settings("project")
    assert "Read(./.env)" in s["permissions"]["deny"]
    assert s["sandbox"]["enabled"] is True and s["sandbox"]["allowUnsandboxedCommands"] is False
    guard = s["hooks"]["PreToolUse"][0]
    assert "Bash" in guard["matcher"] and "guard.py" in guard["hooks"][0]["command"]


def test_front_matter_says_what_the_docs_promise():
    assert "disable-model-invocation: true" in front(PROJECT / ".claude/skills/long-task/SKILL.md")
    assert "paths:" in front(PROJECT / ".claude/rules/tests.md")
    tools = re.search(r"tools: (.+)", front(PROJECT / ".claude/agents/reviewer.md"))[1]
    assert set(tools.split(", ")) == {"Read", "Grep", "Glob"}


def test_the_stop_hook_passes_on_the_start():
    command = settings("project")["hooks"]["Stop"][0]["hooks"][0]["command"]
    r = subprocess.run(
        ["sh", "-c", command],
        input="{}",
        cwd=PROJECT,
        env={"PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin", "CLAUDE_PROJECT_DIR": str(PROJECT)},
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr


def test_the_page_names_every_file():
    page = (BLUE / "README.md").read_text()
    for path in BLUE.rglob("*"):
        if path.is_file() and path != BLUE / "README.md" and "__pycache__" not in path.parts:
            top = path.relative_to(BLUE).parts[1]
            assert path.name in page or f"{top}/" in page, path


def test_the_project_file_is_as_short_as_the_page_says():
    lines = int(re.search(r"by itself: (\d+) lines", (BLUE / "README.md").read_text())[1])
    assert len((PROJECT / "CLAUDE.md").read_text().splitlines()) == lines
