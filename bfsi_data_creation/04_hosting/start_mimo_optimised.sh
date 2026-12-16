#!/bin/bash
# MiMo V2.6 Pro, TP8, tuned for THIS workload rather than the generic recipe.
#
# MiMo concurrency is purely KV-bound:  concurrency = KV_tokens / max_model_len
#
#   --max-model-len 16384 (generic recipe) -> 50,072/16,384 =  3.06x   <- what we first ran
#   --max-model-len  4096 (this script)    -> 50,072/ 4,096 = 12.2x    <- 4x more
#   + --kv-cache-dtype fp8 (halves KV bytes)                ~24x       <- 8x more
#
# 4096 is safe for this data: prompts average 1,152 tokens, all observed <=2,000,
# mean generation ~430. --max-tokens must come down from 6000 to match, or
# requests get rejected for exceeding context.
set -uo pipefail
OWNER="${OWNER:-$(whoami)}"
IMAGE=vllm/vllm-openai:v0.31.0
MODEL=/root/.cache/mimo-v26-pro
PORT="${PORT:-8812}"
MAXLEN="${MAXLEN:-4096}"
MAX_NUM_SEQS="${MAX_NUM_SEQS:-64}"
KVDTYPE="${KVDTYPE:-fp8}"
NAME="${OWNER}-mimo-opt"
LOG_DIR="${LOG_DIR:-/tmp/mimo-logs}"; mkdir -p "$LOG_DIR"

docker rm -f "$NAME" >/dev/null 2>&1 || true
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker pull "$IMAGE"
echo "starting $NAME: TP8, max-model-len $MAXLEN, kv-cache $KVDTYPE, max-num-seqs $MAX_NUM_SEQS"

docker run -d --gpus all --privileged --ipc=host --shm-size 16g \
    -p "${PORT}:8000" --name "$NAME" --label "owner=$OWNER" \
    -v /opt/dlami/nvme/.cache:/root/.cache \
    "$IMAGE" "$MODEL" \
    --served-model-name mimo-v26-pro \
    --trust-remote-code \
    --tensor-parallel-size 8 \
    --max-model-len "$MAXLEN" \
    --max-num-seqs "$MAX_NUM_SEQS" \
    --kv-cache-dtype "$KVDTYPE" \
    --gpu-memory-utilization 0.95 \
    --generation-config vllm \
    --reasoning-parser mimo \
    --host 0.0.0.0 --port 8000 >/dev/null

echo "waiting for health (weights ~535GB, expect 5-8 min)..."
start=$SECONDS
until curl -sf --max-time 3 "http://localhost:$PORT/health" >/dev/null 2>&1; do
  sleep 15
  docker ps --format '{{.Names}}' | grep -qx "$NAME" || { echo "FAILED: $NAME died"; docker logs "$NAME" 2>&1 | grep -iE "error|Traceback|out of memory" | tail -8; exit 1; }
  [ $((SECONDS-start)) -ge 1800 ] && { echo "health timeout"; exit 1; }
done
echo "MIMO_HEALTHY after $((SECONDS-start))s"
docker logs "$NAME" 2>&1 | grep -oE "GPU KV cache size.*|Maximum concurrency.*" | tail -2
