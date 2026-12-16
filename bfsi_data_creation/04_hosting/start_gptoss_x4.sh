#!/bin/bash
# FOUR independent TP2 gpt-oss servers, ports 8001-8004, one per GPU pair.
#
# Why not one --data-parallel-size 4 server: DP round-robins requests across
# replicas and each replica has its OWN prefix cache. In --split mode every turn
# re-sends the growing dialogue, so turn N+1 should hit turn N's cached prefix --
# but only if it lands on the same replica. Measured on the DP4 server:
# prefix cache hit rate 42.1%, with prefill 72.8% of all tokens processed.
# Pinning each client shard to one server (run_sharded_x4.sh) restores locality.
#
# GPU pinning uses CUDA_VISIBLE_DEVICES, not --gpus device=..., which is what
# Priti's sbatch does and avoids docker's quoting pitfalls.
set -uo pipefail
OWNER="${OWNER:-$(whoami)}"
IMAGE=vllm/vllm-openai:v0.31.0
MODEL=/root/.cache/gpt-oss-120b
MAX_NUM_SEQS="${MAX_NUM_SEQS:-256}"
LOG_DIR="${LOG_DIR:-/tmp/vllm-logs}"; mkdir -p "$LOG_DIR"

for k in 0 1 2 3; do
  PORT=$((8001+k)); GPUS="$((k*2)),$((k*2+1))"; NAME="${OWNER}-gptoss-$PORT"
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  echo "starting $NAME on GPUs $GPUS port $PORT"
  docker run -d --gpus all -e CUDA_VISIBLE_DEVICES="$GPUS" \
      --privileged --ipc=host --shm-size 16g \
      -p "${PORT}:8000" --name "$NAME" --label "owner=$OWNER" \
      -v /opt/dlami/nvme/.cache:/root/.cache \
      "$IMAGE" "$MODEL" \
      --served-model-name openai/gpt-oss-120b \
      --tensor-parallel-size 2 \
      --max-model-len 16384 --max-num-seqs "$MAX_NUM_SEQS" \
      --gpu-memory-utilization 0.92 \
      --port 8000 --host 0.0.0.0 >/dev/null
done
echo "all 4 launched; waiting for health"
for k in 0 1 2 3; do
  PORT=$((8001+k)); NAME="${OWNER}-gptoss-$PORT"
  until curl -sf --max-time 3 "http://localhost:$PORT/health" >/dev/null 2>&1; do
    sleep 10
    docker ps --format '{{.Names}}' | grep -qx "$NAME" || { echo "FAILED: $NAME died"; docker logs "$NAME" 2>&1 | grep -iE "error|Traceback|out of memory" | tail -5; exit 1; }
  done
  echo "  port $PORT healthy"
done
echo "ALL_4_SERVERS_HEALTHY"
