"""The kit without Claude: a stand-in plays `claude`, the hooks get the JSON that Claude Code would send."""

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "kit"
CALLS = json.loads((ROOT / "tests/guard_calls.json").read_text())

FAKE = """#!/usr/bin/env python3
# plays claude: writes a plan of three steps, then ticks one step in each session
import json, os, sys
prompt, note = sys.argv[2], ".long-task/PROGRESS.md"
with open("calls.jsonl", "a") as f:
    f.write(json.dumps({"args": sys.argv[1:], "window": os.environ["CLAUDE_CODE_AUTO_COMPACT_WINDOW"]}) + "\\n")
kind = "plan" if "4 to 8 steps" in prompt else "step" if "FIRST open step" in prompt else "review"
if os.environ.get("FAIL") == kind:
    print(json.dumps({"is_error": True, "result": "limit reached", "num_turns": 1, "total_cost_usd": 0}))
    sys.exit(int(os.environ.get("CODE", "0")))
if kind == "plan" and not os.environ.get("NO_STEPS"):
    open(note, "w").write("## Facts\\n## Steps\\n- [ ] 1. a\\n- [ ] 2. b\\n- [ ] 3. c\\n")
if kind == "step" and not os.environ.get("LAZY"):
    text = open(note).read()
    open(note, "w").write(text.replace("- [ ]", "- [x]", 1))
denied = [{"tool_name": "Bash", "tool_input": {"command": "python3 fuzz.py"}}] if os.environ.get("LAZY") else []
out = {"is_error": False, "result": "ok " + kind, "num_turns": 3, "total_cost_usd": 0.01}
print(json.dumps({**out, "permission_denials": denied}))
"""


@pytest.fixture
def repo(tmp_path):
    fake = tmp_path / "bin" / "claude"
    fake.parent.mkdir()
    fake.write_text(FAKE)
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    work = tmp_path / "a repo"  # a blank in the path must not matter
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    (tmp_path / "request.md").write_text("1. Do it.\n")
    return work


def long_task(repo, *args, **env):
    return subprocess.run(
        ["bash", str(KIT / "long-task.sh"), "../request.md", *args],
        cwd=repo,
        env={**os.environ, "CLAUDE": str(repo.parent / "bin/claude"), **env},
        capture_output=True,
        text=True,
    )


def calls(repo):
    return [json.loads(line) for line in (repo / "calls.jsonl").read_text().splitlines()]


def test_plan_steps_review(repo):
    r = long_task(repo, "--allowedTools", "Bash(npm test:*)")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "done: 5 sessions, $0.05" in r.stdout
    made = calls(repo)
    assert len(made) == 5  # plan, three steps, review
    assert all(c["args"][-2:] == ["--allowedTools", "Bash(npm test:*)"] and c["window"] == "100000" for c in made)
    assert all("claude-haiku-5-5" in c["args"] and "medium" in c["args"] for c in made)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout
    assert ".long-task" not in status


def test_a_stopped_run_goes_on_where_it_was(repo):
    r = long_task(repo, FAIL="review")
    assert r.returncode == 1 and "stopped in: review" in r.stdout
    r = long_task(repo)
    assert r.returncode == 0
    assert len(calls(repo)) == 6  # five of the first start, then only the review


@pytest.mark.parametrize("code", ["0", "1"])
def test_a_failed_session_stops_the_script(repo, code):
    r = long_task(repo, FAIL="plan", CODE=code)
    assert r.returncode == 1 and "stopped in: plan" in r.stdout
    assert len(calls(repo)) == 1


def test_too_few_sessions_are_no_success(repo):
    r = long_task(repo, MAXSTEPS="2")
    assert r.returncode == 1 and "1 steps are still open after 2 sessions" in r.stdout
    assert len(calls(repo)) == 3  # no review of unfinished work


def test_a_step_that_cannot_be_finished_ends_the_run(repo):
    """Seen with real Claude: a check needed a command that was not allowed, and the step was tried twelve times."""
    r = long_task(repo, LAZY="1")
    assert r.returncode == 1 and "two sessions did not finish the next step" in r.stdout
    assert r.stdout.count("refused: python3 fuzz.py") == 3  # plan and two steps
    assert len(calls(repo)) == 3  # no review of unfinished work


def test_no_plan_is_no_success(repo):
    r = long_task(repo, NO_STEPS="1")
    assert r.returncode == 1 and "no plan was written" in r.stdout
    assert len(calls(repo)) == 2  # it tries the plan twice


def test_another_request_is_refused(repo):
    long_task(repo, FAIL="review")
    (repo.parent / "request.md").write_text("2. Something else.\n")
    r = long_task(repo)
    assert r.returncode == 1 and "another request is under way" in r.stdout


def test_uncommitted_work_is_named_at_the_first_start_only(repo):
    (repo / "half.py").write_text("x = 1\n")
    assert "note: 1 files are not committed yet" in long_task(repo, FAIL="review").stdout
    assert "not committed yet" not in long_task(repo).stdout


def test_a_missing_request_is_a_wrong_call(repo):
    (repo.parent / "request.md").unlink()
    assert long_task(repo).returncode == 2


# ---------------------------------------------------------------- hooks


def guard(call, tmp_path):
    raw = call if isinstance(call, str) else json.dumps(call)
    env = {**os.environ, "GUARD_LOG": str(tmp_path / "log.jsonl")}
    return subprocess.run(
        [sys.executable, str(KIT / "hooks/guard.py")], input=raw, env=env, cwd=tmp_path, capture_output=True, text=True
    )


@pytest.mark.parametrize("case", CALLS, ids=lambda c: f"{c['group']}: {str(c['call'])[:60]}")
def test_guard(case, tmp_path):
    r = guard(case["call"], tmp_path)
    if case["want"] == "known-gap":
        assert r.returncode in (0, 2)  # docs/safety.md names those that get through
    else:
        assert r.returncode == {"block": 2, "allow": 0}[case["want"]], r.stderr


@pytest.mark.parametrize(
    "command", ["X=reset; git $X --hard", "./cleanup.sh", "python3 tools/wipe.py", "make clean-all"]
)
def test_known_gaps_are_still_gaps(command, tmp_path):
    """If one of these is blocked one day, docs/safety.md must change."""
    assert guard({"tool_name": "Bash", "tool_input": {"command": command}}, tmp_path).returncode == 0


def stop_gate(check, tmp_path, active=False, **env):
    return subprocess.run(
        ["bash", str(KIT / "hooks/stop-gate.sh"), check],
        input=json.dumps({"stop_hook_active": active}),
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path), **env},
        capture_output=True,
        text=True,
    )


def test_stop_gate(tmp_path):
    assert stop_gate("true", tmp_path).returncode == 0
    r = stop_gate("echo two tests failed; false", tmp_path)
    assert r.returncode == 2 and "two tests failed" in r.stderr
    assert stop_gate("false", tmp_path, active=True).returncode == 0


def test_stop_gate_without_a_timeout_command(tmp_path):
    """macOS has none: a check that passes must still let Claude stop."""
    tools = tmp_path / "bin"
    tools.mkdir()
    for name in ("bash", "cat", "grep", "tail"):
        (tools / name).symlink_to(shutil.which(name))
    assert stop_gate("true", tmp_path, PATH=str(tools)).returncode == 0
    assert stop_gate("false", tmp_path, PATH=str(tools)).returncode == 2


def test_settings_are_json_and_name_files_of_the_kit():
    for name in ("settings.json", "settings.guard.json"):
        settings = json.loads((KIT / name).read_text())
        for groups in settings["hooks"].values():
            for hook in (h for group in groups for h in group["hooks"]):
                for word in hook["command"].replace('"', " ").split():
                    if ".claude/hooks/" in word:
                        assert (KIT / "hooks" / word.rsplit("/", 1)[1]).exists()


def test_the_summary_hook_is_silent_inside_long_task():
    hook = json.loads((KIT / "settings.json").read_text())["hooks"]["PreCompact"][0]["hooks"][0]["command"]
    env = {k: v for k, v in os.environ.items() if k != "LONG_TASK"}
    said = [
        subprocess.run(["sh", "-c", hook], env={**env, **extra}, capture_output=True, text=True, check=True).stdout
        for extra in ({}, {"LONG_TASK": "1"})
    ]
    assert "word for word" in said[0] and said[1] == ""


# ---------------------------------------------------------------- kb


@pytest.fixture
def kb(tmp_path):
    (tmp_path / "shop/src").mkdir(parents=True)
    (tmp_path / "home").mkdir()
    (tmp_path / "shop/.git").mkdir()
    (tmp_path / "shop/src/conf.py").write_text(
        'def load_config(path):\n    """read the settings"""\n    return open(path)\n'
    )

    def run(*args, text=""):
        r = subprocess.run(
            [sys.executable, "-S", str(KIT / "kb.py"), *args],  # -S: no packages, so no search by meaning
            input=text,
            cwd=tmp_path / "shop",
            env={**os.environ, "HOME": str(tmp_path / "home"), "KB_MODEL": "/nowhere"},
            capture_output=True,
            text=True,
        )
        assert "Traceback" not in r.stderr, r.stderr
        return r.stdout

    run.home, run.shop = tmp_path / "home", tmp_path / "shop"
    return run


def test_kb_finds_code_and_follows_changes(kb):
    assert "src/conf.py" in kb("search", "read settings from a file")
    (kb.shop / "src/conf.py").write_text('def other():\n    """zebra crossing"""\n    return 1\n')
    assert "src/conf.py" in kb("search", "zebra crossing")
    (kb.shop / "src/conf.py").unlink()
    assert "nothing found" in kb("search", "zebra crossing")


def test_kb_keeps_notes_and_never_writes_over_one(kb):
    kb("add", "How often we try again", "--project", "shop", text="Retries stop after 3 attempts.")
    assert "Retries stop after 3" in kb("search", "retry limit attempts")
    assert "similar note" in kb("add", "How often we try again", text="Retries stop after 5 attempts.")
    assert len(list((kb.home / "knowledge").iterdir())) == 2


@pytest.mark.parametrize("question", ['it\'s "quoted" AND (NOT OR * NEAR', "???"])
def test_kb_takes_any_question(kb, question):
    kb("search", question)


def test_kb_prefers_the_own_project(kb):
    for project in ("bakery", "shop"):
        kb("add", f"Deploy window {project}", "--project", project, text="Deploy only on Tuesday morning.")
    assert "-shop.md" in kb("search", "deploy window tuesday", "--notes").splitlines()[0]


def test_kb_hook_is_silent_for_a_short_prompt(kb):
    assert kb("hook", text='{"prompt": "short"}') == ""
