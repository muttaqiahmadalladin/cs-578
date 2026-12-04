#!/bin/zsh
# Judge calls on the 417 mixed MATH pools: GPT Luna and GPT Terra side by side, then GPT Luna's
# repeatability batch. Each step reruns after a quota stop (15 min wait, up to 30 tries).
cd ~/cs-578-math
step() {  # label, then the votes arguments
  local label=$1; shift
  for i in {1..30}; do
    echo "$(date '+%F %T') $label: try $i" >> results/math_votes_$label.log
    python3 -m experiments.math_main votes "$@" >> results/math_votes_$label.log 2>&1
    if python3 -m experiments.math_main votes "$@" --check >> results/math_votes_$label.log 2>&1; then
      echo "$(date '+%F %T') $label: complete" >> results/math_votes_$label.log; return 0
    fi
    sleep 900
  done
  echo "$(date '+%F %T') $label: gave up" >> results/math_votes_$label.log; return 1
}
step luna --model gpt-6-luna --workers 16 &
step terra --model gpt-6.1-terra --workers 16 &
wait
step luna_batch2 --model gpt-6-luna --batch 2 --pools 100 --workers 24
date '+%F %T' > results/MATH_VOTES_DONE
