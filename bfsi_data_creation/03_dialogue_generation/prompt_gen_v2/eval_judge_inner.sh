#!/bin/bash
# Runs inside the vLLM container (see run_eval_gptoss.sbatch): blind gpt-oss judge on gpt-oss dialogue folders.
set -u
SNAP=$1
export HF_HUB_OFFLINE=1 HF_HOME=/tmp/hf XDG_CACHE_HOME=/tmp/cache VLLM_CACHE_ROOT=/tmp/vllm TRITON_CACHE_DIR=/tmp/triton
read A B < <(python3 - <<'PY'
import torch
f = [torch.cuda.mem_get_info(i)[0] for i in range(torch.cuda.device_count())]
print(*sorted(range(len(f)), key=f.__getitem__, reverse=True)[:2])
PY
)
echo "judge on GPUs $A,$B"
CUDA_VISIBLE_DEVICES=$A,$B python3 eval_dialogues.py --runs gptoss_raw=../eval/gptoss gptoss_final=../Generated_Dialogues_gptoss \
    --judge-model $SNAP --tp 2 --out ../eval
