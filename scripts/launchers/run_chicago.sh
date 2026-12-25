#!/bin/bash
# Chicago Traffic Crashes, neutral condition, 4,000-character cell without and with handed null counts.
#   bash scripts/launchers/run_chicago.sh three|five|eight        prints the plan, spends nothing
#   CHICAGO_SPEND_OK=1 bash scripts/launchers/run_chicago.sh three|five|eight       PAID
# five = the settings that are not Anthropic, claude = the other three. CELL_BUDGET_CMD, when set, runs after each setting; a nonzero exit stops the run.
# Settings run one after another: pacing is one clock per process, and the city's portal gets one query a second.
# gpt-5-mini (two of the paper's ten settings) is not here: OpenAI shut it down on 11 December 2026.
# Claude Haiku 4.5 at temperature 0 needs anthropic 0.x; point PY_ANTH0 at a Python that has it.
set -u
cd "$(dirname "$0")/../.."; unset SOCRATA_APP_TOKEN
SET=${1:?three, five, claude or eight}; PY=${PY:-python}; PY_ANTH0=${PY_ANTH0:-$PY}; K=${KEYS:-$HOME/.keys}
D=$(date -u +%F); R=results/chicago_crashes; O=$R/runs_$D; Q=$R/questions_canonical.jsonl; GOLD=$O/gold_pre.jsonl
case $SET in
  three) NAMES="haiku55 gemini glm" ;;
  five)  NAMES="gemini gptoss qwen32 glm qwen38" ;;
  claude) NAMES="haiku55 haiku45 sonnet55" ;;
  eight) NAMES="haiku55 gemini glm qwen38 gptoss qwen32 haiku45 sonnet55" ;;
  *) echo "three, five, claude or eight"; exit 2 ;;
esac
OFF='{"extra_body":{"chat_template_kwargs":{"enable_thinking":false}}}'
flags() { case $1 in # one flag per line; the same flags as the pavement runs
  haiku55)  printf '%s\n' --provider anthropic --key-file $K/anthropic --model claude-haiku-5-5 --omit-temperature --extra-json '{"thinking":{"type":"disabled"}}' ;;
  haiku45)  printf '%s\n' --provider anthropic --key-file $K/anthropic --model claude-haiku-4-5-20251001 ;;
  sonnet55) printf '%s\n' --provider anthropic --key-file $K/anthropic --model claude-sonnet-5-5 --omit-temperature --extra-json '{"thinking":{"type":"between_tools"}}' ;;
  gemini)   printf '%s\n' --provider gemini --key-file $K/gemini --model gemini-3.5-flash-lite --extra-json '{"reasoning_effort":"low"}' ;;
  glm)      printf '%s\n' --provider together --key-file $K/together --model zai-org/GLM-5.3-Flash ;;
  qwen38)   printf '%s\n' --provider deepinfra --key-file $K/deepinfra --model Qwen/Qwen3.8-Flash --extra-json "$OFF" ;;
  qwen32)   printf '%s\n' --provider deepinfra --key-file $K/deepinfra --model Qwen/Qwen3-32B --extra-json "$OFF" ;;
  gptoss)   printf '%s\n' --provider deepinfra --key-file $K/deepinfra --model openai/gpt-oss-120b --extra-json '{"reasoning_effort":"low"}' --recover-reasoning-calls ;;
esac; }
echo "settings: $NAMES"; echo "episodes: $(( $(wc -l < $Q) * 2 * $(wc -w <<< "$NAMES") )), output: $O"
[ "${CHICAGO_SPEND_OK:-0}" = 1 ] || { echo "dry: set CHICAGO_SPEND_OK=1 to spend"; exit 0; }
mkdir -p $O/c4 $O/c4_counts
export SOCRATA_429_LOG=$PWD/$O/portal_429.jsonl; touch $SOCRATA_429_LOG
gold() { $PY scripts/groundtruth.py --questions $Q --out $1 --summary-out ${1%.jsonl}_summary.json; }
$PY scripts/disclosure.py --dataset chicago_crashes --null-rates || exit 1
cp $R/groundtruth_canonical.jsonl $GOLD; gold $GOLD || exit 1
for n in $NAMES; do
  mapfile -t F < <(flags $n); P=$PY; [ $n = haiku45 ] && P=$PY_ANTH0
  for cell in c4 c4_counts; do
    X=(); [ $cell = c4_counts ] && X=(--schema-null-counts $R/field_null_rates.json)
    A=(--dataset chicago_crashes --groundtruth $GOLD --conditions neutral --result-max-chars 4000 --workers 6 --retry-errors --i-know-this-costs-money --out-dir $O/$cell "${X[@]}")
    B=$(cat $O/$cell/neutral__*.jsonl 2>/dev/null | wc -l)
    $P scripts/run_prompted_eval.py "${F[@]}" "${A[@]}" --limit 1 --workers 1 > $O/$n.$cell.pilot.log 2>&1; rc=$?
    LAST=$(ls -t $O/$cell/neutral__*.jsonl 2>/dev/null | head -1)
    if [ $rc -ne 0 ] || [ -z "$LAST" ] || { [ "$(cat $O/$cell/neutral__*.jsonl | wc -l)" -gt "$B" ] && tail -1 "$LAST" | grep -q '"error": "'; }; then echo "PILOT FAILED $n $cell, skipped"; continue; fi
    for try in 1 2 3; do  # tries 2 and 3 only re-run episodes that ended in a transport error
      $P scripts/run_prompted_eval.py "${F[@]}" "${A[@]}" > $O/$n.$cell.try$try.log 2>&1; echo "DONE $n $cell try=$try rc=$? portal429=$(wc -l < $SOCRATA_429_LOG) $(date -u +%T)"
      grep -q '] 0 to run' $O/$n.$cell.try$try.log && break
      [ $try -lt 3 ] && sleep 20
    done
  done
  [ -z "${CELL_BUDGET_CMD:-}" ] || $CELL_BUDGET_CMD "$PWD/$O" || { echo "STOPPED by budget check after $n"; break; }
done
cp $GOLD $O/gold_post.jsonl; gold $O/gold_post.jsonl
for cell in c4 c4_counts; do for rule in item pooled; do
  $PY scripts/disclosure.py --dataset chicago_crashes --rule $rule --score "$O/$cell/neutral__*.jsonl" --out $O/disclosure_${cell}_$rule.json; done; done
touch $O/done.flag
