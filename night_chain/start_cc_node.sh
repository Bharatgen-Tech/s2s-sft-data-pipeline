#!/bin/bash
# Join this node to the chit-chat v2 render (24 Dec 2026). Run ON the node; needs Drama 3 on 8020-8027 and image dhruv.patil-bsd:1.
# Starts the GPU Whisper large-v3 service for barge.py (dhruv.patil-asr, :8190) if it is not running (it stops OUR small.en
# whisper and the BFSI render driver on this node first, to free GPU memory), then dhruv.patil-cc-render (render_cc.py on the
# shared queue chitchat_v2/render_full, uploads to S3).
C=/fsx/speech_data/team_folders/dhruv.patil/chitchat_v2; NODE=$(hostname -I | awk '{print $1}')
S3=${S3:-s3://bg-speech-data/admin/SFT-data/Chitchat-Behaviour_SD_v2}; LLM=${LLM:-http://<balancer>:8110/v1/chat/completions}
if [ -d /opt/dlami/nvme/dhruv.patil/whisper ]; then L=/opt/dlami/nvme/dhruv.patil/cc_render; WD=/opt/dlami/nvme/dhruv.patil/whisper; else L=/nvme/dhruv_gen/cc_render; WD=/nvme/dhruv_gen; fi
G=$(for g in 0 1 2 3 4 5 6 7; do curl -s -m 3 localhost:$((8020+g))/v1/models >/dev/null && echo $g; done)
[ -z "$G" ] && { echo "$NODE: no Drama 3 server answers"; exit 1; }
SERVERS=$(for g in $G; do printf 'http://127.0.0.1:%d,' $((8020+g)); done)
if ! curl -s -m 3 localhost:8190/v1/models >/dev/null; then
  for c in dhruv.patil-whisper dhruv.patil-bfsi-render; do docker update --restart=no $c >/dev/null 2>&1; docker stop -t 5 $c >/dev/null 2>&1; done
  docker rm -f dhruv.patil-asr >/dev/null 2>&1; SP=/nvme/dhruv_gen/fw_venv/lib/python3.12/site-packages
  docker run -d --label owner=dhruv.patil --name dhruv.patil-asr --gpus all --network host --restart unless-stopped -v $WD:/nvme/dhruv_gen -v /fsx:/fsx \
    -e GPUS=$(echo $G | tr ' ' ',') -e LD_LIBRARY_PATH=$SP/nvidia/cublas/lib:$SP/nvidia/cudnn/lib pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel bash $C/scripts/render_cc/start_asr.sh >/dev/null
  for i in $(seq 1 60); do curl -s -m 2 localhost:8190/v1/models >/dev/null && break; sleep 5; done
fi
ASR=""; curl -s -m 3 localhost:8190/v1/models >/dev/null && ASR="-e ASR_URL=http://127.0.0.1:8190"
docker rm -f dhruv.patil-cc-render >/dev/null 2>&1
docker run -d --label owner=dhruv.patil --name dhruv.patil-cc-render --network host --restart on-failure $ASR \
  -v /fsx:/fsx -v $L:$L -v /usr/local/aws-cli:/usr/local/aws-cli:ro dhruv.patil-bsd:1 bash -c "mkdir -p $L && exec python -I $C/scripts/render_cc/render_cc.py $C/${ROOT:-render_full} \
  --node $NODE --s3 $S3 --local $L --servers ${SERVERS%,} --per-server ${PER_SERVER:-8} --llm $LLM" >/dev/null
echo "$NODE: chit-chat render started on GPUs $(echo $G | tr ' ' ','), whisper ${ASR:+GPU}${ASR:-CPU}"
