#!/bin/bash
# gpt-oss-120b for high-throughput 100k dialogue generation on one 8x H100 node.
#
# Key differences from run_dialogues_100k.sbatch / the 10k run:
#   vLLM v0.10.1 -> v0.31.0          (20+ minor versions of throughput work)
#   1 remote server -> 4 replicas    --data-parallel-size 4 behind ONE url, so
#                                    --backend api --workers 128 actually fans out
#   weights from /fsx (94% full)     -> local NVMe, 61 GB, loads in ~2 min not ~12
#   --gpu-mem 0.85 -> 0.92           more KV cache -> more concurrent sequences
#
# The 10k part used a single server (report.json: workers 128, tp 2,
# base_url 10.20.144.213:8000), i.e. ONE copy. This runs four.
#
#   ./start_gptoss_dp4.sh [port]
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="${LOG_DIR:-/tmp/vllm-logs}"
mkdir -p "$LOG_DIR"

PORT="${1:-8000}"
OWNER="${OWNER:-$(whoami)}"
CONTAINER_NAME="${OWNER}-gptoss-dp4"
IMAGE=vllm/vllm-openai:v0.31.0
MODEL=/root/.cache/gpt-oss-120b     # staged on local NVMe
DP="${DP:-4}"                       # replicas
TP="${TP:-2}"                       # GPUs per replica (DP*TP must be 8)
MAX_NUM_SEQS="${MAX_NUM_SEQS:-64}"  # per replica

docker rm -f "$CONTAINER_NAME" 2>/dev/null || true
echo "Starting gpt-oss-120b: DP=$DP x TP=$TP on port $PORT ..."

docker run --gpus all \
    --privileged --ipc=host \
    --shm-size 16g \
    -p "${PORT}:8000" \
    --name "$CONTAINER_NAME" \
    --label "owner=$OWNER" \
    -v /opt/dlami/nvme/.cache:/root/.cache \
    "$IMAGE" \
    "$MODEL" \
    --served-model-name openai/gpt-oss-120b \
    --data-parallel-size "$DP" \
    --tensor-parallel-size "$TP" \
    --max-model-len 16384 \
    --max-num-seqs "$MAX_NUM_SEQS" \
    --gpu-memory-utilization 0.92 \
    --port 8000 \
    --host 0.0.0.0 \
    2>&1 | tee "$LOG_DIR/${CONTAINER_NAME}.log"
