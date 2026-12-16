#!/bin/bash
# Dialogues for one 10k part of ../scenarios_100k (10k, 20k, ... 110k), on one node: one copy of gpt-oss-120b per free
# pair of H100s (4 copies), each on its own share (shard) of the part, 100 scripts per batch, each batch saved before
# the next. Output: ../dialogues_100k/<part>/. About 3 hours per part (4 Dec 2026 test: 50 dialogues per copy in ~3 min,
# plus ~12 min to load the model).
#
# Submit from the prompt_gen folder, one job per part (they can run at the same time on different nodes):
#     mkdir -p ../dialogues_100k
#     PART=10k sbatch run_dialogues_100k.sbatch
#     PART=20k sbatch run_dialogues_100k.sbatch      ... and so on up to 110k
# Progress over all parts (any time, from prompt_gen):  python3 progress.py
# Resubmitting a part continues where it stopped (finished, review and failed dialogues are skipped).
# More than one node for one part: add --array=0-1 (2 nodes) etc.; keep the same number when resubmitting that part.
# Note (4 Dec 2026): some nodes Slurm lists as idle have GPUs in use outside Slurm; only GPUs with at least
# 70 GiB free are used, paired up. If a node has fewer than 4 free pairs, its pairs take its shards in turn.
#SBATCH -J bfsi-dlg-100k
#SBATCH -p dev
#SBATCH --array=0
#SBATCH --exclusive
#SBATCH --gres=gpu:h100:8
#SBATCH --time=48:00:00
#SBATCH -o ../dialogues_100k/slurm-%A_%a.log

if [ -z "$PART" ] && [ -z "$SCRIPTS" ]; then echo "set PART, e.g. PART=10k sbatch run_dialogues_100k.sbatch"; exit 1; fi
SCRIPTS=${SCRIPTS:-../scenarios_100k/$PART}
OUT=${OUT:-../dialogues_100k/$PART}
echo "part $PART: scripts $SCRIPTS -> $OUT"
EXTRA=${EXTRA:-}                          # extra options for generate_dialogues.py, e.g. "--limit 100" for a test
PER_NODE=${PER_NODE:-4}                 # shards per node; PER_NODE=1 for a small test on one pair (one model load)
NODES=${SLURM_ARRAY_TASK_COUNT:-1}
TASK=${SLURM_ARRAY_TASK_ID:-0}
NSHARDS=$((NODES * PER_NODE))

M=/fsx/opensource-models/hub/models--openai--gpt-oss-120b
SNAP=$M/snapshots/b5c939de8f754692c1647ca79fbf85e8c1e70f8a
P=$(cd "$SLURM_SUBMIT_DIR/.." && pwd)     # the S2S_dec_release folder (submit from prompt_gen/)
mkdir -p "$P/prompt_gen/$OUT/logs"
echo "node $(hostname), task $TASK of $NODES, shards $((TASK * PER_NODE)) to $((TASK * PER_NODE + PER_NODE - 1)) of $NSHARDS"

srun --container-image=vllm/vllm-openai:v0.10.1 \
     --container-mounts=$M:$M:ro,$P:$P \
     --container-workdir=$P/prompt_gen \
     bash -c "
export HF_HUB_OFFLINE=1 HF_HOME=/tmp/hf XDG_CACHE_HOME=/tmp/cache
python3 -c 'import torch; [print(\"GPU\", i, round(torch.cuda.mem_get_info(i)[0]/2**30), \"GiB free\") for i in range(torch.cuda.device_count())]'
PAIRS=\$(python3 -c '
import torch
f = [i for i in range(torch.cuda.device_count()) if torch.cuda.mem_get_info(i)[0] >= 70 * 2**30]
print(\" \".join(f\"{f[k]},{f[k+1]}\" for k in range(0, len(f) - 1, 2)))')
PAIRS=(\$PAIRS)
NP=\${#PAIRS[@]}
if [ \$NP -eq 0 ]; then echo 'no free pair of GPUs on this node'; exit 1; fi
echo \"free GPU pairs: \${PAIRS[*]}\"
for k in \$(seq 0 \$((NP - 1))); do
  (
    for s in \$(seq $((TASK * PER_NODE)) $((TASK * PER_NODE + PER_NODE - 1))); do
      [ \$(( (s - $((TASK * PER_NODE))) % NP )) -eq \$k ] || continue
      echo \"shard \$s/$NSHARDS on GPUs \${PAIRS[\$k]}, log $OUT/logs/shard\$s.log\"
      CUDA_VISIBLE_DEVICES=\${PAIRS[\$k]} VLLM_CACHE_ROOT=/tmp/vllm_\$k TRITON_CACHE_DIR=/tmp/triton_\$k \
      python3 generate_dialogues.py --backend vllm --model $SNAP --scripts $SCRIPTS --out $OUT --batch-size 100 \
          --tp 2 --gpu-mem 0.85 --max-tokens 8000 --reasoning-effort low --shard \$s/$NSHARDS $EXTRA \
          >> $OUT/logs/shard\$s.log 2>&1
      echo \"shard \$s finished (exit \$?)\"
    done
  ) &
done
wait
"
