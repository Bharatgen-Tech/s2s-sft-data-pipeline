#!/bin/bash
# Dialogue generation for ONE part across TWO named nodes, splitting the part's
# scripts between them with --shard. Script source: prompt_gen_v2 (LOCKED,
# P1/P7). Config is the one measured on ip-10-20-227-40, 10 Dec 2026.
#
# Submit from this directory:
#     PART=20k sbatch run_dialogues_2node.sbatch
#
# Override anything:
#     PART=30k SHARDS_PER_NODE=16 PLANS=P1 sbatch run_dialogues_2node.sbatch
#
# Progress across shards:  python3 progress.py --out <OUT>
# Resubmitting the same PART continues where it stopped (finished dialogues skip).
#
# Why these settings (all measured, see MIMO_vs_GPTOSS.md):
#   --batch-size 200 per shard   : 4.0x (5.53 -> 22.27 req/s). Server goes from
#                                  starving (wait=0, 8% util) to saturated.
#                                  NB: batch size alone does nothing on a single
#                                  client; it only pays off with many shards.
#   24 shards per node           : one client process idles during the turn-retry
#                                  rounds; many shards interleave and keep the
#                                  GPUs fed. 1 -> 8 -> 24 shards = 8% -> 29% -> 40% util.
#   --max-num-seqs 256/replica   : raising it further changed nothing (wait stays 0).
#   DP4 x TP2 single server      : 4 separate TP2 servers were only 1.08x better.
#   weights on node-local disk   : 61 GB, loads in ~3 s vs ~12 min from /fsx (94% full).
#   --workers is NOT a lever     : concurrency comes from job count (~batch/2).
#
#SBATCH -J bfsi-dlg-2node
#SBATCH -p dev
#SBATCH -N 2
#SBATCH -w ip-10-20-227-40,ip-10-20-241-38
#SBATCH --ntasks-per-node=1
#SBATCH --exclusive
#SBATCH --gres=gpu:h100:8
#SBATCH --time=12:00:00
#SBATCH -o slurm-dlg-2node-%j.log
set -uo pipefail

[ -z "${PART:-}" ] && { echo "set PART, e.g. PART=20k sbatch run_dialogues_2node.sbatch"; exit 1; }

B=/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release
V2=$B/prompt_gen_v2                     # LOCKED 10 Dec 2026 for P1/P7 -- read-only, never edited
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues
WRAP=$D/generate_dialogues_mimo.py      # runtime patches only; gpt-oss path unchanged
SRC=/fsx/opensource-models/hub/models--openai--gpt-oss-120b/snapshots/b5c939de8f754692c1647ca79fbf85e8c1e70f8a

SCRIPTS="${SCRIPTS:-$B/scenarios_100k/$PART}"
OUT="${OUT:-$B/dialogues_100k/$PART}"
PLANS="${PLANS:-}"   # empty = all patterns (linguist 10 Dec: logic corrected for all)
SHARDS_PER_NODE="${SHARDS_PER_NODE:-24}"
BATCH="${BATCH:-200}"
WORKERS="${WORKERS:-128}"
MAX_TOKENS="${MAX_TOKENS:-6000}"
MAX_NUM_SEQS="${MAX_NUM_SEQS:-256}"
NODES=${SLURM_JOB_NUM_NODES:-2}
TOTAL_SHARDS=$((NODES * SHARDS_PER_NODE))
PLANSARG=""; [ -n "$PLANS" ] && PLANSARG="--plans $PLANS"
STAGE=/tmp/gpt-oss-120b

echo "part $PART | plans $PLANS | $NODES nodes x $SHARDS_PER_NODE shards = $TOTAL_SHARDS"
echo "scripts $SCRIPTS"
echo "out     $OUT"
mkdir -p "$OUT/logs"

srun --ntasks="$NODES" --ntasks-per-node=1 \
     --container-image=vllm/vllm-openai:v0.31.0 \
     --container-mounts="$SRC:$SRC:ro,$B:$B,$D:$D:ro" \
     --container-workdir="$V2" \
     bash -c "
set -uo pipefail
RANK=\${SLURM_PROCID:-0}
HOSTN=\$(hostname)
export HF_HUB_OFFLINE=1 HF_HOME=/tmp/hf XDG_CACHE_HOME=/tmp/cache VLLM_CACHE_ROOT=/tmp/vllm TRITON_CACHE_DIR=/tmp/triton
echo \"[\$HOSTN rank \$RANK] shards \$((RANK * $SHARDS_PER_NODE))..\$((RANK * $SHARDS_PER_NODE + $SHARDS_PER_NODE - 1)) of $TOTAL_SHARDS\"

# fail early if something outside Slurm already holds the GPUs (this has happened)
USED=\$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | awk '{s+=\$1} END{print s+0}')
if [ \"\$USED\" -gt 8000 ]; then
  echo \"[\$HOSTN] ERROR: \$USED MiB of GPU memory already in use by non-Slurm processes. Free it and resubmit.\"
  nvidia-smi --query-compute-apps=pid,used_memory --format=csv
  exit 1
fi

echo \"[\$HOSTN] staging weights to $STAGE\"
mkdir -p $STAGE && cp -rL $SRC/. $STAGE/ || { echo \"[\$HOSTN] stage failed\"; exit 1; }

echo \"[\$HOSTN] starting vLLM DP4 x TP2, max_num_seqs $MAX_NUM_SEQS\"
vllm serve $STAGE \
    --served-model-name openai/gpt-oss-120b \
    --data-parallel-size 4 --tensor-parallel-size 2 \
    --max-model-len 16384 --max-num-seqs $MAX_NUM_SEQS \
    --gpu-memory-utilization 0.92 \
    --host 127.0.0.1 --port 8000 > $OUT/logs/vllm-rank\$RANK.log 2>&1 &
SPID=\$!

start=\$SECONDS
until curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; do
  kill -0 \$SPID 2>/dev/null || { echo \"[\$HOSTN] server exited early\"; tail -40 $OUT/logs/vllm-rank\$RANK.log; exit 1; }
  [ \$((SECONDS-start)) -ge 1800 ] && { echo \"[\$HOSTN] health timeout\"; exit 1; }
  sleep 10
done
echo \"[\$HOSTN] server healthy after \$((SECONDS-start))s\"

for i in \$(seq 0 \$(($SHARDS_PER_NODE - 1))); do
  S=\$((RANK * $SHARDS_PER_NODE + i))
  PROMPT_GEN=$V2 python3 $WRAP \
      --backend api --base-url http://127.0.0.1:8000/v1 \
      --model openai/gpt-oss-120b --split \
      --workers $WORKERS --batch-size $BATCH --max-tokens $MAX_TOKENS \
      $PLANSARG --shard \$S/$TOTAL_SHARDS \
      --scripts '$SCRIPTS' --out '$OUT' \
      >> $OUT/logs/shard\$S.log 2>&1 &
  sleep 2                     # stagger: unstaggered shards burst in lockstep
done
wait
echo \"[\$HOSTN] all shards done\"
kill \$SPID 2>/dev/null
"
echo "part $PART finished on both nodes"
