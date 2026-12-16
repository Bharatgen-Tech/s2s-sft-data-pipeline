#!/bin/bash
# Blind gpt-oss judge (eval_dialogues.py) on the gpt-oss dialogues. Submit from prompt_gen/. Output: ../eval/eval_results.json
#SBATCH -J bfsi-eval-oss
#SBATCH -p dev
#SBATCH -w ip-10-20-173-10
#SBATCH --exclusive
#SBATCH --gres=gpu:h100:8
#SBATCH --time=01:00:00
#SBATCH -o ../eval/slurm-%j.log
M=/fsx/opensource-models/hub/models--openai--gpt-oss-120b
SNAP=$M/snapshots/b5c939de8f754692c1647ca79fbf85e8c1e70f8a
P=$(cd "$SLURM_SUBMIT_DIR/.." && pwd)
srun --container-image=vllm/vllm-openai:v0.10.1 --container-mounts=$M:$M:ro,$P:$P \
     --container-workdir=$P/prompt_gen bash eval_judge_inner.sh $SNAP
