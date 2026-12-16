#!/bin/bash
# Appends a progress snapshot every INTERVAL seconds to PROGRESS.md.
# Both nodes write dialogues into the same /fsx tree, so one watcher sees everything.
#   nohup ./progress_watch.sh &            # default 30 min
#   INTERVAL=600 ./progress_watch.sh       # every 10 min
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues
OUTROOT="${OUTROOT:-$D/pilot/full110k}"
FILE="${FILE:-$D/PROGRESS.md}"
INTERVAL="${INTERVAL:-1800}"
TOTAL="${TOTAL:-110099}"
PARTS="10k 20k 30k 40k 50k 60k 70k 80k 90k 100k 110k"
START=$(date +%s)
PREV=0

while true; do
  NOW=$(date +%s); EL=$((NOW-START))
  SUM=0; ROWS=""
  for p in $PARTS; do
    n=$(find "$OUTROOT/$p" -name '*.json' -not -path '*_judge*' -not -name 'report_shard*' 2>/dev/null | wc -l)
    j=$(find "$OUTROOT/$p/_judge" -name '*.json' 2>/dev/null | wc -l)
    r=$(ls "$OUTROOT/$p"/report_shard*.json 2>/dev/null | wc -l)
    st="-"; [ -d "$OUTROOT/$p" ] && st="running"; [ "$r" -ge 24 ] && st="DONE"
    SUM=$((SUM+n))
    [ "$n" -gt 0 ] || [ "$st" != "-" ] && ROWS="$ROWS| $p | $n | $j | $r/24 | $st |\n"
  done
  DELTA=$((SUM-PREV)); PREV=$SUM
  RATE=$(python3 -c "print(f'{$SUM*60/max($EL,1):.1f}')" 2>/dev/null)
  R30=$(python3 -c "print(f'{$DELTA*60/max($INTERVAL,1):.1f}')" 2>/dev/null)
  ETA=$(python3 -c "
rem=$TOTAL-$SUM; r=$SUM/max($EL,1)
print('n/a' if r<=0 else f'{rem/r/3600:.1f} h')" 2>/dev/null)
  {
    echo "## $(date -u '+%Y-%m-%d %H:%M UTC')  (elapsed $((EL/3600))h $(((EL%3600)/60))m)"
    echo
    echo "**$SUM / $TOTAL dialogues** ($(python3 -c "print(f'{100*$SUM/$TOTAL:.1f}')")%)  |  +$DELTA since last  |  avg ${RATE}/min  |  last window ${R30}/min  |  ETA $ETA"
    echo
    echo "| part | dialogues | judged | shard reports | status |"
    echo "|---|---|---|---|---|"
    printf "$ROWS"
    echo
    # liveness from the filesystem (no docker CLI in this container)
    NEWEST=$(find "$OUTROOT" -name 'shard*.log' -newermt '-5 minutes' 2>/dev/null | wc -l)
    echo "- shard logs written in last 5 min: $NEWEST (0 means both nodes are idle or finished)"
    for p in $PARTS; do
      a=$(find "$OUTROOT/$p" -maxdepth 1 -name 'shard*.log' -newermt '-5 minutes' 2>/dev/null | wc -l)
      [ "$a" -gt 0 ] && echo "  - $p: $a shards active"
    done
    echo; echo "---"; echo
  } >> "$FILE"
  sleep "$INTERVAL"
done
