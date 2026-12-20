#!/bin/bash
# Control machine: pull finished dialogues from both nodes in batches and move them to S3 (aws s3 mv deletes the staged copy only after upload).
# Then deletes the node's FLAC (timeline.json + script.json stay as done markers, so nothing is re-rendered). Keeps a list of uploaded ids; stops when both nodes have scripts/DONE and nothing is left.
NODES=${NODES:-"10.20.238.24 10.20.235.133"}; R=${REMOTE_DIR:-/opt/dlami/nvme/dhruv.patil/bsd_full}
L=${LOCAL_DIR:-/nvme/dhruv.patil_domains/bsd_full}; ST=$L/upload_stage; DST=${DST:-s3://bg-speech-data/admin/Daily_conv-Behaviour_SD}
mkdir -p $ST; touch $L/uploaded.txt
while :; do
  tot=0; fin=0
  for N in $NODES; do
    ssh -o BatchMode=yes $N "mkdir -p $R/audio; cd $R/audio && find . -mindepth 3 -maxdepth 3 -name timeline.json | cut -d/ -f2,3" | sort > $L/ready.txt
    comm -23 $L/ready.txt <(sort $L/uploaded.txt) | head -2000 > $L/batch.txt
    n=$(wc -l < $L/batch.txt); tot=$((tot+n))
    if [ $n -gt 0 ]; then
      ssh -o BatchMode=yes $N "cd $R/audio && tar -cf - -T -" < $L/batch.txt | tar -C $ST -xf - \
        && aws s3 mv --recursive --only-show-errors $ST $DST/ && cat $L/batch.txt >> $L/uploaded.txt \
        && echo "$(date +%F_%T) $N uploaded $n, total $(wc -l < $L/uploaded.txt)" \
        && grep -E '^[0-9]{4}/[0-9]+$' $L/batch.txt | ssh -o BatchMode=yes $N "docker run --rm -i -v $R:/w python:3.12-slim sh -c 'cd /w/audio && xargs -I{} rm -f {}/dialogue_stereo.flac'"
    else
      ssh -o BatchMode=yes $N "test -f $R/scripts/DONE" && fin=$((fin+1))
    fi
  done
  n_nodes=$(echo $NODES | wc -w)
  [ $fin = $n_nodes ] && { echo "$(date) all uploaded"; break; }
  [ $tot -eq 0 ] && sleep 600 || { [ $tot -lt 500 ] && sleep 300; }
done
