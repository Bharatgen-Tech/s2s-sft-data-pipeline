#!/bin/bash
# Join this node to the BFSI v3 render (24 Dec 2026). Run it on any node whose Drama 3 servers answer on 8020-8027
# (start them with sft-data/scripts/start_d3.sh). It starts Whisper (if not running) and the render driver, which takes
# calls from the shared queue in BFSI_v3/render_full and uploads each finished call to S3. Safe to run again: it restarts
# the driver, which takes back its own unfinished calls. To remove a node: docker rm -f dhruv.patil-bfsi-render
# (its unfinished calls are taken over by the other nodes after 15 min).
# Containers: dhruv.patil-whisper, dhruv.patil-bfsi-render (label owner=dhruv.patil).
set -u
F=/fsx/speech_data/team_folders/dhruv.patil/BFSI_v3; CODE=$F/scripts/tts_render_fast
IMAGE=pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel; NODE=$(hostname -I | awk '{print $1}')
S3=${S3:-s3://bg-speech-data/admin/SFT-data/BFSI_v2}
ROOT=${ROOT:-render_full}; CNAME=${CNAME:-dhruv.patil-bfsi-render}   # e.g. ROOT=render_caller40k CNAME=dhruv.patil-c40k-render for the 40k caller-first set
if [ -d /opt/dlami/nvme/dhruv.patil/d3/venvs ] && [ -d /opt/dlami/nvme/dhruv.patil/whisper/fw_venv ]; then        # nodes set up by start_d3.sh
  D=/opt/dlami/nvme/dhruv.patil/d3; L=/opt/dlami/nvme/dhruv.patil/bfsi_render${ROOT#render_full}
  WMOUNT="-v /opt/dlami/nvme/dhruv.patil/whisper:/nvme/dhruv_gen"
  RMOUNT="-v $D/venvs:/nvme/dhruv_models/venvs -v $D/uvpython:/root/.local/share/uv/python"; PY=/nvme/dhruv_models/venvs/drama3_033/bin/python
elif [ -d /nvme/dhruv_gen/venv ]; then                       # nodes set up by run_node.sh
  L=/nvme/dhruv_gen/bfsi_render${ROOT#render_full}; WMOUNT="-v /nvme/dhruv_gen:/nvme/dhruv_gen"; RMOUNT="$WMOUNT"; PY=/nvme/dhruv_gen/venv/bin/python
else
  echo "$NODE: no Drama 3 environment found"; exit 1
fi
G=$(for g in 0 1 2 3 4 5 6 7; do curl -s -m 3 localhost:$((8020+g))/v1/models >/dev/null && echo $g; done)
[ -z "$G" ] && { echo "$NODE: no Drama 3 server answers on 8020-8027"; exit 1; }
SERVERS=$(for g in $G; do printf 'http://127.0.0.1:%d,' $((8020+g)); done); GPUS=$(echo $G | tr ' ' ',')
if ! curl -s -m 3 localhost:8090/v1/models >/dev/null; then
  docker rm -f dhruv.patil-whisper >/dev/null 2>&1
  SP=/nvme/dhruv_gen/fw_venv/lib/python3.12/site-packages
  docker run -d --label owner=dhruv.patil --name dhruv.patil-whisper --gpus all --network host --restart unless-stopped \
    $WMOUNT -v /fsx:/fsx -e HF_HOME=/nvme/dhruv_gen/hf -e HF_HUB_OFFLINE=1 -e GPUS=$GPUS \
    -e LD_LIBRARY_PATH=$SP/nvidia/cublas/lib:$SP/nvidia/cudnn/lib $IMAGE bash $CODE/start_whisper.sh >/dev/null
  for i in $(seq 1 30); do curl -s -m 3 localhost:8090/v1/models >/dev/null && break; sleep 5; done
fi
curl -s -m 3 localhost:8090/v1/models >/dev/null || { echo "$NODE: Whisper did not come up"; exit 1; }
docker rm -f $CNAME >/dev/null 2>&1
docker run -d --label owner=dhruv.patil --name $CNAME --network host --restart on-failure \
  $RMOUNT -v /fsx:/fsx -v $L:$L -v /usr/local/aws-cli:/usr/local/aws-cli:ro \
  -e PAUSE_TAKES=8 -e PROSODY=1 -e WHISPER_URL=http://127.0.0.1:8090 -e CHOOSE_PROCS=4 -e OMP_NUM_THREADS=2 \
  -e PYTHONPATH=$F/_pylib $IMAGE bash -c "mkdir -p $L && exec $PY $CODE/render_full.py $F/$ROOT \
    --node $NODE --s3 $S3 --local $L --servers ${SERVERS%,} --per-server ${PER_SERVER:-16} --workers ${WORKERS:-32}" >/dev/null
echo "$NODE: render started on GPUs $GPUS"
