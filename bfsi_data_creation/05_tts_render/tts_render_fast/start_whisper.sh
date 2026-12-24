#!/bin/bash
# 24 Dec 2026: one whisper_server.py per GPU (ports BASE+1 .. BASE+N), behind lb.py on BASE, so the clients' WHISPER_URL stays http://127.0.0.1:BASE.
# One process per GPU: a single process tops out near 9 takes/s (its audio preparation is Python on the CPU).
set -u
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-4} MKL_NUM_THREADS=${OMP_NUM_THREADS:-4}   # one process per core otherwise (57 cores seen)
D=$(dirname "$0"); BASE=${BASE:-8090}; GPUS=${GPUS:-0,1,2,3,4,5,6,7}; PER=${PER:-2}; PY=${PY:-/nvme/dhruv_gen/fw_venv/bin/python}
B=/tmp/whisper_backends.txt; : > $B; i=0
for g in ${GPUS//,/ }; do i=$((i+1)); p=$((BASE+i)); echo "127.0.0.1:$p" >> $B
  $PY $D/whisper_server.py $p $g $PER > /tmp/whisper_$p.log 2>&1 &
done
exec python3 $D/lb.py $BASE $B
