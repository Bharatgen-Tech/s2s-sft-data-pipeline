#!/bin/bash
# meter.sh SECONDS: output tokens/s, preemptions, load per judge node
H=/nvme/dhruv.patil_text_data/multidomain_night; S=${1:-150}
m(){ curl -s -m8 http://$1:8200/metrics | awk '/^vllm:generation_tokens_total\{/{a+=$2} /^vllm:num_preemptions_total\{/{p+=$2} /^vllm:num_requests_running\{/{r+=$2} /^vllm:num_requests_waiting\{/{w+=$2} /^vllm:kv_cache_usage_perc\{/{k+=$2;n++} /^vllm:request_success_total\{/{s+=$2} END{printf "%d %d %d %d %d %.2f", a,p,r,w,s,k/n}'; }
declare -A A; L=$(cat $H/judge_hosts.txt); for h in $L; do A[$h]="$(m $h)"; done; sleep $S; T=0; for h in $L; do a=(${A[$h]}); b=($(m $h)); v=$(( (b[0]-a[0])/S )); T=$((T+v)); echo "$h $v tok/s preempt $((b[1]-a[1])) run ${b[2]} wait ${b[3]} finished $((b[4]-a[4])) kv ${b[5]}"; done; echo "TOTAL $T"
