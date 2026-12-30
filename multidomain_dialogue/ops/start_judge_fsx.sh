#!/bin/bash
# start_judge_fsx.sh HOST : switch one of OUR gpt-oss planner nodes (small local disk) to a Qwen judge that reads the model from /fsx.
# The node's SLURM hold stays (dhruv containers keep running across the switch). 28 Dec 13:55.
h=$1; H=/nvme/dhruv.patil_text_data/multidomain_night; O="-n -o BatchMode=yes -o ConnectTimeout=10"; M=/fsx/speech_data/team_folders/dhruv.patil/models
python3 - "$h" <<'P'
import sys; h=sys.argv[1]; p="/nvme/dhruv.patil_text_data/multidomain_night/urls.txt"
u=[x for x in open(p).read().strip().split(",") if x and f"//{h}:" not in x]; open(p,"w").write(",".join(u)); print("planner urls left", len(u))
P
sleep 120   # in-flight planner calls finish (gen_dom re-reads urls.txt every 5 min; failures retry elsewhere)
ssh $O $h "docker run -d --gpus all --name dhruv.patil-judge-wait --label owner=dhruv.patil --entrypoint sleep vllm/vllm-openai:latest 900 >/dev/null 2>&1; for c in \$(docker ps -q --filter label=owner=dhruv.patil --filter name=dhruv.patil-gptoss-); do docker update --restart=no \$c >/dev/null; docker stop -t 20 \$c >/dev/null; done; docker rm -f dhruv.patil-judge >/dev/null 2>&1; docker run -d --gpus all --name dhruv.patil-judge --label owner=dhruv.patil --restart unless-stopped --ipc=host -p 8200:8000 -v $M:/models:ro vllm/vllm-openai:latest --model /models/Qwen3.5-397B-A17B-FP8 --served-model-name judge --tensor-parallel-size 8 --max-model-len 32768 --gpu-memory-utilization 0.92 --max-num-seqs 256 --kv-cache-dtype fp8 --speculative-config '{\"method\":\"mtp\",\"num_speculative_tokens\":2}' >/dev/null; docker rm -f dhruv.patil-judge-wait >/dev/null"
for i in $(seq 1 120); do curl -s -m5 $h:8200/v1/models | grep -q judge && break; sleep 30; done
curl -s -m5 $h:8200/v1/models | grep -q judge && { grep -q "$h:8200" $H/judge_urls.txt || sed -i "s|\$|,http://$h:8200/v1/chat/completions|" $H/judge_urls.txt; echo "judge up on $h"; } || echo "judge FAILED on $h"
