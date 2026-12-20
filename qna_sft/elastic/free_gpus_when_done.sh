#!/bin/bash
# Frees the borrowed GPUs when the text run is finished: removes my gpt-oss containers (dhruv.patil-gptoss-*) on every node in gptoss_nodes.txt.
# "Finished" = no text-pipeline worker of mine has run for 10 min, and every general_reasoning train worker log ends with PIPELINE_DONE.
# If the workers died without finishing, it waits 6 h (time to resume them) and then frees the GPUs anyway.
#   nohup setsid bash free_gpus_when_done.sh >> logs/free_gpus.log 2>&1 < /dev/null &      (DRY=1: only print what it would remove)
OUT=/nvme/dhruv.patil_text_data/sft_text_full; NODES=${NODES:-$OUT/gptoss_nodes.txt}; L=$OUT/logs
running() { pgrep -u "$(id -u)" -f "sft_qna_pipeline.py .*--no-audio" >/dev/null; }
finished() { ls $L/17B-general_reasoning-long_train.p*of*.log >/dev/null 2>&1 || return 1; for f in $L/17B-general_reasoning-long_train.p*of*.log; do tail -n 3 "$f" | grep -q PIPELINE_DONE || return 1; done; }
free_all() {
  for h in $(cat "$NODES"); do
    echo "$(date -u +%FT%TZ) $h: removing $(ssh -o BatchMode=yes -o ConnectTimeout=20 $h 'docker ps -a --filter label=owner=dhruv.patil --filter name=dhruv.patil-gptoss- --format "{{.Names}}" | tr "\n" " "' 2>/dev/null)"
    [ -n "$DRY" ] && continue
    ssh -o BatchMode=yes -o ConnectTimeout=20 $h 'ids=$(docker ps -aq --filter label=owner=dhruv.patil --filter name=dhruv.patil-gptoss-); [ -n "$ids" ] && docker rm -f $ids >/dev/null; nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr "\n" ";"' 2>&1 | grep -vi warning; echo
  done
}
echo "$(date -u +%FT%TZ) watcher started (pid $$, DRY=${DRY:-0}, nodes: $(tr '\n' ' ' < $NODES))"
[ -n "$DRY" ] && { free_all; exit 0; }
idle=0
while true; do
  if running; then idle=0; else idle=$((idle + 1)); fi
  if [ $idle -ge 2 ]; then
    if finished; then echo "$(date -u +%FT%TZ) run finished"; free_all; echo "done"; exit 0; fi
    if [ $idle -ge 72 ]; then echo "$(date -u +%FT%TZ) workers stopped without PIPELINE_DONE for 6 h: freeing GPUs anyway"; free_all; exit 0; fi
  fi
  sleep 300
done
