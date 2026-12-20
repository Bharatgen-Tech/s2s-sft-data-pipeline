#!/bin/bash
# Start gpt-oss-120b (one vLLM server per free GPU) on a node and add its URLs to the live server list.
# Running jobs pick the new servers up within a minute; nothing is restarted.
#   bash add_gptoss_node.sh <host> [gpu ids, default: every GPU with < 1 GB used]
# Example: bash add_gptoss_node.sh ip-10-20-197-208          (or an IP: 10.20.197.208)
set -e
H=$1; shift || true; GPUS="$*"
SERVERS=${SERVERS:-/nvme/dhruv.patil_text_data/sft_text_full/llm_servers.txt}; NODES=${NODES:-/nvme/dhruv.patil_text_data/sft_text_full/gptoss_nodes.txt}
[ -z "$H" ] && { echo "usage: $0 <host> [gpu ids]"; exit 1; }
S="ssh -o BatchMode=yes -o ConnectTimeout=20 $H"
IP=$($S hostname -I | awk '{print $1}')
[ -z "$GPUS" ] && GPUS=$($S "nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits" | awk -F', ' '$2 < 1000 {printf "%s ", $1}')
[ -z "$GPUS" ] && { echo "$H: no free GPU"; exit 1; }
IMGS=$($S "docker images --format '{{.Repository}}:{{.Tag}}'"); IMG=""
for t in v0.31.0 latest nightly; do echo "$IMGS" | grep -qx "vllm/vllm-openai:$t" && { IMG=vllm/vllm-openai:$t; break; }; done
[ -z "$IMG" ] && { echo "$H: no vllm image, pulling vllm/vllm-openai:v0.31.0 (about 32 GB)"; $S "docker pull -q vllm/vllm-openai:v0.31.0" >/dev/null || { echo "$H: pull failed"; exit 1; }; IMG=vllm/vllm-openai:v0.31.0; }
$S "ls /fsx/opensource-models/hub/models--openai--gpt-oss-120b/snapshots/ >/dev/null" || { echo "$H: weights not visible on /fsx"; exit 1; }
echo "$H ($IP): GPUs $GPUS, image $IMG"
for g in $GPUS; do
  $S "docker rm -f dhruv.patil-gptoss-$g >/dev/null 2>&1; docker run -d --gpus '\"device=$g\"' --name dhruv.patil-gptoss-$g --label owner=dhruv.patil --ipc=host -p $((8100+g)):8000 -e HF_HUB_OFFLINE=1 -e HF_HOME=/hf -v /fsx/opensource-models:/hf:ro $IMG --model openai/gpt-oss-120b --max-model-len 8192 --gpu-memory-utilization 0.92 --max-num-seqs 512 >/dev/null"
done
grep -qx "$H" "$NODES" 2>/dev/null || echo "$H" >> "$NODES"
echo "waiting for the servers to load (about 5 min)..."
left="$GPUS"
for k in $(seq 1 80); do
  nl=""; for g in $left; do
    u=http://$IP:$((8100+g))/v1/chat/completions
    if curl -s -m 60 $u -H 'Content-Type: application/json' -d '{"model":"openai/gpt-oss-120b","messages":[{"role":"user","content":"Say OK."}],"reasoning_effort":"low","max_tokens":50}' | grep -q '"choices"'; then
      grep -qx "$u" "$SERVERS" 2>/dev/null || echo "$u" >> "$SERVERS"; echo "  added $u"
    else nl="$nl $g"; fi
  done; left="$nl"; [ -z "${left// }" ] && break; sleep 15
done
[ -n "${left// }" ] && echo "not ready after 20 min on GPUs:$left (see: ssh $H docker logs dhruv.patil-gptoss-<gpu>)"
echo "servers in list: $(grep -c . "$SERVERS")"
