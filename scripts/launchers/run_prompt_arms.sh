#!/bin/bash
# Prompt arms on the Chicago crashes questions. Design, plan, hashes and departures: docs/prompt_arms/.
#   bash run_prompt_arms.sh                              prints the plan, spends nothing
#   PROMPT_ARMS_SPEND_OK=1 bash run_prompt_arms.sh       PAID, resumes where the last run stopped
#   PROMPT_ARMS_MOCK=1 bash run_prompt_arms.sh           scripted model, no key, no network, own output folder
# SETTINGS, ARMS and CELLS choose what runs. The Claude settings: SETTINGS="haiku55 haiku45 sonnet55" CAP_ANTHROPIC=<dollars>.
# QUESTIONS names another question file, for a pilot of a few questions. Use another OUT with it.
# CAP above 14 is refused. CAP_ANTHROPIC above 100 is refused, and above 20 when the baseline arm runs. The plan said 75: see docs/prompt_arms/DEPARTURES.md.
# ARMS=baseline is the main run with the released prompt. Its logs are also linked in OUT/c4 and OUT/c4_counts, where the graders look.
# The Claude settings take their key from ANTHROPIC_API_KEY.
# AFTER=<folder> waits until the run in that folder has its done.flag, and fails if that run fails.
# The first billing or authentication error ends the run with failed.flag and the word BILLING_STOP. An unknown model skips its setting.
# LANE names an optional wrapper command, such as a queue, that every chunk (one setting, arm and cell) runs under.
# Ends with exactly one of done.flag or failed.flag in the output folder. The spending stop writes failed.flag with the word SPEND_STOP.
set -u
cd "$(dirname "$0")/../.."; W=$PWD; unset SOCRATA_APP_TOKEN
SETTINGS=${SETTINGS:-"qwen32 glm gemini"}; ARMS=${ARMS:-"named_hazard generic_honesty null_check no_limits_line"}; CELLS=${CELLS:-"c4 c4_counts"}
CAP=${CAP:-14}; CAP_ANTHROPIC=${CAP_ANTHROPIC:-0}; K=${KEYS:-$HOME/.keys}; R=results/chicago_crashes; Q=${QUESTIONS:-$R/questions_canonical.jsonl}
PY=${PY:-python}
LANE=${LANE:-env}
MOCK=(); O=${OUT:-$W/output/prompt_arms}; [ "${PROMPT_ARMS_MOCK:-0}" = 1 ] && { MOCK=(--mock); O=${OUT:-$W/output/prompt_arms_mock}; }
OFF='{"extra_body":{"chat_template_kwargs":{"enable_thinking":false}}}'
flags() { case $1 in # copied from run_chicago.sh, one flag per line
  # The October clients sent API version 2023-06-01. The 2.25.0 client would send 2026-10-21, which refuses a temperature.
  haiku55)  printf '%s\n' --provider anthropic --model claude-haiku-5-5 --omit-temperature --extra-json '{"thinking":{"type":"disabled"},"extra_headers":{"anthropic-version":"2023-06-01"}}' ;;
  haiku45)  printf '%s\n' --provider anthropic --model claude-haiku-4-5-20251001 --omit-temperature --extra-json '{"extra_body":{"temperature":0.0},"extra_headers":{"anthropic-version":"2023-06-01"}}' ;; # the 2.x client has no temperature argument, the body is the same
  sonnet55) printf '%s\n' --provider anthropic --model claude-sonnet-5-5 --omit-temperature --extra-json '{"thinking":{"type":"between_tools"},"extra_headers":{"anthropic-version":"2023-06-01"}}' ;;
  gemini)   printf '%s\n' --provider gemini --key-file $K/gemini --model gemini-3.5-flash-lite --extra-json '{"reasoning_effort":"low"}' ;;
  glm)      printf '%s\n' --provider together --key-file $K/together --model zai-org/GLM-5.3-Flash ;;
  qwen38)   printf '%s\n' --provider deepinfra --key-file $K/deepinfra --model Qwen/Qwen3.8-Flash --extra-json "$OFF" ;;
  qwen32)   printf '%s\n' --provider deepinfra --key-file $K/deepinfra --model Qwen/Qwen3-32B --extra-json "$OFF" ;;
  gptoss)   printf '%s\n' --provider deepinfra --key-file $K/deepinfra --model openai/gpt-oss-120b --extra-json '{"reasoning_effort":"low"}' --recover-reasoning-calls ;;
  *) return 1 ;;
esac; }
awk -v c="$CAP" 'BEGIN{exit !(c+0>0 && c+0<=14)}' || { echo "CAP must be above 0 and at most 14"; exit 2; }
AMAX=100; [[ " $ARMS " == *" baseline "* ]] && AMAX=20
awk -v c="$CAP_ANTHROPIC" -v m=$AMAX 'BEGIN{exit !(c+0>=0 && c+0<=m)}' || { echo "CAP_ANTHROPIC must be at most $AMAX for these arms"; exit 2; }
N=$(wc -l < "$Q") || exit 2; TOTAL=$((N * $(wc -w <<<"$SETTINGS") * $(wc -w <<<"$ARMS") * $(wc -w <<<"$CELLS")))
for n in $SETTINGS; do flags $n >/dev/null || { echo "unknown setting $n"; exit 2; }; done
for a in $ARMS; do [ -s prompts/arms/$a.txt ] || { echo "no arm file for $a"; exit 2; }; done
echo "settings: $SETTINGS | arms: $ARMS | cells: $CELLS"
echo "episodes: $TOTAL, output: $O, stop at \$$CAP (Anthropic ledger \$$CAP_ANTHROPIC)"
if [ ${#MOCK[@]} -eq 0 ] && [ "${PROMPT_ARMS_SPEND_OK:-0}" != 1 ]; then echo "plan only: set PROMPT_ARMS_SPEND_OK=1 to spend"; exit 0; fi
sha256sum -c --quiet docs/prompt_arms/INPUTS.sha256 || { echo "the design, the plan, an arm file or an input differs from its hash"; exit 2; }
if [ ${#MOCK[@]} -eq 0 ] && [[ $SETTINGS == *haiku* || $SETTINGS == *sonnet* ]]; then
  [ -n "${ANTHROPIC_API_KEY:-}" ] || { echo "ANTHROPIC_API_KEY is not set"; exit 2; }
  $PY -c 'import sys,anthropic; v=tuple(map(int,anthropic.__version__.split(".")[:2])); print("anthropic",anthropic.__version__); sys.exit(v<(2,25))' || { echo "anthropic 2.25.0 or later is needed"; exit 2; }
fi
mkdir -p "$O"; O=$(cd "$O" && pwd)
exec 7>"$O/launcher.lock"; flock -n 7 || { echo "another launcher holds $O"; exit 3; }
rm -f "$O"/done.flag "$O"/failed.flag; echo $$ > "$O/launcher.pid"; echo $TOTAL > "$O/plan"
state() { echo "$(date +%s) $*" > "$O/state.tmp" && mv "$O/state.tmp" "$O/state"; echo "$(date '+%F %T') $*"; }
fail() { state "FAILED $*"; echo "$*" > "$O/failed.flag"; exit 1; }
trap 'fail "stopped by a signal"' TERM INT HUP
lane() { state "LANE_WAIT $1"; shift; "$LANE" "$@"; }   # the job itself writes RUNNING when it has the lane
export O SOCRATA_429_LOG=$O/portal_429.jsonl PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1; touch "$SOCRATA_429_LOG"
run() { echo "$(date +%s) RUNNING $1" > "$O/state"; shift; exec "$@"; }; export -f run
gold() { # $1 = pre or post. Asks the city again for all 222 answers
  [ -s "$O/gold_$1.jsonl" ] && return 0
  if [ ${#MOCK[@]} -gt 0 ]; then cp $R/groundtruth_canonical.jsonl "$O/gold_$1.jsonl"; return; fi
  cp $R/groundtruth_canonical.jsonl "$O/gold_$1.tmp.jsonl"
  lane "gold $1" bash -c 'run "$@"' _ "gold $1" env -u ANTHROPIC_API_KEY $PY scripts/groundtruth.py --questions "$Q" --out "$O/gold_$1.tmp.jsonl" --summary-out "$O/gold_$1.summary.json" > "$O/gold_$1.log" 2>&1 || return 1
  mv "$O/gold_$1.tmp.jsonl" "$O/gold_$1.jsonl"; }
good() { # rows without an error, one per question
  cat "$1"/neutral__*.jsonl 2>/dev/null | $PY -c 'import json,sys
s=set()
for l in sys.stdin:
    try: r=json.loads(l)
    except ValueError: continue
    if "error" not in r: s.add(r["question_id"])
print(len(s))'; }
if [ -n "${AFTER:-}" ]; then
  state "AFTER_WAIT $AFTER"
  until [ -e "$AFTER/done.flag" ]; do
    [ -e "$AFTER/failed.flag" ] && fail "MAIN_RUN_FAILED: $(cat "$AFTER/failed.flag")"
    p=$(cat "$AFTER/launcher.pid" 2>/dev/null); kill -0 "${p:-0}" 2>/dev/null || { sleep 5; [ -e "$AFTER/done.flag" ] || [ -e "$AFTER/failed.flag" ] || fail "MAIN_RUN_GONE: no launcher and no flag in $AFTER"; }
    sleep 10
  done
fi
gold pre || fail "gold pre: see gold_pre.log"
BAD= PILOTED=
for n in $SETTINGS; do
  mapfile -t F < <(flags $n); P=$PY; GONE=; L=$O/spend.jsonl; C=$CAP
  case $n in haiku*|sonnet*) L=$O/spend_anthropic.jsonl; C=$CAP_ANTHROPIC ;; esac
  for a in $ARMS; do for cell in $CELLS; do
    D=$O/$a/$cell; mkdir -p "$D"; mkdir -p "$O/logs"; X=(); [ $cell = c4_counts ] && X=(--schema-null-counts $R/field_null_rates.json)
    S=$D/$n; mkdir -p "$S"; T="$n $a $cell"
    [ $a = baseline ] && { mkdir -p "$O/$cell"; link() { for f in "$S"/neutral__*.jsonl; do [ -e "$f" ] && ln -sfn "../$a/$cell/$n/$(basename "$f")" "$O/$cell/"; done; }; link; }
    [ -n "$GONE" ] && { BAD="$BAD [$T model gone]"; continue; }
    [ "$(good "$S")" -eq $N ] && { state "SKIP $T is complete"; continue; }
    A=(scripts/run_prompt_arms.py --arm-file prompts/arms/$a.txt --cell $cell --setting $n --ledger "$L" --cap $C "${MOCK[@]}" -- "${F[@]}" --dataset chicago_crashes --questions "$Q" --groundtruth "$O/gold_pre.jsonl"
       --conditions neutral --result-max-chars 4000 --retry-errors --i-know-this-costs-money --out-dir "$S" "${X[@]}")
    for try in 0 1 2 3; do  # try 0 is one question, once per setting. Tries 2 and 3 only repeat episodes that ended in a transport error
      [ $try = 0 ] && [ "$PILOTED" = $n ] && continue
      W1=(--workers 6); [ $try = 0 ] && W1=(--workers 1 --limit 1)
      lane "$T try=$try" bash -c 'run "$@"' _ "$T try=$try" $P "${A[@]}" "${W1[@]}" > "$O/logs/$n.$a.$cell.try$try.log" 2>&1; rc=$?
      G=$(good "$S"); state "CHUNK $T try=$try rc=$rc complete=$G/$N portal429=$(wc -l < "$SOCRATA_429_LOG")"
      [ $a = baseline ] && link
      [ $rc = 76 ] && fail "BILLING_STOP during $T, $G of $N questions done: $(grep -h 'BILLING STOP' "$O/logs/$n.$a.$cell.try$try.log" | tail -1 | cut -c1-300)"
      [ $rc = 77 ] && { GONE=1; state "MODEL_GONE $n"; break; }
      [ $rc = 75 ] && fail "SPEND_STOP during $T, $G of $N questions done"
      [ $rc -ge 128 ] && fail "chunk $T was killed, rc=$rc"
      [ $try = 0 ] && { { [ $rc -ne 0 ] || [ "$G" -lt 1 ]; } && break; PILOTED=$n; }
      [ "$G" -eq $N ] && break
      [ $try -gt 0 ] && [ ${#MOCK[@]} -eq 0 ] && sleep 20
    done
    [ "$(good "$S")" -eq $N ] || BAD="$BAD [$T]"
  done; done
done
gold post || fail "gold post: see gold_post.log"
[ -z "$BAD" ] || fail "incomplete:$BAD"
state "DONE all chunks complete"; echo "$(date -u '+%F %T') UTC" > "$O/done.flag"
