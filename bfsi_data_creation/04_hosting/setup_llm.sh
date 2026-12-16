#!/bin/bash
set -x
python3 -m venv /tmp/claude-0/-fsx-speech-data-team-folders-dhruv-patil/3030bf6e-4970-432c-8691-d194bffb8831/scratchpad/vllm_venv
/tmp/claude-0/-fsx-speech-data-team-folders-dhruv-patil/3030bf6e-4970-432c-8691-d194bffb8831/scratchpad/vllm_venv/bin/pip install -q vllm huggingface_hub 2>&1 | tail -3
echo PIP_DONE
HF_HOME=/nvme/dhruv_models/hf /tmp/claude-0/-fsx-speech-data-team-folders-dhruv-patil/3030bf6e-4970-432c-8691-d194bffb8831/scratchpad/vllm_venv/bin/python -c "from huggingface_hub import snapshot_download as s; print(s('Qwen/Qwen2.5-32B-Instruct', allow_patterns=['*.json','*.safetensors','*.txt','tokenizer*']))"
echo DL_DONE
