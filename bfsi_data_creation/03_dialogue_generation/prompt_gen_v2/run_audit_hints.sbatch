#!/bin/bash
# Answer-hint audit (audit_hints.py) with gpt-oss-120b. Submit from prompt_gen/. Output: ../review/hint_audit.md and .json
#SBATCH -J bfsi-hint-audit
#SBATCH -p dev
#SBATCH -w ip-10-20-173-10
#SBATCH --exclusive
#SBATCH --gres=gpu:h100:8
#SBATCH --time=00:45:00
#SBATCH -o ../review/slurm-audit-%j.log
M=/fsx/opensource-models/hub/models--openai--gpt-oss-120b
P=$(cd "$SLURM_SUBMIT_DIR/.." && pwd)
srun --container-image=vllm/vllm-openai:v0.10.1 --container-mounts=$M:$M:ro,$P:$P \
     --container-workdir=$P/prompt_gen bash -c '
export HF_HUB_OFFLINE=1 HF_HOME=/tmp/hf XDG_CACHE_HOME=/tmp/cache VLLM_CACHE_ROOT=/tmp/vllm TRITON_CACHE_DIR=/tmp/triton
export CUDA_VISIBLE_DEVICES=$(python3 gpu_pick.py 2)
echo "running on GPUs $CUDA_VISIBLE_DEVICES"
python3 audit_hints.py --scenarios S02,S04'
