#!/bin/bash
# Render -> encode -> shard -> upload, all through /dev/shm (RAM disk), no NVMe round trip, no fetch back from S3.
# Usage: render_encode.sh SET SCRIPTS_DIR ROOT [BUCKET_SIZE] [LANG]
#   SCRIPTS_DIR holds <k>.json render scripts and src/<k>.json timing files (from prep.py).
#   ROOT = s3://bg-speech-data/e2e-shards/duplex-dataset/<SET> once the prefix is confirmed; a local dir for a dry run.
# Per bucket (default 2,000 talks, ~50 h): render each talk into /dev/shm/dhruv.patil/<SET>/<bucket>/<k>/ (dialogue_stereo.wav,
# timeline.json with clean text + direction/energy/timestamps, script.json) -> Hansika's shard_publish.duplex run with
# source = that shm dir (read in place), work/state dirs in shm -> FLAC + Mimi tokens + manifests + turns + index to ROOT
# -> done marker -> delete the bucket's audio from shm. Rerun = resume: done buckets are skipped, rendered talks are not re-rendered.
set -u; SET=$1; SC=$2; ROOT=$3; B=${4:-2000}; LANG=${5:-en}
H=/nvme/dhruv.patil_text_data/multidomain_night; SHM=/dev/shm/dhruv.patil/$SET; mkdir -p $SHM/done
REG=${REG:-/fsx/speech_data/team_folders/dhruv.patil/sft-data/voices_v2/voice_registry_v4.jsonl}   # 31 Dec: v4 = 536 lively voices (best of 3 clips per speaker), never the old pool; RENDER=${RENDER:-$H/code/render_x5.py}
HP=/fsx/speech_data/team_folders/hansika-intern; DEP=/opt/dlami/nvme/hansika-shard-deps; FF=$(ls $DEP/imageio_ffmpeg/binaries/ffmpeg-* | head -1)
# 31 Dec: EVAL_500h is held out. Drop every talk whose script name or "id" is in heldout_ids.txt (all sets, all future renders).
HELD=${HELD:-/fsx/speech_data/team_folders/dhruv.patil/sft-data/eval500/heldout_ids.txt}
ls $SC/*.json | sort | python3 -c "
import sys,json,os
H={l.rstrip('\n').split('\t')[-1] for l in open('$HELD')}; n=0
for f in sys.stdin.read().split():
    k=os.path.basename(f)[:-5]
    try: i=json.load(open(f)).get('id')
    except Exception: i=None
    if k in H or i in H: n+=1; continue
    print(f)
print('held-out eval talks dropped:',n,file=sys.stderr)" > $SHM/all.txt; N=$(wc -l < $SHM/all.txt); NB=$(( (N+B-1)/B ))
for b in $(seq 0 $((NB-1))); do bt=$(printf "b%04d" $b); [ -f $SHM/done/$bt ] && continue
  S=$SHM/$bt/src; mkdir -p $S
  sed -n "$((b*B+1)),$(((b+1)*B))p" $SHM/all.txt | xargs -P ${RENDER_PAR:-4} -I{} bash -c 'k=$(basename {} .json); [ -f '$S'/$k/timeline.json ] && exit 0
    docker run --rm --label owner=dhruv.patil --name dhruv.patil-re-$k --network host --user $(id -u):$(id -g) -e HOME=/tmp -e NUMBA_CACHE_DIR=/tmp \
      -e ACC="${ACC:-}" -e NR_PROP="${NR_PROP:-0.9}" -v /fsx:/fsx:ro -v '$SC':/sc:ro -v '$S':/out -v $(dirname '$RENDER'):/code:ro dhruv.patil-bsd:1 \
      bash -c "python3 /code/$(basename '$RENDER') /sc/$k.json /sc/src/$k.json '$REG' /out/$k > /out/$k.log 2>&1 && rm -f /out/$k.log && cp /sc/$k.json /out/$k/script.json && rm -f /out/$k/dialogue_mono.wav"'
  cat > $SHM/$bt/spec.json <<J
{"name": "${SET}_$bt", "source": "$S", "root": "$ROOT", "audio_name": "dialogue_stereo.wav", "session": "dir", "language": "$LANG", "split": "train",
 "transcript": {"file": "timeline.json", "list_key": "timeline", "fields": {"speaker": "speaker", "start": "start", "end": "end", "text": "text"},
   "extra_fields": ["kind", "interrupt", "direction", "energy"], "speaker_order_fields": ["channels.left", "channels.right"]},
 "speaker_fields": {"persona_gender": "speakers.{speaker}.gender", "persona_voice": "speakers.{speaker}.voice", "persona_accent": "speakers.{speaker}.accent"},
 "min_shard_seconds": 3600, "batch_rows": 500, "min_free_gpu_mib": ${MIN_FREE:-16000}, "max_duration": 900,
 "state_dir": "$SHM/$bt/state", "work_dir": "$SHM/$bt/work"}
J
  ( cd $HP && env PYTHONPATH=$DEP PATH=$DEP/bin:$PATH SHARD_FFMPEG=$FF NO_TORCH_COMPILE=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
      python3 -B -u -m shard_publish.duplex run $SHM/$bt/spec.json --logdir $SHM/$bt/logs ${ALLOW:-} ) >> $SHM/$bt/run.log 2>&1
  if tail -3 $SHM/$bt/run.log | grep -q "ALL DONE"; then touch $SHM/done/$bt; rm -rf $S $SHM/$bt/work; echo "$(date '+%d %b %H:%M') $SET $bt done: $(grep TOTALS $SHM/$bt/run.log | tail -1)"
  else echo "$(date '+%d %b %H:%M') $SET $bt FAILED, see $SHM/$bt/run.log"; fi
done
