#!/usr/bin/env bash
# End-to-end spoken SFT generation: seed -> text (gpt-oss) -> audio (Fish Drama-3) -> package (+QC).
#
#   RUN=/nvme/dhruv.patil_sft/runs/pilot \
#   PLAN="T1_service:200 T2_knowledge:50 T3_qa:50 T4_style:30 T5_robust:30 T6_math:20 T7_safety:10 T8_identity:10" \
#   DOMAINS=telecom,banking,ecommerce  bash run_pipeline.sh
#
# Env (defaults):
#   STAGES=seed,text,audio,package     run a subset, e.g. STAGES=text,audio,package to resume
#   LLM_URL=http://127.0.0.1:8000/v1   LLM_MODEL=openai/gpt-oss-120b   LLM_WORKERS=32
#   FISH=http://127.0.0.1:8020,http://127.0.0.1:8023   RENDER_WORKERS=16
#   PERSONAS=/nvme/dhruv.patil_sft/personas/pool_en_IN.jsonl   SEED=0
# Every stage is resumable: finished samples are skipped. Uploading is a separate step (upload.sh).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
RUN=${RUN:?set RUN (an nvme folder)}
PLAN=${PLAN:?set PLAN, e.g. "T1_service:200 T2_knowledge:50"}
DOMAINS=${DOMAINS:-all}
STAGES=${STAGES:-seed,text,audio,package}
LLM_URL=${LLM_URL:-http://127.0.0.1:8000/v1}; LLM_MODEL=${LLM_MODEL:-openai/gpt-oss-120b}; LLM_WORKERS=${LLM_WORKERS:-32}
FISH=${FISH:-http://127.0.0.1:8020,http://127.0.0.1:8023}; RENDER_WORKERS=${RENDER_WORKERS:-16}
PERSONAS=${PERSONAS:-/nvme/dhruv.patil_sft/personas/pool_en_IN.jsonl}; SEED=${SEED:-0}
mkdir -p "$RUN/logs"; cd "$HERE"
log() { echo "$(date -u +%FT%TZ) $*" | tee -a "$RUN/logs/pipeline.log"; }
has() { [[ ",$STAGES," == *",$1,"* ]]; }

if has seed; then
  for item in $PLAN; do
    t=${item%%:*}; n=${item##*:}
    [ -s "$RUN/seeds/$t.jsonl" ] && { log "seeds for $t exist, keeping them"; continue; }
    python3 -m sft.seed --track "$t" --n "$n" --domains "$DOMAINS" --personas "$PERSONAS" --seed "$SEED" --out "$RUN/seeds/$t.jsonl" | tee -a "$RUN/logs/pipeline.log"
  done
fi
if has text; then
  for item in $PLAN; do
    t=${item%%:*}
    log "text: $t"
    python3 -m sft.generate --seeds "$RUN/seeds/$t.jsonl" --out "$RUN/text" --url "$LLM_URL" --model "$LLM_MODEL" --workers "$LLM_WORKERS" 2>&1 | tee -a "$RUN/logs/text_$t.log" | tail -2
  done
fi
if has audio; then
  log "audio: grouping by gender"; python3 -m sft.group_for_render --run "$RUN" | tee -a "$RUN/logs/pipeline.log"
  RUN="$RUN" FISH="$FISH" WORKERS="$RENDER_WORKERS" bash render/render.sh
fi
if has package; then
  log "package + QC"; python3 -m sft.package --run "$RUN" | tee -a "$RUN/logs/pipeline.log"
fi
log "done: $RUN/final"
