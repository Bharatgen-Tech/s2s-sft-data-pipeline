#!/bin/bash
# finish the 4-bit switch: node-44 (already loading) + nodes 18 and 31, model pre-downloaded to local disk so each is out only for the reload
H=/nvme/dhruv.patil_text_data/multidomain_night; O="-n -o BatchMode=yes -o ConnectTimeout=10"; MD=/opt/dlami/nvme/dhruv.patil/models; N=Qwen3.5-397B-A17B-GPTQ-Int4
edit(){ flock $H/.urls.lock python3 - "$1" "$2" <<'P'
import sys; op,h=sys.argv[1:]; p="/nvme/dhruv.patil_text_data/multidomain_night/judge_urls.txt"
u=[x for x in open(p).read().strip().split(",") if x and f"//{h}:" not in x]
if op=="add": u.append(f"http://{h}:8200/v1/chat/completions")
open(p,"w").write(",".join(u))
P
}
up(){ for i in $(seq 1 150); do curl -s -m5 $1:8200/v1/models | grep -q '"judge"' && { edit add $1; echo "$(date +%H:%M) $1 up"; return; }; sleep 20; done; echo "$(date +%H:%M) $1 FAILED"; }
up 10.20.241.80 &
one(){ h=$1; ssh $O $h "docker run --rm -v /opt/dlami/nvme:/n --entrypoint mkdir vllm/vllm-openai:latest -p /n/dhruv.patil/models; docker run --name dhruv.patil-dl-int4 --rm --label owner=dhruv.patil -v $MD:/models --entrypoint python3 vllm/vllm-openai:latest -c \"
from huggingface_hub import snapshot_download
for k in range(8):
    try: snapshot_download('Qwen/$N', local_dir='/models/$N', max_workers=24); print('DL_DONE'); break
    except Exception as e: print(repr(e)[:150])
\" 2>/dev/null | tail -1" | grep -q DL_DONE || { echo "$h download failed, left on FP8"; return; }; echo "$(date +%H:%M) $h downloaded"
 edit del $h; for i in $(seq 1 40); do sleep 20; r=$(curl -s -m5 http://$h:8200/metrics | grep -E "^vllm:num_requests_(running|waiting)\{" | awk '{s+=$2} END{print int(s)}'); [ "${r:-0}" -le 3 ] && break; done
 ssh -o BatchMode=yes $h "bash -s $MD" < $H/speed/run_judge_int4.sh >/dev/null; echo "$(date +%H:%M) $h restarted (left $r)"; up $h; }
one 10.20.176.23 & one 10.20.204.252 & wait; echo ALLDONE; cd $H && nohup python3 code/watch.py > logs/watch.out 2>&1 &
