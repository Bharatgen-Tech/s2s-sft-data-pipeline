#!/bin/bash
# Start Drama 3 (one vLLM-omni server per free GPU) on a node and add its URLs to the live TTS server list.
# First run on a node copies the environment (11 GB venv + uv python) and the 39 GB model to /opt/dlami/nvme/dhruv.patil/d3.
#   bash add_drama3_node.sh <host> [gpu ids, default: every GPU with < 1 GB used]
set -e -o pipefail
H=$1; shift || true; GPUS="$*"
SERVERS=${SERVERS:-/nvme/dhruv.patil_text_data/sft_text_full/drama3_servers.txt}; NODES=${NODES:-/nvme/dhruv.patil_text_data/sft_text_full/drama3_nodes.txt}
IMG=${IMG:-pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel}   # has gcc (triton needs it)
PORT0=${PORT0:-8200}; R=/opt/dlami/nvme/dhruv.patil/d3
SRC_VENV=/nvme/dhruv_models/venvs; SRC_HF=/nvme/dhruv_models/hf; SRC_PY=/nvme/dhruv.patil_text_data/drama3_deploy/uvpython
[ -z "$H" ] && { echo "usage: $0 <host> [gpu ids]"; exit 1; }
S="ssh -o BatchMode=yes -o ConnectTimeout=20 $H"
IP=$($S hostname -I | awk '{print $1}')
[ -z "$GPUS" ] && GPUS=$($S "nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits" | awk -F', ' '$2 < 1000 {printf "%s ", $1}')
[ -z "$GPUS" ] && { echo "$H: no free GPU"; exit 1; }
$S "docker image inspect $IMG >/dev/null 2>&1 || docker pull -q $IMG >/dev/null" || { echo "$H: cannot get $IMG"; exit 1; }
if ! $S "test -f $R/.copied"; then
  echo "$H: copying env + model (~50 GB)"; $S "mkdir -p $R/venvs $R/hf/hub $R/uvpython"
  $S "test -x $R/venvs/drama3_033/bin/vllm" || tar -C $SRC_VENV -cf - drama3_033 | $S "tar -C $R/venvs -xf -"
  # model files are root-only here: read them through a throw-away root container
  docker run --rm --label owner=dhruv.patil -v $SRC_HF/hub:/h:ro python:3.12-slim tar -h -C /h -cf - models--fishaudio--drama-3/snapshots models--fishaudio--drama-3/refs | $S "tar -C $R/hf/hub -xf -"
  [ "$($S "du -sLm $R/hf/hub/models--fishaudio--drama-3/snapshots | cut -f1")" -gt 38000 ] || { echo "$H: model copy incomplete"; exit 1; }
  tar -C $SRC_PY -cf - . | $S "tar -C $R/uvpython -xf -"
  $S "touch $R/.copied"
fi
echo "$H ($IP): GPUs $GPUS, image $IMG"
PRE="apt-get update -qq && apt-get install -y -qq --no-install-recommends libgl1 libglib2.0-0 libxcb1 >/dev/null"
M="-v $R/venvs:/nvme/dhruv_models/venvs -v $R/hf:/nvme/dhruv_models/hf -v $R/uvpython:/root/.local/share/uv/python"
E="-e HF_HOME=/nvme/dhruv_models/hf -e HF_HUB_OFFLINE=1 -e VLLM_USE_FLASHINFER_SAMPLER=0"
for g in $GPUS; do
  $S "docker rm -f dhruv.patil-drama3-$g >/dev/null 2>&1; docker run -d --gpus '\"device=$g\"' --name dhruv.patil-drama3-$g --label owner=dhruv.patil --ipc=host --network host --cpus 20 $M $E $IMG bash -c \"$PRE; exec /nvme/dhruv_models/venvs/drama3_033/bin/vllm serve fishaudio/drama-3 --omni --port $((PORT0+g))\" >/dev/null"
done
grep -qx "$H" "$NODES" 2>/dev/null || echo "$H" >> "$NODES"
echo "waiting for the servers to load..."
left="$GPUS"
for k in $(seq 1 80); do
  nl=""; for g in $left; do
    u=http://$IP:$((PORT0+g))
    if curl -s -m 120 $u/v1/audio/speech -H 'Content-Type: application/json' -d '{"model":"fishaudio/drama-3","input":"Hello, this is a quick test.","voice":"default","response_format":"wav","max_new_tokens":300}' -o /tmp/d3chk.$$ && head -c 4 /tmp/d3chk.$$ | grep -q RIFF; then
      grep -qx "$u" "$SERVERS" 2>/dev/null || echo "$u" >> "$SERVERS"; echo "  added $u"
    else nl="$nl $g"; fi
  done; left="$nl"; [ -z "${left// }" ] && break; sleep 15
done
[ -n "${left// }" ] && echo "not ready after 20 min on GPUs:$left (see: ssh $H docker logs dhruv.patil-drama3-<gpu>)"
echo "servers in list: $(grep -c . "$SERVERS")"
