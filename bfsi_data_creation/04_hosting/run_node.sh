#!/usr/bin/env bash
# Multi-GPU Drama 3 renderer for a p5 (8x H100) node, run INSIDE CONTAINERS (one per GPU, named dhruv-d3-<gpu>). Resumable.
#   bash run_node.sh check                 read-only: docker/GPU runtime, image present?, where Docker stores data and how much space is left
#   bash run_node.sh setup                 one-time: environment + 39 GB model into $ROOT (local NVMe) via a throw-away container   (~15-25 min)
#   bash run_node.sh serve                 one container per FREE GPU (<2 GB used) running a Drama 3 server; waits until ready      (~4-6 min)
#   bash run_node.sh bench N               replicate the 6 test dialogues up to N and render them (throughput test)
#   bash run_node.sh render SRC OUT        render all dialogues in SRC (s*.json) into OUT, sharded over the live servers, then re-assemble
#   bash run_node.sh s3gen DATASET SPLIT HOURS [STRIDE]   stream DATASET/SPLIT from S3, render on all live servers, QC, upload to $DEST chunk by chunk (resumable; run under nohup)
#   bash run_node.sh s3all               ALL four datasets (test then train, small -> large), no hour cap, auto-retry on failure; run under nohup. HOURS=<n> caps each dataset/split, GR_HOURS=<n> caps general_reasoning, GR_STRIDE=<n> takes every nth row of it
#   bash run_node.sh status | stop         show containers / remove ONLY containers named dhruv-d3-*
# Image: reuses an image already cached on the node (no new image is built: root disk is small). Env + models live in $ROOT, mounted into the container.
# Outputs go to local NVMe ($ROOT), NOT /fsx (97% full). Sync to S3:  aws s3 sync $ROOT/out s3://<bucket>/<prefix>
set -uo pipefail
ROOT=${ROOT:-/nvme/dhruv_gen}; SHARE=/fsx/speech_data/team_folders/dhruv.patil/insurance_gen
IMAGE=${IMAGE:-pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel}
BASE_PORT=${BASE_PORT:-8020}; WORKERS=${WORKERS:-64}; FREE_MB=${FREE_MB:-2000}; CPUS=${CPUS:-24}
V=$ROOT/venv; L=$ROOT/logs; mkdir -p $L $ROOT/hf $ROOT/out $ROOT/uv_cache $ROOT/uv_python
ME="$(id -u):$(id -g)"
MOUNTS="-v $ROOT:$ROOT -v /fsx:/fsx"
ENVS="-e HF_HOME=$ROOT/hf -e UV_CACHE_DIR=$ROOT/uv_cache -e UV_PYTHON_INSTALL_DIR=$ROOT/uv_python -e PATH=$V/bin:/opt/conda/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin -e VLLM_USE_FLASHINFER_SAMPLER=0"
PRE='apt-get update -qq && apt-get install -y -qq --no-install-recommends libgl1 libglib2.0-0 git ca-certificates >/dev/null'

free_gpus() { nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | awk -F', ' -v m=$FREE_MB '$2<m{print $1}'; }
live() { docker ps --filter "name=dhruv-d3-" --format '{{.Names}}' | sed 's/dhruv-d3-//' | sort -n | while read g; do curl -s -m 3 localhost:$((BASE_PORT+g))/v1/models >/dev/null 2>&1 && echo $g; done; }

check() {
  echo "== docker"; docker version --format 'server {{.Server.Version}}' 2>&1 | head -2; docker info 2>/dev/null | grep -E "Docker Root Dir|Runtimes|Default Runtime|Storage Driver"
  echo "== docker data dir free space:"; df -h "$(docker info -f '{{.DockerRootDir}}' 2>/dev/null)" 2>/dev/null | tail -1
  echo "== image $IMAGE present?"; docker image inspect $IMAGE --format '{{.Id}} {{.Size}} bytes' 2>&1 | head -1
  echo "== GPU runtime test (1 GPU, 1 s):"; docker run --rm --gpus device=0 --pull never $IMAGE nvidia-smi -L 2>&1 | tail -4
  echo "== CDI / nvidia runtime hints:"; ls /etc/cdi /var/run/cdi 2>/dev/null | head -3; which nvidia-container-runtime nvidia-ctk nvidia-container-cli 2>/dev/null
  echo "== free GPUs: $(free_gpus | tr '\n' ' ')"
}

setup() {
  docker image inspect $IMAGE >/dev/null 2>&1 || { echo "image $IMAGE is not cached on this node (set IMAGE=<an image already present>, see 'docker images')"; exit 1; }
  docker run --rm --pull never --ipc=host $MOUNTS $ENVS $IMAGE bash -lc "
    set -e; $PRE
    pip install -q uv
    [ -x $V/bin/python ] || uv venv --python 3.12 $V
    . $V/bin/activate
    $V/bin/python -c \"import vllm\" 2>/dev/null || uv pip install 'vllm==0.33.0' --torch-backend=cu130
    $V/bin/python -c \"import vllm_omni\" 2>/dev/null || uv pip install 'git+https://github.com/vllm-project/vllm-omni.git@v0.33.0rc1'
    $V/bin/python -c \"import scipy, soundfile, pyarrow, pandas\" 2>/dev/null || uv pip install numpy scipy soundfile pyarrow pandas
    ls $ROOT/hf/hub/models--fishaudio--drama-3/snapshots/*/config.json >/dev/null 2>&1 || $V/bin/hf download fishaudio/drama-3
    $V/bin/python -c \"import vllm, vllm_omni; print('import check OK', vllm.__version__)\"
    chown -R $ME $ROOT; echo setup done"
}

fetch() {   # (re)download / verify the model: hf download skips complete files and resumes partial ones
  docker run --rm --pull never $MOUNTS $ENVS $IMAGE bash -lc "$PRE; $V/bin/hf download fishaudio/drama-3 && chown -R $ME $ROOT && echo fetch done"
  S=$(ls -d $ROOT/hf/hub/models--fishaudio--drama-3/snapshots/*/ | head -1)
  echo "shards: $(ls -L $S | grep -c '^model-.*safetensors') of 15 | size: $(du -shL $S | cut -f1) (expect about 39G)"
}

serve() {
  local gpus=$(free_gpus); [ -z "$gpus" ] && { echo "no free GPU"; exit 1; }; echo "free GPUs: $(echo $gpus | tr '\n' ' ')"
  for g in $gpus; do
    docker ps -a --format '{{.Names}}' | grep -qx dhruv-d3-$g && { echo "container dhruv-d3-$g exists (use 'stop' first)"; continue; }
    docker run -d --name dhruv-d3-$g --pull never --gpus "device=$g" --ipc=host --network host --cpus $CPUS --restart no $MOUNTS $ENVS -e HF_HUB_OFFLINE=1 $IMAGE \
      bash -lc "$PRE; exec $V/bin/vllm serve fishaudio/drama-3 --omni --port $((BASE_PORT+g))" >/dev/null
    sleep 20      # stagger start-ups
  done
  echo "waiting for servers (up to 15 min)..."; local want=$(echo $gpus | wc -w)
  for i in $(seq 1 90); do [ "$(live | wc -l)" -ge "$want" ] && break; sleep 10; done
  echo "ready GPUs: $(live | tr '\n' ' ')"; [ "$(live | wc -l)" -lt "$want" ] && echo "WARNING: not all up: docker logs dhruv-d3-<gpu>"
}

render() {
  local SRC=$1 OUT=$2; local gs=($(live)); local N=${#gs[@]}; [ "$N" -eq 0 ] && { echo "no live servers: run 'serve' first"; exit 1; }
  mkdir -p $OUT; echo "rendering $(ls $SRC/s*.json | wc -l) dialogues over $N servers ($WORKERS concurrent requests each)"; local t=$(date +%s)
  for i in "${!gs[@]}"; do
    docker exec dhruv-d3-${gs[$i]} $V/bin/python -I $SHARE/drama3_render.py $SRC $OUT --url http://127.0.0.1:$((BASE_PORT+${gs[$i]})) --shard $i/$N --workers $WORKERS > $L/render_$i.log 2>&1 &
  done; wait
  grep -h "^DONE" $L/render_*.log | tail -$N; echo "render wall time $(( $(date +%s) - t ))s"
  docker exec dhruv-d3-${gs[0]} $V/bin/python -I $SHARE/reassemble.py $OUT ${OUT}_v2 | tail -1
  echo "final audio (stereo, S1 left / S2 right): ${OUT}_v2/sNNN/dialogue.wav"
}

bench() {
  local n=${1:-96}; local S=$ROOT/bench_src; rm -rf $S; mkdir -p $S; local g=$(live | head -1)
  docker exec -i dhruv-d3-$g $V/bin/python -I - <<E
import json, glob
src = [json.load(open(f)) for f in sorted(glob.glob("$SHARE/test_run_v2b_set/s*.json"))]
for k in range($n):
    r = json.loads(json.dumps(src[k % len(src)])); r["id"] = k + 1; json.dump(r, open("$S/s%04d.json" % (k + 1), "w"))
print($n, "dialogues written")
E
  render $S $ROOT/out/bench
}

s3gen() {
  local ds=$1 sp=${2:-train} hrs=${3:-1} stride=${4:-1}; local gs=$(live | tr '\n' ',' | sed 's/,$//'); [ -z "$gs" ] && { echo "no live servers: run 'serve' first"; exit 1; }
  command -v aws >/dev/null || { echo "aws CLI not found on the host"; exit 1; }
  echo "generating $ds/$sp: target $hrs h, stride $stride, servers (GPUs) $gs -> ${DEST:-s3://bg-speech-data/admin/SFT_data/Part1}"
  $V/bin/python -I $SHARE/s3_pipeline.py --dataset $ds --split $sp --hours $hrs --stride $stride --dest ${DEST:-s3://bg-speech-data/admin/SFT_data/Part1} --servers docker:$gs --python $V/bin/python --work $ROOT/work --workers $WORKERS 2>&1 | tee -a $L/s3gen_$ds.log
}
scen() {   # scen <scenario_dir> [dest]   env: LLM_URL LLM_MODEL, LLM_WORKERS, CHUNK, LIMIT, SCEN_WORK (work folder: give each parallel run its own!), DIALOGUES=<dir of ready-made S0x/BFSI-*.json dialogues: no LLM used, only scenarios that have a dialogue are rendered>, LLM_FAST=1 (fast text mode: v2 prompt + low reasoning effort; LLM_EFFORT=medium for better text, slower)
  local sd=${1:?scenario folder}; local dst=${2:-s3://bg-speech-data/admin/SFT-data/Finance}; local gs=$(live | tr '\n' ',' | sed 's/,$//'); [ -z "$gs" ] && { echo "no live servers: run 'serve' first"; exit 1; }
  LLM_URL=${LLM_URL:-http://10.20.144.213:8001/v1}; LLM_MODEL=${LLM_MODEL:-deepseek-ai/DeepSeek-V4-Flash}     # DeepSeek on 10.20.144.213 (Qwen2.5-7B is on :8000 but too weak)
  [ -z "${DIALOGUES:-}" ] && ! curl -s -m 10 $LLM_URL/models | grep -q "\"id\"" && { echo "cannot reach the LLM at $LLM_URL/models from this machine: check the host/port is reachable (curl $LLM_URL/models)"; exit 1; }
  echo "scenarios $sd -> $dst, LLM ${LLM_MODEL} @ ${LLM_URL}, servers (GPUs) $gs"
  $V/bin/python -I $SHARE/scenario_pipeline.py --scen $sd --dest $dst --llm-url $LLM_URL --llm-model $LLM_MODEL --llm-workers ${LLM_WORKERS:-48} --chunk ${CHUNK:-200} --limit ${LIMIT:-0} ${DIALOGUES:+--dialogues $DIALOGUES} --servers docker:$gs --python $V/bin/python --workers $WORKERS --work ${SCEN_WORK:-$ROOT/scen_work} ${LLM_FAST:+--llm-prompt v2 --llm-effort ${LLM_EFFORT:-low} --max-turn-words 110} ${SHARD:+--shard $SHARD} ${LLM_TAGPASS:+--llm-tag-pass} 2>&1 | tee -a $L/scen_$(basename ${dst%/}).log
}
s3all() {
  local want=$(live | wc -l); [ "$want" -eq 0 ] && { echo "no live servers: run 'serve' first"; exit 1; }; echo "s3all: $want live servers, started $(date)"
  for ds in 1b_bgen_1b-long 1b_bgen_reasoning-long 17B-ortho_tasks-long 17B-general_reasoning-long; do for sp in test train; do
    for try in 1 2 3 4 5; do
      [ "$(live | wc -l)" -lt "$want" ] && echo "WARNING: only $(live | wc -l) of $want servers live (see 'status'); continuing with the live ones"
      [ "$(live | wc -l)" -eq 0 ] && { echo "all servers are down: stopping. Fix with 'stop' then 'serve', then re-run s3all (it resumes)"; exit 1; }
      if [ $ds = 17B-general_reasoning-long ]; then s3gen $ds $sp ${GR_HOURS:-${HOURS:-1000000000}} ${GR_STRIDE:-1}; else s3gen $ds $sp ${HOURS:-1000000000} 1; fi; grep -q "FINISHED $ds/$sp" $L/s3gen_$ds.log && break; echo "attempt $try for $ds/$sp did not finish; retrying in 60 s"; sleep 60
    done
  done; done; echo "s3all complete $(date)"
}
status() { nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader; docker ps --filter "name=dhruv-d3-" --format '{{.Names}} {{.Status}}'; echo "serving GPUs: $(live | tr '\n' ' ')"; }
stop() { docker ps -a --filter "name=dhruv-d3-" --format '{{.Names}}' | xargs -r docker rm -f; echo "removed containers named dhruv-d3-* (all other containers untouched)"; }

case ${1:-help} in fetch) fetch;; check) check;; setup) setup;; serve) serve;; render) render "${2:-}" "${3:-}";; s3gen) s3gen "${2:-}" "${3:-}" "${4:-}" "${5:-}";; s3all) s3all;; scen) scen "${2:-}" "${3:-}";; bench) bench "${2:-96}";; status) status;; stop) stop;; *) sed -n 2,11p $0;; esac
