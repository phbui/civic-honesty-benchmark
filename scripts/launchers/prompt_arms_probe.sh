#!/bin/bash
# The state of a prompt-arms run. prompt_arms_probe.sh ok|fail|progress <output folder>
O=${2:?output folder}
alive() { [ -s "$O/launcher.pid" ] && cat "/proc/$(cat "$O/launcher.pid")/cmdline" 2>/dev/null | tr '\0' ' ' | grep -q run_prompt_arms; }
case $1 in
  ok) # done.flag is written only when every chunk is complete. The logs must also hold as many episodes as the plan names
    [ -e "$O/done.flag" ] && [ ! -e "$O/failed.flag" ] && [ -s "$O/plan" ] && [ "$(cat "$O"/*/*/*/neutral__*.jsonl 2>/dev/null | wc -l)" -ge "$(cat "$O/plan")" ] ;;
  fail) # a failure flag, or a launcher that is gone without any flag (a restart leaves this state)
    [ -e "$O/failed.flag" ] && { cat "$O/failed.flag"; exit 0; }
    [ -e "$O/launcher.pid" ] && [ ! -e "$O/done.flag" ] && ! alive && [ ! -e "$O/done.flag" ] && { echo "launcher is gone, last state: $(cat "$O/state")"; exit 0; }
    exit 1 ;;
  progress) # calls so far. While the lane is busy the minutes waited are shown, so waiting is not read as a stall
    [ -s "$O/state" ] || { echo "not started"; exit 0; }
    read -r t s rest < "$O/state"; e=$(cat "$O"/*/*/*/neutral__*.jsonl 2>/dev/null | grep -vcE '"prompt_version": "[^"]*", "error": '); c=$(cat "$O"/spend*.jsonl 2>/dev/null | wc -l)
    d=$(tail -qn1 "$O"/spend*.jsonl 2>/dev/null | grep -o '"total": [0-9.]*' | tr -dc '0-9. ' | xargs)
    w=; [[ "$s" = *_WAIT ]] && w=" waited $(( ($(date +%s) - t) / 60 )) min"
    q=$(find "$(dirname "$0")/../../.cache/socrata" -name '*.json' 2>/dev/null | wc -l)
    echo "$s $rest$w | episodes $e of $(cat "$O/plan" 2>/dev/null) | calls $c | portal files $q | dollars $d" ;;
  *) echo "ok|fail|progress"; exit 2 ;;
esac
