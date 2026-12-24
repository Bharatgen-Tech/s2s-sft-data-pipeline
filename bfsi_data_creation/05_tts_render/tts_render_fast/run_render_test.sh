#!/bin/bash
# Render test (24 Dec 2026): run_render_test.sh <version name> <folder with dialogues_to_audio.py>
# Renders every call in $T/jobs.tsv at once (one dialogues_to_audio.py per call, pinned to its server), then prints
# wall time, audio hours and audio hours per wall hour. Runs inside the pytorch image with the Drama 3 venv.
set -u
VER=$1; CODE=$2; T=${T:-/nvme/dhruv_gen/bfsi_render_test}; O=$T/$VER; PY=/nvme/dhruv_gen/venv/bin/python; JOBS=${JOBS:-$T/jobs.tsv}
mkdir -p $O/logs
cd $CODE
t0=$(date +%s)
while IFS=$'\t' read -r name av cv url; do
  $PY dialogues_to_audio.py $T/input/$name $O/audio --work $O/_work/$name --personas $T/personas.json --workers ${WORKERS:-16} \
     --agent-voice $av --customer-voice $cv --servers url:$url --python $PY > $O/logs/$name.txt 2>&1 || echo "$name failed" &
done < $JOBS
wait
t1=$(date +%s)
$PY - "$O" $((t1 - t0)) <<'EOF'
import glob, sys, soundfile as sf
o, wall = sys.argv[1], int(sys.argv[2])
w = [p for p in glob.glob(o + "/audio*/**/dialogue.wav", recursive=True)]
sec = sum(sf.info(p).duration for p in w)
print(f"{o}: {len(w)} calls rendered, audio {sec/3600:.2f} h (avg {sec/max(1,len(w))/60:.1f} min/call), wall {wall} s, "
      f"{sec/3600/(wall/3600):.0f} audio h per wall h")
EOF
