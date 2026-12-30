#!/bin/bash
# sync_fsx.sh: hourly backup of judge-approved dialogues + scenario files from node-9 NVMe to fsx (written as root via docker, per team rule).
# Dest: /fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/{dialogues_pass/<domain>/,scenarios/}
# A dialogue that later loses its pass (re-judged/re-marked) is removed from the backup on the next full pass.
H=/nvme/dhruv.patil_text_data/multidomain_night
D=/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data
L=$H/sync_lists; mkdir -p $L
while true; do
  t0=$(date +%s)
  python3 - <<'EOF'
import json, glob, os
H = "/nvme/dhruv.patil_text_data/multidomain_night"; L = H + "/sync_lists"
P = []
for f in glob.glob(H + "/out_judged/*/dom1_*.json"):
    try:
        if json.load(open(f)).get("status") == "pass": P.append(os.path.relpath(f, H + "/out_judged"))
    except Exception: pass
open(L + "/pass.txt", "w").write("\n".join(sorted(P)) + "\n")
EOF
  n=$(wc -l < $L/pass.txt)
  (cd $H/out_judged && tar -cf - -T $L/pass.txt) | docker run --rm -i --label owner=dhruv.patil -v /fsx:/fsx --entrypoint bash vllm/vllm-openai:latest -c "mkdir -p $D/dialogues_pass && cd $D/dialogues_pass && tar --no-same-owner -xf - && ls -d */ | wc -l > /dev/null"
  (cd $H && tar -cf - scenarios) | docker run --rm -i --label owner=dhruv.patil -v /fsx:/fsx --entrypoint bash vllm/vllm-openai:latest -c "mkdir -p $D && cd $D && tar --no-same-owner -xf -"
  # drop backups of dialogues that are no longer passes
  docker run --rm -i --label owner=dhruv.patil -v /fsx:/fsx -v $L:/l:ro --entrypoint python3 vllm/vllm-openai:latest - <<EOF
import os, glob
D = "$D/dialogues_pass"; keep = set(open("/l/pass.txt").read().split())
gone = [f for f in glob.glob(D + "/*/dom1_*.json") if os.path.relpath(f, D) not in keep]
for f in gone: os.remove(f)
print("removed", len(gone))
EOF
  echo "$(date '+%d %b %H:%M') synced $n approved dialogues + scenarios in $(( $(date +%s) - t0 ))s"
  sleep 3600
done
