#!/bin/bash
# Timed pilot: N dialogues of one scenarios_100k part through a vLLM server, via the
# MiMo-patched wrapper, so MiMo can be compared with gpt-oss on dialogues/min.
#
# Documented gpt-oss baseline (run_dialogues_100k.sbatch, 4 Dec 2026):
#   50 dialogues per copy in ~3 min, 4 copies per node  ->  ~66 dialogues/min
#
# Runs inside a throwaway container because (a) Priti's tree is not mounted in
# dhruv_container, and (b) files created as root are not subject to the uid-2015
# /fsx quota, which is currently exhausted.
#
#   ./run_pilot.sh                       # MiMo on :8812, 50 dialogues, thinking off
#   N=200 WORKERS=8 ./run_pilot.sh       # longer run
#   MIMO_THINKING=on ./run_pilot.sh      # thinking on, schema dropped
set -uo pipefail

B=/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues

PART="${PART:-20k}"
N="${N:-50}"
PORT="${PORT:-8812}"
MODEL="${MODEL:-/root/.cache/huggingface/local/mimo-v26-pro}"
LABEL="${LABEL:-mimo}"
WORKERS="${WORKERS:-4}"        # server reports max concurrency 3.06x; >4 only queues
MAX_TOKENS="${MAX_TOKENS:-6000}"
PLANS="${PLANS:-}"   # empty = all patterns (linguist 10 Dec: logic corrected for all)
THINK="${MIMO_THINKING:-off}"
IMAGE="${IMAGE:-pytorch/pytorch:latest}"
OUT="$D/pilot/$LABEL/$PART"

echo "=== pilot: $LABEL | part $PART | N=$N | port $PORT | workers $WORKERS | thinking $THINK ==="
curl -sf --max-time 5 "http://localhost:$PORT/health" >/dev/null \
  || { echo "ERROR: no healthy server on port $PORT"; exit 1; }

START=$SECONDS
docker run --rm --network host \
    -v "$B:$B:ro" -v "$D:$D" -w "$B/prompt_gen_v2" \
    -e MIMO_THINKING="$THINK" \
    "$IMAGE" bash -c "
mkdir -p '$OUT'
python3 '$D/generate_dialogues_mimo.py' \
    --backend api --base-url 'http://localhost:$PORT/v1' --model '$MODEL' \
    --split --workers $WORKERS --batch-size $N --max-tokens $MAX_TOKENS --limit $N $PLANSARG \
    --scripts '$B/scenarios_100k/$PART' --out '$OUT' 2>&1 | tee -a '$OUT/run.log'
"
ELAPSED=$((SECONDS - START))

DONE=$(find "$OUT" -name '*.json' 2>/dev/null | wc -l)
ERRS=$(grep -c "ERROR:" "$OUT/run.log" 2>/dev/null || echo 0)
echo
echo "=== $LABEL result ==="
echo "elapsed        : ${ELAPSED}s"
echo "dialogues made : $DONE"
echo "error lines    : $ERRS"
if [ "$ELAPSED" -gt 0 ] && [ "$DONE" -gt 0 ]; then
  echo "rate           : $(python3 -c "print(f'{$DONE*60/$ELAPSED:.1f}')") dialogues/min  (gpt-oss baseline ~66)"
  echo "est. for 10014 : $(python3 -c "print(f'{10014*$ELAPSED/$DONE/3600:.1f}')") h  (gpt-oss ~2.5 h)"
fi
echo "output         : $OUT"
