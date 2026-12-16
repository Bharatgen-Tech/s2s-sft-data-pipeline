#!/bin/bash
# usage: chunk_worker_g.sh <chunkdir> <outname> <s3prefix>   chunk dir name: cNNNN_<agentGender><customerGender>
CH=$1; NAME=$2; S3P=$3; c=$(basename $CH); G=${c##*_}; A=${G:0:1}; C=${G:1:1}
source /nvme/dhruv_gen/pools_gender2.env
AG=$(eval echo \$AGENT_$A); CU=$(eval echo \$CUST_$C)
O=/nvme/dhruv_gen/out/$NAME/$c; mkdir -p $O
say(){ echo "[$(date -u +%H:%M:%S)] $*" >> $LOG; }
python3 -I $I/dialogues_to_audio.py $CH $O --servers "url:$URLS" --python /nvme/dhruv_gen/venv/bin/python \
   --agent-voice "$AG" --customer-voice "$CU" --workers 16 > $O.log 2>&1
n=$(find $O -name dialogue.wav | wc -l)
chk=$(python3 -I - $O/manifest.csv $A $C <<'PY'
import csv,json,sys
reg={}
for l in open("/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl"):
    r=json.loads(l); reg[r["voice_id"]]=r["gender"]
bad=0;tot=0
for r in csv.DictReader(open(sys.argv[1])):
    tot+=1
    if reg[r["voice_turn0"]][0].upper()!=sys.argv[2] or reg[r["voice_turn1"]][0].upper()!=sys.argv[3] or r["voice_turn0"]==r["voice_turn1"]: bad+=1
print(f"gender_check bad={bad}/{tot}")
PY
)
say "$NAME/$c rendered: $n wavs; $chk"
[ "$n" -gt 0 ] || exit 0
aws s3 sync $O $S3P/ --only-show-errors --exclude "_work/*" --exclude "manifest.csv" --exclude "failed.txt" >> $LOG 2>&1 \
  && { aws s3 cp $O/manifest.csv $S3P/_manifests_fix/$c.csv --only-show-errors >> $LOG 2>&1; touch $O/.uploaded; say "$NAME/$c uploaded ($n)"; } \
  || say "ERROR s3 sync $NAME/$c"
