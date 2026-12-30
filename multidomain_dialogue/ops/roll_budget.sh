#!/bin/bash
# Rolling restart of our judges with the thinking-budget flags (29 Dec). Drain -> restart with the same model mount -> back in judge_urls.
H=/nvme/dhruv.patil_text_data/multidomain_night; URLF=$H/judge_urls.txt; O="-n -o BatchMode=yes -o ConnectTimeout=10"
edit(){ flock $H/.urls.lock python3 - "$1" "$2" $URLF <<'P'
import sys; op,h,p=sys.argv[1:]; u=[x for x in open(p).read().strip().split(",") if x and f"//{h}:" not in x]
if op=="add": u.append(f"http://{h}:8200/v1/chat/completions")
open(p,"w").write(",".join(u))
P
}
one(){ h=$1; M=$(ssh $O $h "docker inspect dhruv.patil-judge --format '{{range .Mounts}}{{if eq .Destination \"/models\"}}{{.Source}}{{end}}{{end}}'"); [ -z "$M" ] && { echo "$h no mount, skipped"; return; }
 edit del $h; for i in $(seq 1 24); do sleep 30; r=$(curl -s -m5 http://$h:8200/metrics | grep -E "^vllm:num_requests_(running|waiting)\{" | awk '{s+=$2} END{print int(s)}'); [ "${r:-0}" -le 3 ] && break; done
 ssh -o BatchMode=yes $h "bash -s $M" < $H/speed/run_judge_budget.sh >/dev/null; echo "$(date +%H:%M) $h restarted (left $r, $M)"
 for i in $(seq 1 120); do sleep 20; curl -s -m5 $h:8200/v1/models | grep -q '"judge"' && { edit add $h; echo "$(date +%H:%M) $h up"; return; }; done; echo "$(date +%H:%M) $h FAILED"; }
for g in "$@"; do for h in ${g//,/ }; do one $h & done; wait; done; echo ALLDONE
