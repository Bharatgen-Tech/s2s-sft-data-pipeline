#!/bin/bash
# Fish Audio Drama-3 via vllm-omni, one server per GPU (8 servers, ports 8191+).
#
# Matches the configuration that ran for 7 days on ip-10-20-241-38:
#   vllm serve fishaudio/drama-3 --omni --port <p>      (minimal flags)
# No --allowed-local-media-path: drama3_render.py sends reference audio as
# base64 data URIs, not file paths, so REF_ROOT/hifitts_core is NOT needed
# (that default in the repo's start_fish_drama3.sh is stale - the directory
# does not exist on the node where Drama-3 actually ran).
#
# Voice references live on shared /fsx, so any node can serve this:
#   insurance_gen/{voice_pool.jsonl,ref_bank_spont.json,drama3_refs_tight/}
set -uo pipefail
OWNER="${OWNER:-$(whoami)}"
IMAGE=vllm/vllm-omni:v0.32.0
MODEL=fishaudio/drama-3
PORT="${PORT:-8191}"
NGPU="${NGPU:-8}"
GPUS="${GPUS:-$(seq 0 $((NGPU-1)))}"
HUB="${HUB:-/opt/dlami/nvme/dhruv_gen/hf/hub}"   # node-local Drama-3 snapshot (44 GB)
LOG_DIR="${LOG_DIR:-/tmp/fish-logs}"; mkdir -p "$LOG_DIR"

for g in $GPUS; do
  P=$((PORT+g)); NAME="${OWNER}-fish-d3-$g"
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  echo "starting $NAME on GPU $g port $P"
  docker run -d --gpus all -e CUDA_VISIBLE_DEVICES="$g" \
      --ipc=host --shm-size 16g \
      -p "${P}:8000" --name "$NAME" --label "owner=$OWNER" \
      -v /opt/dlami/nvme/.cache:/root/.cache -v "$HUB":/hf_hub:ro \
      -v /fsx:/fsx \
      -e HF_HUB_CACHE=/hf_hub -e HF_HUB_OFFLINE=1 \
      `# HF_HUB_CACHE, not HF_HOME: the snapshot lives at <dir>/models--*, whereas` \
      `# HF_HOME expects <dir>/hub/models--*. Wrong one + OFFLINE=1 = LocalEntryNotFoundError.` \
      -e VLLM_USE_FLASHINFER_SAMPLER=0 \
      "$IMAGE" vllm serve "$MODEL" --omni --host 0.0.0.0 --port 8000 >/dev/null
done
echo "waiting for health..."
for g in $GPUS; do
  P=$((PORT+g)); NAME="${OWNER}-fish-d3-$g"
  until curl -sf --max-time 3 "http://localhost:$P/health" >/dev/null 2>&1; do
    sleep 10
    docker ps --format '{{.Names}}' | grep -qx "$NAME" || { echo "FAILED: $NAME died"; docker logs "$NAME" 2>&1 | grep -iE "error|Traceback" | tail -5; exit 1; }
  done
  echo "  port $P healthy"
done
echo "ALL_FISH_SERVERS_HEALTHY"
