#!/usr/bin/env bash
# Stage 3b: render <run>/render_in/{FF,FM,MF,MM} with Fish Drama-3, gender-matched voice pools.
# Runs the existing insurance_gen renderer inside the dhruv.patil-sft-render image (host network); output stays on nvme.
#   RUN=/nvme/dhruv.patil_sft/runs/pilot FISH=http://127.0.0.1:8020,http://127.0.0.1:8023 bash render/render.sh
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
RUN=${RUN:?set RUN}
FISH=${FISH:-http://127.0.0.1:8020,http://127.0.0.1:8023}
WORKERS=${WORKERS:-16}
IMG=${IMG:-dhruv.patil-sft-render:latest}
INS=${INS:-/fsx/speech_data/team_folders/dhruv.patil/insurance_gen}
source "$HERE/configs/voice_pools.env"
OK=""
for u in ${FISH//,/ }; do
  if [ "$(curl -s -m5 -o /dev/null -w '%{http_code}' "$u/health")" = 200 ]; then OK="$OK${OK:+,}$u"; else echo "WARNING: Fish server $u is unhealthy, skipping it"; fi
done
[ -n "$OK" ] || { echo "no healthy Fish server in $FISH"; exit 1; }
FISH=$OK; echo "using Fish servers: $FISH"
docker image inspect "$IMG" >/dev/null 2>&1 || docker build -q -t "$IMG" "$HERE/render"
mkdir -p "$RUN/audio" "$RUN/logs"
for G in FF FM MF MM; do
  [ -d "$RUN/render_in/$G" ] || continue
  n=$(ls "$RUN/render_in/$G" | wc -l); [ "$n" -gt 0 ] || continue
  if [ "${G:0:1}" = F ]; then AP=$AGENT_F; else AP=$AGENT_M; fi
  if [ "${G:1:1}" = F ]; then CP=$CUST_F; else CP=$CUST_M; fi
  echo "$(date -u +%FT%TZ) render group $G ($n dialogues)"
  docker run --rm --network host --user "$(id -u):$(id -g)" -e HOME=/tmp --label owner=dhruv.patil --name "dhruv.patil-sft-render-$G-$$" \
    -v /fsx:/fsx -v /nvme:/nvme -e QC_LOG="$RUN/logs/tts_qc.log" "$IMG" \
    python -I "$INS/dialogues_to_audio.py" "$RUN/render_in/$G" "$RUN/audio" \
      --servers "url:$FISH" --python /usr/local/bin/python --workers "$WORKERS" \
      --agent-voice "$AP" --customer-voice "$CP" --work "$RUN/audio/_work_$G" 2>&1 | tee -a "$RUN/logs/render.log" | grep -E "DONE|failed|error|Error|rendering" || true
done
echo "$(date -u +%FT%TZ) render finished"
