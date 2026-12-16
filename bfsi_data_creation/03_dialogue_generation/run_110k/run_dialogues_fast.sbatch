#!/bin/bash
# 100k dialogue generation, one Slurm job per 10k part, all parts in parallel.
#
# Differences from run_dialogues_100k.sbatch, and why (all measured 10 Dec 2026
# on ip-10-20-x, 8x H100, part 20k -- see MIMO_vs_GPTOSS.md):
#
#   vLLM v0.10.1 -> v0.31.0
#   4 separate TP2 processes -> ONE server, --data-parallel-size 4 --tensor-parallel-size 2
#       so --backend api has a single url and all 4 replicas behind it
#   --max-num-seqs 64 -> 256 per replica
#       64 x 4 = 256 was the real concurrency ceiling, NOT the KV cache. vLLM's
#       "Maximum concurrency 104.11x" assumes 16,384 tokens/request; real requests
#       average ~1,152 prompt tokens, so KV (1.7M tokens/replica) was never binding.
#   1 client process -> SHARDS parallel clients via her existing --shard I/N
#       --split is latency-bound: each turn bursts then decays to a handful during
#       the turn-retry rounds. One client = 8% GPU utilization (mean concurrency 33
#       of 256, median 6). 8 shards -> 29%, 24 shards -> 40% (5.0x).
#       NOTE: --batch-size and --workers are NOT the lever. 50 -> 400 changed
#       utilization not at all (8% both). Only more client processes help.
#   weights from /fsx (94% full) -> node-local NVMe, 61 GB, ~2 min to stage
#   --gpu-mem 0.85 -> 0.92
#
# Submit one job per remaining part (10k is already done):
#     cd <this dir>
#     for P in 20k 30k 40k 50k 60k 70k 80k 90k 100k 110k; do
#         PART=$P sbatch run_dialogues_fast.sbatch
#     done
# Progress across parts:  python3 progress.py --out <OUT>
# Resubmitting a part continues where it stopped (finished dialogues are skipped).
#
#SBATCH -J bfsi-dlg-fast
#SBATCH -p dev
#SBATCH --exclusive
#SBATCH --gres=gpu:h100:8
#SBATCH --time=08:00:00
#SBATCH -o slurm-dlg-%j.log
set -uo pipefail

[ -z "${PART:-}" ] && { echo "set PART, e.g. PART=20k sbatch run_dialogues_fast.sbatch"; exit 1; }

B=/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release
WRAP=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues/generate_dialogues_mimo.py
SRC=/fsx/opensource-models/hub/models--openai--gpt-oss-120b/snapshots/b5c939de8f754692c1647ca79fbf85e8c1e70f8a

SCRIPTS="${SCRIPTS:-$B/scenarios_100k/$PART}"
OUT="${OUT:-$B/dialogues_100k/$PART}"
SHARDS="${SHARDS:-24}"          # client processes; 24 measured at 40% utilization
WORKERS="${WORKERS:-128}"
BATCH="${BATCH:-200}"      # MEASURED: 200 vs 20 per shard = 4.0x (5.53 -> 22.27 req/s)
MAX_TOKENS="${MAX_TOKENS:-6000}"
MAX_NUM_SEQS="${MAX_NUM_SEQS:-256}"
PLANS="${PLANS:-}"   # empty = all patterns (linguist 10 Dec: logic corrected for all)       # locked prompt_gen_v2 is for P1/P7 dialogues
STAGE=/tmp/gpt-oss-120b         # node-local

echo "part $PART: $SCRIPTS -> $OUT on $(hostname), $SHARDS shards"
mkdir -p "$OUT/logs"

srun --container-image=vllm/vllm-openai:v0.31.0 \
     --container-mounts="$SRC:$SRC:ro,$B:$B,/fsx/speech_data/team_folders/dhruv.patil:/fsx/speech_data/team_folders/dhruv.patil:ro" \
     --container-workdir="$B/prompt_gen_v2" \
     bash -c "
set -uo pipefail
export HF_HUB_OFFLINE=1 HF_HOME=/tmp/hf XDG_CACHE_HOME=/tmp/cache VLLM_CACHE_ROOT=/tmp/vllm TRITON_CACHE_DIR=/tmp/triton

echo '[stage] copying weights to node-local $STAGE'
mkdir -p $STAGE && cp -rL $SRC/. $STAGE/

echo '[serve] vLLM DP=4 TP=2 max_num_seqs=$MAX_NUM_SEQS'
vllm serve $STAGE \
    --served-model-name openai/gpt-oss-120b \
    --data-parallel-size 4 --tensor-parallel-size 2 \
    --max-model-len 16384 --max-num-seqs $MAX_NUM_SEQS \
    --gpu-memory-utilization 0.92 \
    --host 127.0.0.1 --port 8000 > $OUT/logs/vllm.log 2>&1 &
SPID=\$!

start=\$SECONDS
until curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; do
  kill -0 \$SPID 2>/dev/null || { echo '[serve] exited early'; tail -30 $OUT/logs/vllm.log; exit 1; }
  [ \$((SECONDS-start)) -ge 1800 ] && { echo '[serve] health timeout'; exit 1; }
  sleep 10
done
echo \"[serve] healthy after \$((SECONDS-start))s\"

echo '[gen] launching $SHARDS shards'
for i in \$(seq 0 \$(($SHARDS-1))); do
  python3 $WRAP --backend api --base-url http://127.0.0.1:8000/v1 \
      --model openai/gpt-oss-120b --split \
      --workers $WORKERS --batch-size $BATCH --max-tokens $MAX_TOKENS \
      $PLANSARG --shard \$i/$SHARDS --scripts '$SCRIPTS' --out '$OUT' \
      >> $OUT/logs/shard\$i.log 2>&1 &
  sleep 2                      # stagger so the shards' bursts interleave
done
wait -n 2>/dev/null
wait
echo '[gen] all shards finished'
kill \$SPID 2>/dev/null
"
echo "part $PART done on $(hostname)"
