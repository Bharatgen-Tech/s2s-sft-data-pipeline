#!/bin/bash
# FULL SET: dialogues for every script in ../Generated_Scenarios_10k, 100 scripts per batch (each batch is saved before the next).
# Rerunning continues where it stopped. Expect about 6 to 8 hours for 10k on two GPUs.
# Uses the shared gpt-oss-120b, via vLLM, on two H100s.
# Submit from the prompt_gen folder:  mkdir -p ../Generated_Dialogues_10k && sbatch run_dialogues_10k.sbatch
# Output: ../Generated_Dialogues_10k/ (dialogues, report.json, slurm-<job>.log)
#
# Note (4 Dec 2026): several nodes that Slurm lists as idle have GPUs in use by processes outside Slurm.
# The job therefore asks for a whole node, then runs on the two GPUs with the most free memory.
# The model weights take 66 GiB, so one H100 has no room left for the cache: the model is split over 2 GPUs (--tp 2).
# Change the node in the -w line if ip-10-20-173-10 is busy.
#SBATCH -J bfsi-dlg-10k
#SBATCH -p dev
#SBATCH -w ip-10-20-173-10
#SBATCH --exclusive
#SBATCH --gres=gpu:h100:8
#SBATCH --time=24:00:00
#SBATCH -o ../Generated_Dialogues_10k/slurm-%j.log

M=/fsx/opensource-models/hub/models--openai--gpt-oss-120b
SNAP=$M/snapshots/b5c939de8f754692c1647ca79fbf85e8c1e70f8a
P=$(cd "$SLURM_SUBMIT_DIR/.." && pwd)     # the S2S_dec_release folder this file sits in (submit from prompt_gen/)

srun --container-image=vllm/vllm-openai:v0.10.1 \
     --container-mounts=$M:$M:ro,$P:$P \
     --container-workdir=$P/prompt_gen \
     bash -c "
export HF_HUB_OFFLINE=1 HF_HOME=/tmp/hf XDG_CACHE_HOME=/tmp/cache VLLM_CACHE_ROOT=/tmp/vllm TRITON_CACHE_DIR=/tmp/triton
FREE=\$(python3 -c 'import torch; f=[torch.cuda.mem_get_info(i)[0] for i in range(torch.cuda.device_count())]; print(\",\".join(str(i) for i in sorted(range(len(f)), key=f.__getitem__, reverse=True)[:2]))')
python3 -c 'import torch; [print(\"GPU\", i, round(torch.cuda.mem_get_info(i)[0]/2**30), \"GiB free\") for i in range(torch.cuda.device_count())]'
echo \"running on GPUs \$FREE\"
export CUDA_VISIBLE_DEVICES=\$FREE
python3 generate_dialogues.py --backend vllm --model $SNAP --scripts ../Generated_Scenarios_10k --out ../Generated_Dialogues_10k --batch-size 100 \
    --tp 2 --gpu-mem 0.85 --max-tokens 8000 --reasoning-effort low
"
