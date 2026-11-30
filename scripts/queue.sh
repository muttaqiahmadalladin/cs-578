#!/bin/zsh
# Run the Best-of-N experiment queue detached, so it survives logout and SSH drops.
#   scripts/queue.sh start    start (or resume) the run in the background
#   scripts/queue.sh status   progress, last log lines, free disk
#   scripts/queue.sh stop     stop it; `start` resumes from the saved calls
cd "$(dirname "$0")/.." || exit 1
PY=${PY:-$(command -v python3)}
[ -x "$HOME/anaconda3/bin/python" ] && PY="$HOME/anaconda3/bin/python"
export PATH="$HOME/.local/bin:$PATH"
LOG=results/queue.log
PIDFILE=results/queue.pid
RUN=(-m experiments.llm_run --tag full_mul --task mul --per-stratum 34 --responses 64 --votes 5 --workers 6 --rate 45)

running() { [ -f $PIDFILE ] && kill -0 "$(cat $PIDFILE)" 2>/dev/null }

case "$1" in
  start)
    if running; then echo "already running (pid $(cat $PIDFILE))"; exit 0; fi
    mkdir -p results
    # The outer loop restarts the run after a crash; it exits once the run completes.
    nohup caffeinate -i /bin/zsh -c "
      until '$PY' ${RUN[*]}; do
        tail -n 3 $LOG | grep -q 'not signed in' && { echo 'QUEUE STOPPED: sign in with agy, then start again'; exit 1; }
        echo \"[\$(date +%H:%M:%S)] run exited with an error; restarting in 5 minutes\"
        sleep 300
      done
      echo \"[\$(date +%H:%M:%S)] QUEUE FINISHED\"" >> $LOG 2>&1 &
    echo $! > $PIDFILE
    echo "started (pid $!), logging to $LOG"
    ;;
  status)
    if running; then echo "running (pid $(cat $PIDFILE))"; else echo "not running"; fi
    for f in generations verifications_votes; do
      [ -f data/full_mul/$f.jsonl ] && echo "$f: $(grep -vc '"error"' data/full_mul/$f.jsonl) calls saved"
    done
    echo "free disk: $(df -h "$HOME" | awk 'NR==2 {print $4}')"
    echo "--- last log lines"; tail -n 6 $LOG 2>/dev/null
    ;;
  stop)
    if running; then pkill -P "$(cat $PIDFILE)"; kill "$(cat $PIDFILE)"; pkill -f experiments.llm_run; echo stopped; else echo "not running"; fi
    ;;
  *) echo "usage: $0 start|status|stop"; exit 1 ;;
esac
