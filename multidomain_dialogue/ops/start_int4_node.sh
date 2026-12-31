#!/bin/bash
# start_int4_node.sh HOST : 4-bit Qwen judge on a FREE node, docker only. Refuses busy nodes (checked before download and before start),
# then guards the node: every 60 s, if another user's SLURM job runs there, our judge is removed and the node dropped from the run. 29 Dec
h=$1; H=/nvme/dhruv.patil_text_data/multidomain_night; O="-n -o BatchMode=yes -o ConnectTimeout=10"; MD=/opt/dlami/nvme/dhruv.patil/models; N=Qwen3.5-397B-A17B-GPTQ-Int4
other(){ squeue -h -w ip-${h//./-} -t R,CF -o "%u %j" 2>/dev/null | grep -v "^dhruv.patil " | grep -vE "^root bash$|^vansh.pundir vansh.pundir-eval-cron$" | head -1; }   # 31 Dec user: vansh eval-cron on node 31 uses no GPU, ok to share
busy(){ u=$(other); m=$(ssh $O $h 'nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | sort -n | tail -1'); [ -n "$u" ] || [ "${m:-99999}" -gt 1000 ]; }
edit(){ flock $H/.urls.lock python3 - "$1" "$h" <<'P'
import sys; op,h=sys.argv[1:]; H="/nvme/dhruv.patil_text_data/multidomain_night/"
u=[x for x in open(H+"judge_urls.txt").read().strip().split(",") if x and f"//{h}:" not in x]; l=[x for x in open(H+"judge_hosts.txt").read().split() if x!=h]
if op=="add": u.append(f"http://{h}:8200/v1/chat/completions"); l.append(h)
open(H+"judge_urls.txt","w").write(",".join(u)); open(H+"judge_hosts.txt","w").write("\n".join(l)+"\n")
P
}
busy && { echo "$(date +%H:%M) $h busy (${u:-no SLURM user}, ${m} MB); not starting"; exit 1; }
ssh $O $h "docker image inspect vllm/vllm-openai:latest >/dev/null 2>&1 || docker pull -q vllm/vllm-openai:latest; docker run --rm -v /opt/dlami/nvme:/n --entrypoint mkdir vllm/vllm-openai:latest -p /n/dhruv.patil/models; docker rm -f dhruv.patil-dl-int4 >/dev/null 2>&1
docker run --name dhruv.patil-dl-int4 --rm --label owner=dhruv.patil -v $MD:/models --entrypoint python3 vllm/vllm-openai:latest -c \"
from huggingface_hub import snapshot_download
for k in range(8):
    try: snapshot_download('Qwen/$N', local_dir='/models/$N', max_workers=24); print('DL_DONE'); break
    except Exception as e: print(repr(e)[:150])
\" 2>/dev/null | tail -1" | grep -q DL_DONE || { echo "$(date +%H:%M) $h download failed"; exit 1; }
busy && { echo "$(date +%H:%M) $h became busy (${u:-GPU in use}); not starting"; exit 1; }
ssh -o BatchMode=yes $h "bash -s $MD" < $H/speed/run_judge_ep.sh >/dev/null; echo "$(date +%H:%M) $h starting"
up=0; while true; do
  u=$(other); [ -n "$u" ] && { edit del; ssh $O $h 'docker rm -f dhruv.patil-judge >/dev/null'; echo "$(date +%H:%M) $h: $u has a SLURM job, we left"; exit 0; }
  [ $up = 0 ] && curl -s -m5 $h:8200/v1/models | grep -q '"judge"' && { up=1; edit add; echo "$(date +%H:%M) $h up"; }
  [ -z "$(ssh $O $h 'docker ps -q --filter name=^dhruv.patil-judge$' 2>/dev/null)" ] && { sleep 20; [ -z "$(ssh $O $h 'docker ps -q --filter name=^dhruv.patil-judge$')" ] && { edit del; echo "$h $(date +%s)" >> $H/hand_removed.txt; echo "$(date +%H:%M) $h: judge container gone, dropped"; exit 0; }; }
  sleep 60; done
