#!/bin/bash
# Qwen2.5-7B vs gpt-oss-120b on the same 20 scripts, then a blind gpt-oss judge (eval_dialogues.py).
# Submit from prompt_gen/:  sbatch run_eval.sbatch      Output: ../eval/ (eval_results.json, dialogues, logs)
# Qwen is downloaded from Hugging Face into /tmp inside the container; gpt-oss is the shared copy, read-only.
#SBATCH -J bfsi-eval
#SBATCH -p dev
#SBATCH -w ip-10-20-173-10
#SBATCH --exclusive
#SBATCH --gres=gpu:h100:8
#SBATCH --time=01:30:00
#SBATCH -o ../eval/slurm-%j.log
M=/fsx/opensource-models/hub/models--openai--gpt-oss-120b
SNAP=$M/snapshots/b5c939de8f754692c1647ca79fbf85e8c1e70f8a
P=$(cd "$SLURM_SUBMIT_DIR/.." && pwd)
srun --container-image=vllm/vllm-openai:v0.10.1 --container-mounts=$M:$M:ro,$P:$P \
     --container-workdir=$P/prompt_gen bash eval_inner.sh $SNAP
