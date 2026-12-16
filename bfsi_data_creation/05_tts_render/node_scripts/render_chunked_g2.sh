#!/bin/bash
# usage: render_chunked_g2.sh <srcdir> <outname> <s3prefix> [skipdir]   (SIES+Spont pools; chunk ids n####_<AC>)
SRC=$1; NAME=$2; S3P=$3; SKIP=${4:-}; CS=100; PAR=8
export I=/fsx/speech_data/team_folders/dhruv.patil/insurance_gen
export LOG=/nvme/dhruv_gen/logs/render_gender2_$(hostname -s).log
export URLS=$(for p in 8191 8192 8193 8194 8195 8196 8197 8198; do printf "http://127.0.0.1:$p,"; done | sed 's/,$//')
CD=/nvme/dhruv_gen/chunks/$NAME; rm -rf $CD; mkdir -p $CD
echo "[$(date -u +%H:%M:%S)] $NAME: $(python3 -I /nvme/dhruv_gen/gender_prep2.py $SRC $CD $CS $SKIP)" >> $LOG
ls -d $CD/n* | xargs -P $PAR -I{} bash /nvme/dhruv_gen/chunk_worker_g2.sh {} $NAME $S3P
echo "[$(date -u +%H:%M:%S)] $NAME: ALL CHUNKS DONE" >> $LOG
