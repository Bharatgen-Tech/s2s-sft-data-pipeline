#!/bin/bash
# inside the whisper container: one asr_server.py per GPU on 8191-8198, lb.py on 8190 (ASR_URL=http://127.0.0.1:8190)
D=$(dirname "$0"); PY=${PY:-/nvme/dhruv_gen/fw_venv/bin/python}; export OMP_NUM_THREADS=2
B=/tmp/asr_backends.txt; : > $B
for g in ${GPUS//,/ }; do p=$((8191+g)); echo "127.0.0.1:$p" >> $B; $PY $D/asr_server.py $p $g ${PER:-4} > /tmp/asr_$p.log 2>&1 & done
exec python3 /fsx/speech_data/team_folders/dhruv.patil/BFSI_v3/scripts/tts_render_fast/lb.py 8190 $B
