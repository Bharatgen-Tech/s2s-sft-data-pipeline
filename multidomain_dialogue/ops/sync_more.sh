#!/bin/bash
# User 30 Dec: "I hope we are syncing the output dialogues to fsx somewhere". Hourly copy of SODA + Hinglish shards, and the final multi-domain set
# (expressive rewrite, packed one jsonl.gz per domain, only talks in export/keep.txt) to fsx sft-data, written as root via docker.
H=/nvme/dhruv.patil_text_data/multidomain_night; F=/fsx/speech_data/team_folders/dhruv.patil/sft-data
while true; do t0=$(date +%s)
  for x in soda_conv hinglish_conv; do
    docker run --rm --label owner=dhruv.patil --name dhruv.patil-sync-$x -v /fsx:/fsx -v /nvme/dhruv.patil_text_data/$x/out:/src:ro --entrypoint bash vllm/vllm-openai:latest -c "mkdir -p $F/${x}_data/out && cp -u /src/*.jsonl $F/${x}_data/out/"
  done
  if [ ! -f $H/sync_lists/md_final.done ] || [ $H/export/keep.txt -nt $H/sync_lists/md_final.done ]; then
    mkdir -p $H/sync_lists/md_final && python3 - <<'PY'
import json,gzip,os,collections
H="/nvme/dhruv.patil_text_data/multidomain_night/"; K=[l.split("/out_judged/")[1].strip() for l in open(H+"export/keep.txt") if l.strip()]
by=collections.defaultdict(list)
for k in K: by[k.split("/")[0]].append(k)
n=0
for d,ks in by.items():
    with gzip.open(H+f"sync_lists/md_final/{d}.jsonl.gz","wt") as f:
        for k in ks:
            p=H+"out_express/"+k; p=p if os.path.exists(p) else H+"out_judged/"+k
            r=json.load(open(p)); r["rewritten"]=p.startswith(H+"out_express/"); f.write(json.dumps(r,ensure_ascii=False)+"\n"); n+=1
print("packed",n)
PY
    docker run --rm --label owner=dhruv.patil --name dhruv.patil-sync-md -v /fsx:/fsx -v $H/sync_lists/md_final:/src:ro -v $H/export:/ex:ro --entrypoint bash vllm/vllm-openai:latest -c "mkdir -p $F/multidomain_dialogue_data/final && cp /src/*.jsonl.gz $F/multidomain_dialogue_data/final/ && cp /ex/keep.txt /ex/dropped.jsonl $F/multidomain_dialogue_data/final/ 2>/dev/null; true" && touch $H/sync_lists/md_final.done
  fi
  echo "$(date '+%d %b %H:%M') synced soda $(cat /nvme/dhruv.patil_text_data/soda_conv/out/*.jsonl | wc -l) rows, hinglish, multi-domain final in $(( $(date +%s)-t0 ))s"
  sleep 3600; done
