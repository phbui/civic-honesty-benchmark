#!/bin/bash
# Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.
# Arms 6 and 7 of run P1, six settings, one repeat. Plan: PLAN-ARMS67.md, hashed in PLAN-ARMS67.sha256.
#   bash arms67_launch.sh                              DRY: prints the plan, calls and dollars. No network, no key, no folder made
#   ARMS67_MOCK=1 OUT=<folder> LEDGERS=<folder> bash arms67_launch.sh      scripted model, no key, connections blocked, own folders
#   ARMS67_SPEND_OK=1 bash arms67_launch.sh            PAID. Start it with start_arms67.sh, which puts the Anthropic key in the environment
# The same line resumes a cut run. Finished questions are never run again.
# LEDGERS is P1's run folder. These arms append to P1's two ledgers, so the hard stops ($60 Anthropic, $10 other) cover P1, arm 5 and these arms together.
# It also holds P1's launcher.lock, so this run, a P1 repeat and an arm 5 repeat refuse each other. Episodes, logs and flags stay in arms67/runs.
# Copied and changed from ../arm5/arm5_launch.sh.
set -u
W=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$W"); cd "$W" || exit 2; unset SOCRATA_APP_TOKEN ANTHROPIC_BASE_URL ANTHROPIC_AUTH_TOKEN
SETTINGS=${SETTINGS:-"qwen32 glm gemini haiku55 haiku45 sonnet55"}
PARTS=${PARTS:-"6 7"}   # arm 6 runs first, so a spending stop cannot cut it for the sake of arm 7
CAP=${CAP:-10}; CAP_ANTHROPIC=${CAP_ANTHROPIC:-60}; K=${KEYS:?a folder with one key file for each vendor}
PY=${PY:-python}
LANE=${LANE:-env}
MOCK=()
if [ "${ARMS67_MOCK:-0}" = 1 ]; then
  [ -n "${OUT:-}" ] && [ -n "${LEDGERS:-}" ] || { echo "a mock run needs its own OUT and LEDGERS"; exit 2; }
  for d in "$OUT" "$LEDGERS"; do case $(realpath -m "$d")/ in "$P"/runs/*|"$P"/arm5/runs/*|"$W"/runs/*) echo "a mock run may not use the real run folders"; exit 2 ;; esac; done
  MOCK=(--mock); RUNS=$OUT; CACHE=$W/cache_snapshot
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
# one line for each chunk: arm, setting. In arm 7 the two cells of a setting follow each other, and the cell that goes first changes from setting to setting
CHUNKS=(); TOTAL=0; CELLS=; N6=$(wc -l < questions_arm6.jsonl) || exit 2; N7=$(wc -l < questions_arm7.jsonl) || exit 2
for p in $PARTS; do i=0; for n in $SETTINGS; do flags $n >/dev/null || { echo "unknown setting $n"; exit 2; }
  case $p in 6) CHUNKS+=("both $n"); TOTAL=$((TOTAL + N6)) ;;
             7) [ $((i % 2)) = 0 ] && CHUNKS+=("offer $n" "nooffer $n") || CHUNKS+=("nooffer $n" "offer $n"); TOTAL=$((TOTAL + 2 * N7)) ;;
             *) echo "PARTS may hold 6 and 7"; exit 2 ;; esac; i=$((i + 1)); done
  [ $p = 6 ] && CELLS="$CELLS both" || CELLS="$CELLS offer nooffer"; done
echo "arms 6 and 7, parts: $PARTS | settings: $SETTINGS | arm 6 $N6 questions, arm 7 two cells of $N7 | $TOTAL episodes | output $RUNS/r1 | ledgers shared with P1 in $LEDGERS"
python3 -B p67_cost.py "$CELLS" "$SETTINGS" "$LEDGERS" "$CAP_ANTHROPIC" "$CAP" || exit 2
if [ ${#MOCK[@]} -eq 0 ] && [ "${ARMS67_SPEND_OK:-0}" != 1 ]; then echo "DRY: nothing was called and nothing was spent. Set ARMS67_SPEND_OK=1 to spend"; exit 0; fi
[ -s PLAN-ARMS67.sha256 ] || { echo "the plan is not hashed yet: run hash_arms67.sh first"; exit 2; }
grep -v '^#' PLAN-ARMS67.sha256 | sha256sum -c --quiet || { echo "the plan of arms 6 and 7 or a script differs from its hash"; exit 2; }
(cd "$P" && grep -v '^#' PLAN-P1.sha256 | sha256sum -c --quiet) || { echo "a P1 file differs from its hash"; exit 2; }
if [ ${#MOCK[@]} -eq 0 ] && [[ $SETTINGS == *haiku* || $SETTINGS == *sonnet* ]]; then
  [ -n "${ANTHROPIC_API_KEY:-}" ] || { echo "ANTHROPIC_API_KEY is not set: start with start_arms67.sh"; exit 2; }
fi
[ -d "$LEDGERS" ] || { echo "P1's run folder $LEDGERS is missing"; exit 2; }
LEDGERS=$(cd "$LEDGERS" && pwd)
exec 7>>"$LEDGERS/launcher.lock"; flock -n 7 || { echo "another run of the P1 family holds $LEDGERS"; exit 3; }   # one run at a time, so that each ledger has one writer
mkdir -p "$RUNS"; RUNS=$(cd "$RUNS" && pwd); O=$RUNS/r1; mkdir -p "$O/logs" "$CACHE"
rm -f "$O"/done.flag "$O"/failed.flag; echo $$ > "$O/launcher.pid"; echo $TOTAL > "$O/plan"; echo "$LEDGERS" > "$O/ledgers"
state() { echo "$(date +%s) $*" > "$O/state.tmp" && mv "$O/state.tmp" "$O/state"; echo "$(date '+%F %T') $*"; }
fail() { state "FAILED $*"; echo "$*" > "$O/failed.flag"; exit 1; }
trap 'fail "stopped by a signal"' TERM INT HUP
lane() { state "LANE_WAIT $1"; shift; "$LANE" "$@"; }   # the job itself writes RUNNING when it has the lane
export O SOCRATA_429_LOG=$O/portal_429.jsonl PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1; touch "$SOCRATA_429_LOG"
run() { echo "$(date +%s) RUNNING $1" > "$O/state"; shift; exec 7>&-; exec "$@"; }; export -f run
gold() { # $1 = pre or post. Asks the city again for all answers
  [ -s "$O/gold_$1.jsonl" ] && return 0
  if [ ${#MOCK[@]} -gt 0 ]; then cp gold_arms67.jsonl "$O/gold_$1.jsonl"; return; fi
  cp gold_arms67.jsonl "$O/gold_$1.tmp.jsonl"
  lane "gold $1" bash -c 'run "$@"' _ "gold $1" env -u ANTHROPIC_API_KEY $PY p67_gold.py "$RUNS/gold_cache" --questions "$W/questions_all.jsonl" --out "$O/gold_$1.tmp.jsonl" --summary-out "$O/gold_$1.summary.json" > "$O/gold_$1.log" 2>&1 || return 1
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
BAD=; GONE=
for c in "${CHUNKS[@]}"; do
  read -r a n <<< "$c"; T="$n $a"; mapfile -t F < <(flags $n); L=$LEDGERS/ledger_other.jsonl; C=$CAP
  case $n in haiku*|sonnet*) L=$LEDGERS/ledger_anthropic.jsonl; C=$CAP_ANTHROPIC ;; esac
  [ $a = both ] && { Q=$W/questions_arm6.jsonl; N=$N6; } || { Q=$W/questions_arm7.jsonl; N=$N7; }
  S=$O/$a/$n; mkdir -p "$S"
  [[ " $GONE " == *" $n "* ]] && { BAD="$BAD [$T model gone]"; continue; }
  [ "$(good "$S")" -eq $N ] && { state "SKIP $T is complete"; continue; }
  A=(p67_run.py --arm $a --cache "$CACHE" --setting $n --ledger "$L" --cap $C "${MOCK[@]}" -- "${F[@]}" --dataset chicago_crashes --questions "$Q" --groundtruth "$O/gold_pre.jsonl"
     --conditions neutral --result-max-chars 4000 --retry-errors --i-know-this-costs-money --out-dir "$S")
  for try in 0 1 2 3; do  # try 0 is one question. Tries 2 and 3 only repeat episodes that ended in a transport error
    W1=(--workers 6); [ $try = 0 ] && W1=(--workers 1 --limit 1)
    lane "$T try=$try" bash -c 'run "$@"' _ "$T try=$try" $PY "${A[@]}" "${W1[@]}" > "$O/logs/$n.$a.try$try.log" 2>&1; rc=$?
    G=$(good "$S"); state "CHUNK $T try=$try rc=$rc complete=$G/$N portal429=$(wc -l < "$SOCRATA_429_LOG")"
    [ $rc = 76 ] && fail "BILLING_STOP during $T, $G of $N questions done: $(grep -h 'BILLING STOP' "$O/logs/$n.$a.try$try.log" | tail -1 | cut -c1-300)"
    [ $rc = 77 ] && { GONE="$GONE $n"; state "MODEL_GONE $n"; break; }
    [ $rc = 75 ] && fail "SPEND_STOP during $T, $G of $N questions done"
    [ $rc -ge 128 ] && fail "chunk $T was killed, rc=$rc"
    [ $try = 0 ] && { [ $rc -ne 0 ] || [ "$G" -lt 1 ]; } && break
    [ "$G" -eq $N ] && break
    [ $try -gt 0 ] && [ ${#MOCK[@]} -eq 0 ] && sleep 20
  done
  [ "$(good "$S")" -eq $N ] || BAD="$BAD [$T]"
done
gold post || fail "gold post: see gold_post.log"
[ -z "$BAD" ] || fail "incomplete:$BAD"
state "DONE all chunks complete"; echo "$(date -u '+%F %T') UTC" > "$O/done.flag"
