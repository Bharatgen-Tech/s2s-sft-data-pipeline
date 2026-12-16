#!/bin/bash
# N shard clients spread across 4 independent TP2 servers (8001-8004), with each
# shard PINNED to one server so all turns of its dialogues hit the same prefix
# cache. See start_gptoss_x4.sh for why.
set -uo pipefail
B=/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues

PART="${PART:-20k}"; SHARDS="${SHARDS:-24}"; N="${N:-}"   # N empty = no --limit, do the whole shard
WORKERS="${WORKERS:-128}"; BATCH="${BATCH:-200}"; MAX_TOKENS="${MAX_TOKENS:-6000}"
LABEL="${LABEL:-x4}"; IMAGE="${IMAGE:-pytorch/pytorch:latest}"
PLANS="${PLANS:-}"   # empty = all patterns (linguist 10 Dec: logic corrected for all)
# Two-node split: node A uses SHARD_OFFSET=0, node B SHARD_OFFSET=$SHARDS,
# both with TOTAL_SHARDS=$((2*SHARDS)), so the part is divided with no overlap.
SHARD_OFFSET="${SHARD_OFFSET:-0}"
TOTAL_SHARDS="${TOTAL_SHARDS:-$SHARDS}"
MODEL=openai/gpt-oss-120b
# Default: my own space (non-destructive). Point OUT at Priti's
# $B/dialogues_100k/$PART for a real production run -- that needs RW on her tree.
OUT="${OUT:-$D/pilot/$LABEL/$PART}"
case "$OUT" in "$B"/*) BMODE=rw ;; *) BMODE=ro ;; esac

for k in 0 1 2 3; do
  curl -sf --max-time 5 "http://localhost:$((8001+k))/health" >/dev/null || { echo "ERROR: server $((8001+k)) not healthy"; exit 1; }
done
docker rm -f "$(whoami)-dlg-$LABEL-$PART-$(hostname -s)" >/dev/null 2>&1 || true
echo "=== $SHARDS shards (offset $SHARD_OFFSET of $TOTAL_SHARDS) across 4 servers | batch $BATCH | workers $WORKERS | plans $PLANS | limit ${N:-none} ==="

LIMIT=""; [ -n "$N" ] && LIMIT="--limit $N"
PLANSARG=""; [ -n "$PLANS" ] && PLANSARG="--plans $PLANS"
CMD=""
for i in $(seq 0 $((SHARDS-1))); do
  PORT=$((8001 + i % 4))
  CMD="$CMD
python3 '$D/generate_dialogues_mimo.py' --backend api --base-url 'http://localhost:$PORT/v1' \
    --model '$MODEL' --split --workers $WORKERS --batch-size $BATCH --max-tokens $MAX_TOKENS \
    $LIMIT $PLANSARG --shard $((SHARD_OFFSET + i))/$TOTAL_SHARDS --scripts '$B/scenarios_100k/$PART' --out '$OUT' \
    > '$OUT/shard$i.log' 2>&1 &
sleep 1"
done

docker run --rm --network host --name "$(whoami)-dlg-$LABEL-$PART-$(hostname -s)" --label "owner=$(whoami)" \
    -v "$B:$B:$BMODE" -v "$D:$D" -w "$B/prompt_gen_v2" \
    "$IMAGE" bash -c "mkdir -p '$OUT'
$CMD
wait
echo ALL_SHARDS_DONE"
