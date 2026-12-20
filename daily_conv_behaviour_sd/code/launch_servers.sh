#!/bin/bash
# Start model servers on one node. Run on the node itself.
#   bash launch_servers.sh gptoss  <first_port> <gpu pairs...>   e.g. gptoss 8100 0,1 2,3 4,5 6,7
#   bash launch_servers.sh drama3  <first_port> <gpus...>        e.g. drama3 8200 0 1 2 3
# gpt-oss-120b: vLLM, TP=2, weights in $HF_DIR (copy the HF cache dir between nodes instead of re-downloading).
# Drama 3: vLLM-omni from the drama3 venv in $D3_DIR (uv python + venvs + hf cache).
set -e; kind=$1; port=$2; shift 2; i=0
HF_DIR=${HF_DIR:-/opt/dlami/nvme/dhruv.patil/hf}; D3_DIR=${D3_DIR:-/opt/dlami/nvme/dhruv.patil/d3}; ME=${ME:-dhruv.patil}
for g in "$@"; do
  p=$((port + i)); n=$ME-$kind-$((p % 100))
  if [ $kind = gptoss ]; then
    docker run -d --name $n --label owner=$ME --gpus "\"device=$g\"" --network host --ipc host -e HF_HUB_OFFLINE=1 \
      -v $HF_DIR:/root/.cache/huggingface vllm/vllm-openai:latest \
      --model openai/gpt-oss-120b --tensor-parallel-size 2 --max-model-len 16384 --port $p --gpu-memory-utilization 0.92
  else
    docker run -d --name $n --label owner=$ME --gpus "\"device=$g\"" --network host --ipc host \
      -v $D3_DIR/uvpython:/root/.local/share/uv/python -v $D3_DIR/venvs:/nvme/dhruv_models/venvs -v $D3_DIR/hf:/nvme/dhruv_models/hf \
      pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel bash -c "apt-get update -qq && apt-get install -y -qq --no-install-recommends libgl1 libglib2.0-0 libxcb1 >/dev/null; exec /nvme/dhruv_models/venvs/drama3_033/bin/vllm serve fishaudio/drama-3 --omni --port $p"
  fi
  i=$((i + 1))
done
