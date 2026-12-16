#!/usr/bin/env bash
# Per-node pipeline: wait for THIS node's dialogue generation to finish, then
# swap gpt-oss out for Fish Audio Drama-3, render this node's parts, and sync
# each one to S3.
#
#   PARTS="10k 30k 50k" ROOT=/opt/dlami/nvme/dhruv_gen nohup ./after_gen_render.sh &
#
# Steps per node:
#   1. wait until run_all_parts.sh is gone AND every listed part has 24/24 shard reports
#   2. docker rm -f the gpt-oss servers (frees all 8 GPUs)
#   3. run_node.sh serve        -> one Drama-3 server per GPU (ports 8020+)
#   4. for each part: dialogues_to_audio.py <part dir> -> $ROOT/out/<part>
#        (renderer skips _judge/_review/_failed and report* by itself)
#   5. aws s3 sync $ROOT/out/<part>  $S3DEST/<part>/
#        audio goes to LOCAL NVMe first, never /fsx (94% full, quota exhausted)
#   6. marker file so a re-run resumes instead of redoing work
set -uo pipefail
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues
I=/fsx/speech_data/team_folders/dhruv.patil/insurance_gen
OUTROOT="$D/pilot/full110k"
S3DEST="${S3DEST:-s3://bg-speech-data/admin/SFT-data/BFSI_final}"
ROOT="${ROOT:-/nvme/dhruv_gen}"
PARTS="${PARTS:?set PARTS, e.g. PARTS=\"10k 30k\"}"
SHARDS_EXPECTED="${SHARDS_EXPECTED:-24}"
HOST=$(hostname -s)
LOG="${LOG:-/tmp/after_gen_$HOST.log}"
say() { echo "[$(date -u '+%H:%M:%S') $HOST] $*" | tee -a "$LOG"; }

say "waiting for generation to finish: parts [$PARTS]"
while true; do
  running=$(ps -eo cmd= | grep -c "run_all[_]parts.sh" || true)
  done_all=1
  for p in $PARTS; do
    n=$(ls "$OUTROOT/$p"/report_shard*.json 2>/dev/null | wc -l)
    [ "$n" -ge "$SHARDS_EXPECTED" ] || done_all=0
  done
  [ "$running" -eq 0 ] && [ "$done_all" -eq 1 ] && break
  sleep 120
done
say "generation complete"

say "removing gpt-oss servers to free the GPUs"
docker ps -aq --filter "name=gptoss" | xargs -r docker rm -f >/dev/null 2>&1
sleep 10
say "GPU memory now: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | awk '{s+=$1} END{print s+0}') MiB total"

say "starting Drama-3 servers (run_node.sh serve)"
ROOT="$ROOT" IMAGE="${IMAGE:-pytorch/pytorch:latest}" bash "$I/run_node.sh" serve >> "$LOG" 2>&1 \
  || { say "ERROR: run_node.sh serve failed - see $LOG"; exit 1; }
say "Drama-3 serving"

for p in $PARTS; do
  MARK="$ROOT/out/.$p.uploaded"
  [ -f "$MARK" ] && { say "$p already uploaded, skipping"; continue; }
  say "--- rendering $p"
  mkdir -p "$ROOT/out/$p"
  ROOT="$ROOT" "$ROOT/venv/bin/python" -u "$I/dialogues_to_audio.py" \
      "$OUTROOT/$p" "$ROOT/out/$p" --servers auto --workers "${WORKERS:-64}" >> "$LOG" 2>&1
  rc=$?
  n=$(find "$ROOT/out/$p" -name 'dialogue.wav' 2>/dev/null | wc -l)
  say "$p rendered: $n wavs (exit $rc)"
  [ "$n" -gt 0 ] || { say "WARNING: $p produced no audio, not uploading"; continue; }
  say "--- syncing $p to $S3DEST/$p/"
  aws s3 sync "$ROOT/out/$p" "$S3DEST/$p/" --only-show-errors >> "$LOG" 2>&1 \
    && { touch "$MARK"; say "$p uploaded ($n wavs)"; } \
    || say "ERROR: s3 sync failed for $p"
done
say "ALL PARTS RENDERED AND UPLOADED"
