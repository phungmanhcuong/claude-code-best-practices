#!/usr/bin/env bash
# long-task.sh REQUEST.md [more options for claude]
# One long task in small, fresh Claude Code sessions: a plan file, one session for each step, a review at the end.
# The state is in .long-task/ (REQUEST.md, PROGRESS.md), so you can stop at any time and start the same command again.
# Settings (environment): MODEL, EFFORT (medium), REVIEW_EFFORT (= EFFORT), WINDOW (100000), MAXSTEPS (12), CLAUDE (claude)
# Claude must be allowed to run your tests without asking: long-task.sh request.md --allowedTools "Bash(npm test:*)"
set -euo pipefail
[ $# -ge 1 ] || { sed -n '2,6p' "$0" | sed 's/^# //'; exit 2; }

src=$1
shift
[ -f "$src" ] || { echo "no such file: $src"; exit 2; }
src=$(cd "$(dirname "$src")" && pwd)/$(basename "$src")
root=$(git rev-parse --show-toplevel)
cd "$root"
dir="$root/.long-task"
request="$dir/REQUEST.md"
progress="$dir/PROGRESS.md"
mkdir -p "$dir"

# git must not see the state folder
exclude=$(git rev-parse --git-path info/exclude)
mkdir -p "$(dirname "$exclude")"
grep -qx '.long-task/' "$exclude" 2>/dev/null || echo '.long-task/' >> "$exclude"

if [ -f "$request" ] && ! cmp -s "$src" "$request"; then
  echo "another request is under way in $dir; move that folder away first"
  exit 1
fi
if [ ! -f "$request" ]; then
  changed=$(git status --porcelain | wc -l | tr -d ' ')
  [ "$changed" -eq 0 ] || echo "note: $changed files are not committed yet; the review cannot tell them from the new work"
  cp "$src" "$request"
fi

claude=${CLAUDE:-claude}
effort=${EFFORT:-medium}
export CLAUDE_CODE_AUTO_COMPACT_WINDOW=${WINDOW:-100000}
export LONG_TASK=1 # switches the summary hook of settings.json off: the steps were tested without it

# Reads the JSON answer of one session, prints its price, its last words and refused commands; exit 1 if it failed
report='
import json, sys
d = json.load(sys.stdin)
d = d[-1] if isinstance(d, list) else d
text = (d.get("result") or "").strip().replace("\n", " ")[:160]
print("   $%.3f  %s turns  %s" % (d.get("total_cost_usd") or 0, d.get("num_turns"), text))
refused = [(x.get("tool_input") or {}).get("command") or x.get("tool_name") for x in d.get("permission_denials") or []]
for command in list(dict.fromkeys(refused))[:5]:
    print("   refused: %s" % str(command).replace("\n", " ")[:120])
sys.exit(1 if d.get("is_error") else 0)'

total='
import json, sys
runs = [json.loads(line) for line in open(sys.argv[1])]
runs = [r[-1] if isinstance(r, list) else r for r in runs]
cost = sum(r.get("total_cost_usd") or 0 for r in runs)
print("done: %d sessions, $%.2f. Look at git diff; nothing is committed." % (len(runs), cost))'

stopped() {
  echo "stopped in: $1. Start the same command again to go on."
  exit 1
}

session() { # name, effort, prompt, more options for claude
  local name=$1 level=$2 prompt=$3 out
  shift 3
  echo "== $name  $(date +%T)"
  out=$("$claude" -p "$prompt" --model "${MODEL:-claude-haiku-5-5}" --effort "$level" \
    --permission-mode acceptEdits --output-format json "$@" < /dev/null) || { echo "$out" | tail -c 600; stopped "$name"; }
  echo "$out" >> "$dir/log.jsonl"
  printf '%s' "$out" | python3 -c "$report" || stopped "$name"
}

open_steps() {
  local n=0
  [ ! -f "$progress" ] || n=$(grep -cE '^[[:space:]]*[-*] \[ \]' "$progress" || true)
  echo "$n"
}

PLAN="Read the request in $request and the parts of this repository it touches. Do not change the repository yet. Write $progress with: (1) \"## Facts\": what someone who starts with an empty memory must know (files, functions, how to run the tests, traps); (2) \"## Steps\": 4 to 8 steps in a good order, each a line \"- [ ] n. ...\" that says which rules of the request it covers and how to check it; together they cover every rule; the last step is a check of the whole request. Write nothing else and stop."

STEP="You work on the request in $request. The state is in $progress: read both first, then git status. Do the FIRST open step (\"- [ ]\") completely: code, tests, docs for it. Check it by running something. Then change its line to \"- [x]\", and add to \"## Facts\" only what the next sessions need. Do only this one step, then stop. If you see that an earlier step is wrong, correct it."

REVIEW="A colleague has implemented the request in $request in this repository; the changes are not committed (git status, git diff). They may be incomplete or wrong. Read the request, then check the code against it rule by rule: for every rule and every exact text, name, limit and edge case run a small check of your own that would fail if the rule were broken. Correct everything that is missing or wrong, add tests for it, and run the tests of the project. Finish the whole job; do not ask questions."

# 1. the plan: a second try if the first one wrote no steps
if [ ! -f "$progress" ]; then
  session plan "$effort" "$PLAN" "$@"
  if [ "$(open_steps)" -eq 0 ]; then
    rm -f "$progress"
    session plan "$effort" "$PLAN" "$@"
  fi
fi
[ -f "$progress" ] || { echo "no plan was written"; exit 1; }

# 2. one fresh session for each open step; two sessions in a row that finish none end the run
idle=0
for _ in $(seq "${MAXSTEPS:-12}"); do
  n=$(open_steps)
  [ "$n" -gt 0 ] || break
  session "step ($n open)" "$effort" "$STEP" "$@"
  if [ "$(open_steps)" -lt "$n" ]; then idle=0; else idle=$((idle + 1)); fi
  if [ "$idle" -ge 2 ]; then
    echo "two sessions did not finish the next step; read $progress"
    echo "If commands were refused, allow them with --allowedTools and start the same command again."
    exit 1
  fi
done
n=$(open_steps)
[ "$n" -eq 0 ] || { echo "$n steps are still open after ${MAXSTEPS:-12} sessions; read $progress"; exit 1; }

# 3. a review that did not write the code
session review "${REVIEW_EFFORT:-$effort}" "$REVIEW" "$@"
python3 -c "$total" "$dir/log.jsonl"
