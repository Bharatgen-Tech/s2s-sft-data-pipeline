#!/bin/bash
# Runs inside the vLLM container (see run_eval.sbatch). Same 20 scripts, same settings, first attempt only:
# Qwen2.5-7B on one GPU and gpt-oss-120b on two, side by side, then the blind judge on the two gpt-oss GPUs.
set -u
SNAP=$1
export HF_HOME=/tmp/hf XDG_CACHE_HOME=/tmp/cache VLLM_CACHE_ROOT=/tmp/vllm TRITON_CACHE_DIR=/tmp/triton
python3 - <<'PY'
import torch
for i in range(torch.cuda.device_count()):
    print("GPU", i, round(torch.cuda.mem_get_info(i)[0] / 2**30), "GiB free")
PY
read A B C < <(python3 - <<'PY'
import torch
f = [torch.cuda.mem_get_info(i)[0] for i in range(torch.cuda.device_count())]
print(*sorted(range(len(f)), key=f.__getitem__, reverse=True)[:3])
PY
)
echo "gpt-oss on GPUs $A,$B; Qwen on GPU $C"
CUDA_VISIBLE_DEVICES=$C python3 generate_dialogues.py --backend vllm --model Qwen/Qwen2.5-7B-Instruct \
    --out ../eval/qwen --retries 0 --gpu-mem 0.85 > ../eval/gen_qwen.log 2>&1 &
CUDA_VISIBLE_DEVICES=$A,$B HF_HUB_OFFLINE=1 python3 generate_dialogues.py --backend vllm --model $SNAP --tp 2 \
    --out ../eval/gptoss --retries 0 --gpu-mem 0.85 --max-tokens 8000 --reasoning-effort low > ../eval/gen_gptoss.log 2>&1 &
wait
grep -h "round 1\|done:" ../eval/gen_qwen.log ../eval/gen_gptoss.log
CUDA_VISIBLE_DEVICES=$A,$B HF_HUB_OFFLINE=1 python3 eval_dialogues.py --runs qwen=../eval/qwen gptoss=../eval/gptoss \
    --judge-model $SNAP --tp 2 --out ../eval
