#!/bin/bash
# Run a list of parts sequentially on THIS node, 24 shards each, against the 4
# local TP2 gpt-oss servers. One part per node at a time; parts are independent
# so nodes need no coordination.
#
#   PARTS="20k 40k 60k 80k 100k" ./run_all_parts.sh
#
# Script source: prompt_gen_v2 (finalised 10 Dec). No --plans filter: all patterns.
# Config measured on ip-10-20-227-40: batch 200 + 24 shards took the server from
# starving (wait=0, 8% util) to saturated (wait~500, 92-100%), 5.53 -> 22.27 req/s.
set -uo pipefail
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues
PARTS="${PARTS:?set PARTS, e.g. PARTS=\"20k 40k\"}"
SHARDS="${SHARDS:-24}"
LABEL="${LABEL:-full110k}"
HOST=$(hostname -s)
LOG=/tmp/all_parts_$HOST.log

echo "=== $HOST: parts [$PARTS], $SHARDS shards each ===" | tee -a "$LOG"
for P in $PARTS; do
  echo "--- $(date '+%H:%M:%S') START part $P on $HOST" | tee -a "$LOG"
  SECS=$SECONDS
  PART="$P" SHARDS="$SHARDS" SHARD_OFFSET=0 TOTAL_SHARDS="$SHARDS" \
    LABEL="$LABEL" OUT="$D/pilot/$LABEL/$P" \
    bash "$D/run_sharded_x4.sh" >> "$LOG" 2>&1
  N=$(find "$D/pilot/$LABEL/$P" -name '*.json' -not -path '*_judge*' -not -name 'report_shard*' 2>/dev/null | wc -l)
  E=$((SECONDS - SECS))
  echo "--- $(date '+%H:%M:%S') DONE part $P: $N dialogues in $((E/60)) min ($(python3 -c "print(f'{$N*60/max($E,1):.1f}')") /min)" | tee -a "$LOG"
done
echo "=== $HOST: all parts done ===" | tee -a "$LOG"
