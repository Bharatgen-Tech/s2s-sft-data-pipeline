#!/bin/bash
# Run SHARDS client processes in parallel against ONE shared vLLM server.
#
# Why: generate_dialogues.py --split is latency-bound, not throughput-bound. Each
# turn starts with a burst (~batch_size/2 requests, since Agent and Customer turns
# are issued as separate sequential calls) then decays to a handful during the
# turn-retry rounds. Measured on one node: mean concurrency 33 of 416 capacity
# = 8% utilization, median 6. Running several independent shards interleaves
# their bursts and tails so the server stays fed.
#
# Uses her existing --shard I/N (hash partition, one report per shard,
# progress.py sums them). No change to her code.
#
#   SHARDS=8 N=50 ./run_sharded.sh
set -uo pipefail
B=/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues

PART="${PART:-20k}"; SHARDS="${SHARDS:-8}"; N="${N:-50}"
PORT="${PORT:-8000}"; MODEL="${MODEL:-openai/gpt-oss-120b}"
WORKERS="${WORKERS:-64}"; BATCH="${BATCH:-$N}"; MAX_TOKENS="${MAX_TOKENS:-6000}"
PLANS="${PLANS:-}"   # empty = all patterns (linguist 10 Dec: logic corrected for all)
LABEL="${LABEL:-sharded}"; IMAGE="${IMAGE:-pytorch/pytorch:latest}"
OUT="$D/pilot/$LABEL/$PART"

curl -sf --max-time 5 "http://localhost:$PORT/health" >/dev/null || { echo "ERROR: no server on $PORT"; exit 1; }
echo "=== $SHARDS shards x N=$N, batch $BATCH, workers $WORKERS -> port $PORT ==="

PLANSARG=""; [ -n "$PLANS" ] && PLANSARG="--plans $PLANS"
CMD=""
for i in $(seq 0 $((SHARDS-1))); do
  CMD="$CMD
python3 '$D/generate_dialogues_mimo.py' --backend api --base-url 'http://localhost:$PORT/v1' \
    --model '$MODEL' --split --workers $WORKERS --batch-size $BATCH --max-tokens $MAX_TOKENS \
    --limit $N $PLANSARG --shard $i/$SHARDS --scripts '$B/scenarios_100k/$PART' --out '$OUT' \
    > '$OUT/shard$i.log' 2>&1 &"
done

docker run --rm --network host --name "$(whoami)-dlg-$LABEL" --label "owner=$(whoami)" \
    -v "$B:$B:ro" -v "$D:$D" -w "$B/prompt_gen_v2" \
    "$IMAGE" bash -c "mkdir -p '$OUT'
$CMD
wait
echo ALL_SHARDS_DONE"
