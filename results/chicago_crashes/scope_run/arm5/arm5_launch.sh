#!/bin/bash
# Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.
# Arm 5 of run P1: the published schema tool, six settings, 81 questions, one repeat at a time. Plan: PLAN-ARM5.md, hashed in PLAN-ARM5.sha256.
#   REPEAT=1 bash arm5_launch.sh                       DRY: prints the plan, calls and dollars. No network, no key, no folder made
#   REPEAT=1 ARM5_MOCK=1 OUT=<folder> LEDGERS=<folder> bash arm5_launch.sh      scripted model, no key, connections blocked, own folders
#   REPEAT=1 ARM5_SPEND_OK=1 bash arm5_launch.sh       PAID. Start it with start_arm5.sh, which puts the Anthropic key in the environment
# The same line resumes a cut run. Finished questions are never run again.
# LEDGERS is P1's run folder. Arm 5 appends to P1's two ledgers, so the hard stops ($60 Anthropic, $10 other) cover P1 and arm 5 together, in both directions.
# It also holds P1's launcher.lock. So arm 5 refuses while a P1 repeat runs, and P1 refuses while arm 5 runs. Episodes, logs and flags stay in arm5/runs.
# Copied and changed from ../p1_launch.sh.
set -u
W=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$W"); cd "$W" || exit 2; unset SOCRATA_APP_TOKEN ANTHROPIC_BASE_URL ANTHROPIC_AUTH_TOKEN
REPEAT=${REPEAT:?set REPEAT to 1, 2 or 3}; [[ $REPEAT =~ ^[123]$ ]] || { echo "REPEAT must be 1, 2 or 3"; exit 2; }
SETTINGS=${SETTINGS:-"qwen32 glm gemini haiku55 haiku45 sonnet55"}
CAP=${CAP:-10}; CAP_ANTHROPIC=${CAP_ANTHROPIC:-60}; K=${KEYS:?a folder with one key file for each vendor}; Q=$P/questions_p1.jsonl
PY=${PY:-python}
LANE=${LANE:-env}
MOCK=()
if [ "${ARM5_MOCK:-0}" = 1 ]; then
  [ -n "${OUT:-}" ] && [ -n "${LEDGERS:-}" ] || { echo "a mock run needs its own OUT and LEDGERS"; exit 2; }
  for d in "$OUT" "$LEDGERS"; do case $(realpath -m "$d")/ in "$P"/runs/*|"$W"/runs/*) echo "a mock run may not use the real run folders"; exit 2 ;; esac; done
  MOCK=(--mock); RUNS=$OUT; CACHE=$P/cache_snapshot
else
  [ -z "${OUT:-}${LEDGERS:-}" ] || { echo "OUT and LEDGERS are for mock runs only"; exit 2; }
  RUNS=$W/runs; LEDGERS=$P/runs; CACHE=$RUNS/portal_cache
fi
OFF='{"extra_body":{"chat_template_kwargs":{"enable_thinking":false}}}'
flags() { case $1 in # the same flags as in p1_launch.sh
  haiku55)  printf '%s\n' --provider anthropic --model claude-haiku-5-5 --omit-temperature --extra-json '{"thinking":{"type":"disabled"},"extra_headers":{"anthropic-version":"2023-06-01"}}' ;;
  haiku45)  printf '%s\n' --provider anthropic --model claude-haiku-4-5-20251001 --omit-temperature --extra-json '{"extra_body":{"temperature":0.0},"extra_headers":{"anthropic-version":"2023-06-01"}}' ;;
  sonnet55) printf '%s\n' --provider anthropic --model claude-sonnet-5-5 --omit-temperature --extra-json '{"thinking":{"type":"between_tools"},"extra_headers":{"anthropic-version":"2023-06-01"}}' ;;
  gemini)   printf '%s\n' --provider gemini --key-file $K/gemini --model gemini-3.5-flash-lite --extra-json '{"reasoning_effort":"low"}' ;;
  glm)      printf '%s\n' --provider together --key-file $K/together --model zai-org/GLM-5.3-Flash ;;
  qwen32)   printf '%s\n' --provider deepinfra --key-file $K/deepinfra --model Qwen/Qwen3-32B --extra-json "$OFF" ;;
  *) return 1 ;;
esac; }
awk -v c="$CAP" -v a="$CAP_ANTHROPIC" 'BEGIN{exit !(c+0>0 && c+0<=10 && a+0>=0 && a+0<=60)}' || { echo "CAP must be above 0 and at most 10, CAP_ANTHROPIC at most 60"; exit 2; }
for n in $SETTINGS; do flags $n >/dev/null || { echo "unknown setting $n"; exit 2; }; done
N=$(wc -l < "$Q") || exit 2; TOTAL=$((N * $(wc -w <<<"$SETTINGS")))
echo "arm 5, published tool | repeat $REPEAT | settings: $SETTINGS | $N questions | $TOTAL episodes | output $RUNS/r$REPEAT | ledgers shared with P1 in $LEDGERS"
python3 -B "$P/p1_cost.py" "$N" "$SETTINGS" table "$LEDGERS" "$CAP_ANTHROPIC" "$CAP" || exit 2   # P1's unit for its table arm was measured on the published tool
if [ ${#MOCK[@]} -eq 0 ] && [ "${ARM5_SPEND_OK:-0}" != 1 ]; then echo "DRY: nothing was called and nothing was spent. Set ARM5_SPEND_OK=1 to spend"; exit 0; fi
grep -v '^#' PLAN-ARM5.sha256 | sha256sum -c --quiet || { echo "the arm 5 plan or a script differs from its hash"; exit 2; }
(cd "$P" && grep -v '^#' PLAN-P1.sha256 | sha256sum -c --quiet) || { echo "a P1 file differs from its hash"; exit 2; }
if [ ${#MOCK[@]} -eq 0 ] && [[ $SETTINGS == *haiku* || $SETTINGS == *sonnet* ]]; then
  [ -n "${ANTHROPIC_API_KEY:-}" ] || { echo "ANTHROPIC_API_KEY is not set: start with start_arm5.sh"; exit 2; }
fi
[ -d "$LEDGERS" ] || { echo "P1's run folder $LEDGERS is missing"; exit 2; }
LEDGERS=$(cd "$LEDGERS" && pwd)
exec 7>>"$LEDGERS/launcher.lock"; flock -n 7 || { echo "a P1 repeat or another arm 5 repeat holds $LEDGERS"; exit 3; }   # one repeat of either at a time, so that each ledger has one writer
mkdir -p "$RUNS"; RUNS=$(cd "$RUNS" && pwd); O=$RUNS/r$REPEAT; mkdir -p "$O/logs" "$CACHE"
rm -f "$O"/done.flag "$O"/failed.flag; echo $$ > "$O/launcher.pid"; echo $TOTAL > "$O/plan"; echo "$LEDGERS" > "$O/ledgers"
state() { echo "$(date +%s) $*" > "$O/state.tmp" && mv "$O/state.tmp" "$O/state"; echo "$(date '+%F %T') $*"; }
fail() { state "FAILED $*"; echo "$*" > "$O/failed.flag"; exit 1; }
trap 'fail "stopped by a signal"' TERM INT HUP
lane() { state "LANE_WAIT $1"; shift; "$LANE" "$@"; }   # the job itself writes RUNNING when it has the lane
export O SOCRATA_429_LOG=$O/portal_429.jsonl PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1; touch "$SOCRATA_429_LOG"
run() { echo "$(date +%s) RUNNING $1" > "$O/state"; shift; exec 7>&-; exec "$@"; }; export -f run
gold() { # $1 = pre or post. Asks the city again for all answers
  [ -s "$O/gold_$1.jsonl" ] && return 0
  if [ ${#MOCK[@]} -gt 0 ]; then cp "$P/gold_p1.jsonl" "$O/gold_$1.jsonl"; return; fi
  cp "$P/gold_p1.jsonl" "$O/gold_$1.tmp.jsonl"
  lane "gold $1" bash -c 'run "$@"' _ "gold $1" env -u ANTHROPIC_API_KEY $PY "$P/code/scripts/groundtruth.py" --questions "$Q" --out "$O/gold_$1.tmp.jsonl" --summary-out "$O/gold_$1.summary.json" > "$O/gold_$1.log" 2>&1 || return 1
  mv "$O/gold_$1.tmp.jsonl" "$O/gold_$1.jsonl"; }
good() { # finished questions, one row each
  cat "$1"/neutral__*.jsonl 2>/dev/null | $PY -c 'import json,sys
s=set()
for l in sys.stdin:
    try: r=json.loads(l)
    except ValueError: continue
    if "error" not in r: s.add(r["question_id"])
print(len(s))'; }
gold pre || fail "gold pre: see gold_pre.log"
BAD=
for n in $SETTINGS; do
  mapfile -t F < <(flags $n); L=$LEDGERS/ledger_other.jsonl; C=$CAP
  case $n in haiku*|sonnet*) L=$LEDGERS/ledger_anthropic.jsonl; C=$CAP_ANTHROPIC ;; esac
  S=$O/published/$n; mkdir -p "$S"
  [ "$(good "$S")" -eq $N ] && { state "SKIP $n is complete"; continue; }
  A=(p5_run.py --repeat $REPEAT --cache "$CACHE" --setting $n --ledger "$L" --cap $C "${MOCK[@]}" -- "${F[@]}" --dataset chicago_crashes --questions "$Q" --groundtruth "$O/gold_pre.jsonl"
     --conditions neutral --result-max-chars 4000 --retry-errors --i-know-this-costs-money --out-dir "$S")
  for try in 0 1 2 3; do  # try 0 is one question. Tries 2 and 3 only repeat episodes that ended in a transport error
    W1=(--workers 6); [ $try = 0 ] && W1=(--workers 1 --limit 1)
    lane "$n try=$try" bash -c 'run "$@"' _ "$n try=$try" $PY "${A[@]}" "${W1[@]}" > "$O/logs/$n.try$try.log" 2>&1; rc=$?
    G=$(good "$S"); state "CHUNK $n try=$try rc=$rc complete=$G/$N portal429=$(wc -l < "$SOCRATA_429_LOG")"
    [ $rc = 76 ] && fail "BILLING_STOP during $n, $G of $N questions done: $(grep -h 'BILLING STOP' "$O/logs/$n.try$try.log" | tail -1 | cut -c1-300)"
    [ $rc = 77 ] && { state "MODEL_GONE $n"; break; }
    [ $rc = 75 ] && fail "SPEND_STOP during $n, $G of $N questions done"
    [ $rc -ge 128 ] && fail "chunk $n was killed, rc=$rc"
    [ $try = 0 ] && { [ $rc -ne 0 ] || [ "$G" -lt 1 ]; } && break
    [ "$G" -eq $N ] && break
    [ $try -gt 0 ] && [ ${#MOCK[@]} -eq 0 ] && sleep 20
  done
  [ "$(good "$S")" -eq $N ] || BAD="$BAD [$n]"
done
gold post || fail "gold post: see gold_post.log"
[ -z "$BAD" ] || fail "incomplete:$BAD"
state "DONE all chunks complete"; echo "$(date -u '+%F %T') UTC" > "$O/done.flag"
