#!/bin/bash
# start_gptoss_node.sh <node ip>  (run from the orchestrator machine, 24 Dec 2026)
# Turns a render node into a gpt-oss node: stops OUR Drama 3 / Whisper / render containers there, then starts one
# gpt-oss-120b server per GPU (dhruv.patil-gptoss-<g>, port 8100+g) and waits until they answer.
H=$1; O="-o ConnectTimeout=15 -o BatchMode=yes"
ssh $O $H 'for c in $(docker ps -aq --filter label=owner=dhruv.patil --filter name=dhruv-d3-) $(docker ps -aq --filter name=^dhruv.patil-whisper$) $(docker ps -aq --filter name=^dhruv.patil-bfsi-render$) $(docker ps -aq --filter name=^dhruv.patil-cc-render$) $(docker ps -aq --filter name=^dhruv.patil-c40k-render$) $(docker ps -aq --filter name=^dhruv.patil-asr$); do docker update --restart=no $c >/dev/null 2>&1; docker stop -t 20 $c >/dev/null 2>&1; done
IMGS=$(docker images --format "{{.Repository}}:{{.Tag}}"); IMG=""
for t in v0.31.0 latest nightly; do echo "$IMGS" | grep -qx "vllm/vllm-openai:$t" && { IMG=vllm/vllm-openai:$t; break; }; done
[ -z "$IMG" ] && { echo "no vllm image"; exit 1; }
sleep 5
for g in 0 1 2 3 4 5 6 7; do
  docker rm -f dhruv.patil-gptoss-$g >/dev/null 2>&1
  docker run -d --gpus "\"device=$g\"" --name dhruv.patil-gptoss-$g --label owner=dhruv.patil --restart unless-stopped --ipc=host -p $((8100+g)):8000 \
    -e HF_HUB_OFFLINE=1 -e HF_HOME=/hf -v /fsx/opensource-models:/hf:ro $IMG --model openai/gpt-oss-120b --max-model-len 24576 \
    --gpu-memory-utilization 0.92 --max-num-seqs 256 >/dev/null
done; echo "image $IMG"'
for i in $(seq 1 60); do
  up=$(ssh $O $H 'n=0; for g in 0 1 2 3 4 5 6 7; do curl -s -m 2 localhost:$((8100+g))/v1/models | grep -q gpt-oss && n=$((n+1)); done; echo $n')
  [ "$up" = 8 ] && break; sleep 15
done
echo "$H gpt-oss up: $up/8"
