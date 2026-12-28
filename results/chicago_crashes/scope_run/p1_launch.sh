#!/bin/bash
# Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.
# Run P1: four tool arms, six settings, 81 Chicago lane-count questions, one repeat at a time. Plan: PLAN-P1.md, hashed in PLAN-P1.sha256.
#   REPEAT=1 bash p1_launch.sh                       DRY: prints the plan, calls and dollars. No network, no key, no folder made
#   REPEAT=1 P1_MOCK=1 OUT=<folder> bash p1_launch.sh      scripted model, no key, every connection blocked, own output folder
#   REPEAT=1 P1_SPEND_OK=1 bash p1_launch.sh         PAID. Start it with start_p1.sh, which puts the Anthropic key in the environment
# The same line resumes a cut run. Finished questions are never run again.
# Hard stops: $60 on the Anthropic ledger, $10 on the other one, each over all repeats together. Higher caps are refused, lower ones are allowed.
# Exactly one of done.flag or failed.flag ends a run, in the folder of the repeat. SPEND_STOP and BILLING_STOP are named in failed.flag.
# Every chunk (one setting and arm) takes the queue of the computer by itself, so other jobs get their turn between chunks.
# Copied and changed from out/claude-chicago/code/scripts/launchers/run_prompt_arms.sh.
set -u
W=$(cd "$(dirname "$0")" && pwd); cd "$W" || exit 2; unset SOCRATA_APP_TOKEN ANTHROPIC_BASE_URL ANTHROPIC_AUTH_TOKEN
REPEAT=${REPEAT:?set REPEAT to 1, 2 or 3}; [[ $REPEAT =~ ^[123]$ ]] || { echo "REPEAT must be 1, 2 or 3"; exit 2; }
SETTINGS=${SETTINGS:-"qwen32 glm gemini haiku55 haiku45 sonnet55"}
case $REPEAT in 1) D4="none table year rows" ;; 2) D4="rows year table none" ;; 3) D4="table rows none year" ;; esac   # the order of the arms changes with the repeat
ARMS=${ARMS:-$D4}; CAP=${CAP:-10}; CAP_ANTHROPIC=${CAP_ANTHROPIC:-60}; K=${KEYS:?a folder with one key file for each vendor}; Q=$W/questions_p1.jsonl
PY=${PY:-python}
LANE=${LANE:-env}
MOCK=(); RUNS=${OUT:-$W/runs}; CACHE=$RUNS/portal_cache
if [ "${P1_MOCK:-0}" = 1 ]; then
  [ -n "${OUT:-}" ] || { echo "a mock run needs its own OUT"; exit 2; }
  MOCK=(--mock); CACHE=$W/cache_snapshot
fi
OFF='{"extra_body":{"chat_template_kwargs":{"enable_thinking":false}}}'
flags() { case $1 in # the same flags as in the earlier Chicago runs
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
for a in $ARMS; do case $a in none|table|year|rows) ;; *) echo "unknown arm $a"; exit 2 ;; esac; done
N=$(wc -l < "$Q") || exit 2; TOTAL=$((N * $(wc -w <<<"$SETTINGS") * $(wc -w <<<"$ARMS")))
echo "repeat $REPEAT | settings: $SETTINGS | arms: $ARMS | $N questions | $TOTAL episodes | output $RUNS/r$REPEAT"
python3 -B p1_cost.py "$N" "$SETTINGS" "$ARMS" "$RUNS" "$CAP_ANTHROPIC" "$CAP" || exit 2
if [ ${#MOCK[@]} -eq 0 ] && [ "${P1_SPEND_OK:-0}" != 1 ]; then echo "DRY: nothing was called and nothing was spent. Set P1_SPEND_OK=1 to spend"; exit 0; fi
grep -v '^#' PLAN-P1.sha256 | sha256sum -c --quiet || { echo "the plan, a script or an input differs from its hash"; exit 2; }
if [ ${#MOCK[@]} -eq 0 ] && [[ $SETTINGS == *haiku* || $SETTINGS == *sonnet* ]]; then
  [ -n "${ANTHROPIC_API_KEY:-}" ] || { echo "ANTHROPIC_API_KEY is not set: start with start_p1.sh"; exit 2; }
fi
mkdir -p "$RUNS"; RUNS=$(cd "$RUNS" && pwd); O=$RUNS/r$REPEAT; mkdir -p "$O/logs" "$CACHE"
exec 7>"$RUNS/launcher.lock"; flock -n 7 || { echo "another P1 launcher holds $RUNS"; exit 3; }   # one repeat at a time, so that each ledger has one writer
rm -f "$O"/done.flag "$O"/failed.flag; echo $$ > "$O/launcher.pid"; echo $TOTAL > "$O/plan"
state() { echo "$(date +%s) $*" > "$O/state.tmp" && mv "$O/state.tmp" "$O/state"; echo "$(date '+%F %T') $*"; }
fail() { state "FAILED $*"; echo "$*" > "$O/failed.flag"; exit 1; }
trap 'fail "stopped by a signal"' TERM INT HUP
lane() { state "LANE_WAIT $1"; shift; "$LANE" "$@"; }   # the job itself writes RUNNING when it has the lane
export O SOCRATA_429_LOG=$O/portal_429.jsonl PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1; touch "$SOCRATA_429_LOG"
run() { echo "$(date +%s) RUNNING $1" > "$O/state"; shift; exec 7>&-; exec "$@"; }; export -f run
gold() { # $1 = pre or post. Asks the city again for all answers
  [ -s "$O/gold_$1.jsonl" ] && return 0
  if [ ${#MOCK[@]} -gt 0 ]; then cp gold_p1.jsonl "$O/gold_$1.jsonl"; return; fi
  cp gold_p1.jsonl "$O/gold_$1.tmp.jsonl"
  lane "gold $1" bash -c 'run "$@"' _ "gold $1" env -u ANTHROPIC_API_KEY $PY code/scripts/groundtruth.py --questions "$Q" --out "$O/gold_$1.tmp.jsonl" --summary-out "$O/gold_$1.summary.json" > "$O/gold_$1.log" 2>&1 || return 1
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
BAD= PILOTED=
for n in $SETTINGS; do
  mapfile -t F < <(flags $n); GONE=; L=$RUNS/ledger_other.jsonl; C=$CAP
  case $n in haiku*|sonnet*) L=$RUNS/ledger_anthropic.jsonl; C=$CAP_ANTHROPIC ;; esac
  for a in $ARMS; do
    S=$O/$a/$n; mkdir -p "$S"; T="$n $a"
    [ -n "$GONE" ] && { BAD="$BAD [$T model gone]"; continue; }
    [ "$(good "$S")" -eq $N ] && { state "SKIP $T is complete"; continue; }
    A=(p1_run.py --arm $a --repeat $REPEAT --cache "$CACHE" --setting $n --ledger "$L" --cap $C "${MOCK[@]}" -- "${F[@]}" --dataset chicago_crashes --questions "$Q" --groundtruth "$O/gold_pre.jsonl"
       --conditions neutral --result-max-chars 4000 --retry-errors --i-know-this-costs-money --out-dir "$S")
    for try in 0 1 2 3; do  # try 0 is one question, once per setting. Tries 2 and 3 only repeat episodes that ended in a transport error
      [ $try = 0 ] && [ "$PILOTED" = $n ] && continue
      W1=(--workers 6); [ $try = 0 ] && W1=(--workers 1 --limit 1)
      lane "$T try=$try" bash -c 'run "$@"' _ "$T try=$try" $PY "${A[@]}" "${W1[@]}" > "$O/logs/$n.$a.try$try.log" 2>&1; rc=$?
      G=$(good "$S"); state "CHUNK $T try=$try rc=$rc complete=$G/$N portal429=$(wc -l < "$SOCRATA_429_LOG")"
      [ $rc = 76 ] && fail "BILLING_STOP during $T, $G of $N questions done: $(grep -h 'BILLING STOP' "$O/logs/$n.$a.try$try.log" | tail -1 | cut -c1-300)"
      [ $rc = 77 ] && { GONE=1; state "MODEL_GONE $n"; break; }
      [ $rc = 75 ] && fail "SPEND_STOP during $T, $G of $N questions done"
      [ $rc -ge 128 ] && fail "chunk $T was killed, rc=$rc"
      [ $try = 0 ] && { { [ $rc -ne 0 ] || [ "$G" -lt 1 ]; } && break; PILOTED=$n; }
      [ "$G" -eq $N ] && break
      [ $try -gt 0 ] && [ ${#MOCK[@]} -eq 0 ] && sleep 20
    done
    [ "$(good "$S")" -eq $N ] || BAD="$BAD [$T]"
  done
done
gold post || fail "gold post: see gold_post.log"
[ -z "$BAD" ] || fail "incomplete:$BAD"
state "DONE all chunks complete"; echo "$(date -u '+%F %T') UTC" > "$O/done.flag"
