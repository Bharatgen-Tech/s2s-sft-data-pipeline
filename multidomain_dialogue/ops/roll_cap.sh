#!/bin/bash
# roll the expert-parallel setup over our nodes, 3 at a time; image + model are fetched first while the node keeps working. Stop file: ep_stop
H=/nvme/dhruv.patil_text_data/multidomain_night; O="-n -o BatchMode=yes -o ConnectTimeout=10"; L=/opt/dlami/nvme/dhruv.patil/models; F=/fsx/speech_data/team_folders/dhruv.patil/models; N=Qwen3.5-397B-A17B-GPTQ-Int4
edit(){ flock $H/.urls.lock python3 - "$1" "$2" <<'P'
import sys; op,h=sys.argv[1:]; H="/nvme/dhruv.patil_text_data/multidomain_night/"
u=[x for x in open(H+"judge_urls.txt").read().strip().split(",") if x and f"//{h}:" not in x]; l=[x for x in open(H+"judge_hosts.txt").read().split() if x!=h]
if op=="add": u.append(f"http://{h}:8200/v1/chat/completions"); l.append(h)
open(H+"judge_urls.txt","w").write(",".join(u)); open(H+"judge_hosts.txt","w").write("\n".join(l)+"\n")
P
}
prep(){ h=$1; ssh $O $h "docker pull -q vllm/vllm-openai:v0.36.0 >/dev/null 2>&1; f=\$(df -BG --output=avail /opt/dlami/nvme | tail -1 | tr -dc 0-9); [ -d $L/$N ] || [ \$f -lt 300 ] || { docker run --rm -v /opt/dlami/nvme:/n --entrypoint mkdir vllm/vllm-openai:v0.36.0 -p /n/dhruv.patil/models; docker run --rm --name dhruv.patil-dl-int4 --label owner=dhruv.patil -v $L:/models --entrypoint python3 vllm/vllm-openai:v0.36.0 -c \"from huggingface_hub import snapshot_download; snapshot_download('Qwen/$N', local_dir='/models/$N', max_workers=24)\" >/dev/null 2>&1; }; echo \"\$(ls $L/$N/*.safetensors 2>/dev/null | wc -l) \$(docker image inspect vllm/vllm-openai:v0.36.0 --format ok)\"" | sed "s/^/$(date +%H:%M) $h ready: /"; }
one(){ h=${1%%:*}; c=${1#*:}; [ "$c" = "$1" ] && c=$(cat $H/ep_cap 2>/dev/null || echo 60); m=$(ssh $O $h "[ \$(ls $L/$N/*.safetensors 2>/dev/null | wc -l) -ge 94 ] && echo $L || echo $F"); edit del $h
 for i in $(seq 1 24); do sleep 20; r=$(curl -s -m5 http://$h:8200/metrics | grep -E "^vllm:num_requests_(running|waiting)\{" | awk '{s+=$2} END{print int(s)}'); [ "${r:-0}" -le 5 ] && break; done
 w=$(squeue -h -w ip-${h//./-} -t R,CF -o '%u %j' | grep -vE "^root bash|^vansh.pundir vansh.pundir-eval-cron|^dhruv" | head -1); [ -n "$w" ] && { ssh $O $h 'docker rm -f dhruv.patil-judge >/dev/null'; echo "$(date +%H:%M) $h taken by $w, left"; return; }
 ssh -o BatchMode=yes $h "bash -s $m" < <(sed "s/--max-num-seqs 96/--max-num-seqs $c/" $H/speed/run_judge_ep.sh) >/dev/null; echo "$(date +%H:%M) $h restarted with limit $c per GPU (left $r)"
 for i in $(seq 1 120); do sleep 20; curl -s -m5 $h:8200/v1/models | grep -q '"judge"' && { edit add $h; echo "$(date +%H:%M) $h up"; return; }; done; echo "$(date +%H:%M) $h FAILED"; }
for g in "$@"; do [ -f $H/ep_stop ] && { echo stopped; exit; }; for h in ${g//,/ }; do one $h & done; wait; done; echo CAP_DONE
