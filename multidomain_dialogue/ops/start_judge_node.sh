#!/bin/bash
# start_judge_node.sh HOST : hold node in SLURM, put Qwen3.5-397B-A17B-FP8 on local NVMe (download if missing), serve judge on :8200 with MTP, add to judge_urls.txt
h=$1; H=/nvme/dhruv.patil_text_data/multidomain_night; O="-n -o BatchMode=yes -o ConnectTimeout=10"
# 29 Dec: no SLURM hold any more (user: run docker directly)
# 29 Dec: never start on top of someone else: refuse if another user's SLURM job runs there or any GPU is in use (checked before the download AND right before the start)
busy(){ o=$(squeue -h -w ip-${h//./-} -t R -o %u 2>/dev/null | grep -v "^dhruv.patil$" | head -1); m=$(ssh $O $h 'nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | sort -n | tail -1'); [ -n "$o" ] || [ "${m:-99999}" -gt 1000 ]; }
busy && { echo "$h busy (SLURM user: ${o:-none}, max GPU MB: ${m:-unreachable}); not starting"; exit 1; }
N=$(ssh $O $h 'ls /opt/dlami/nvme/dhruv.patil/models/Qwen3.5-397B-A17B-FP8/*.safetensors 2>/dev/null | wc -l')
if [ "$N" -lt 94 ]; then
  cat /fsx/speech_data/team_folders/dhruv.patil/sft-data/scripts/slurm/dl_qwen.py | ssh -o BatchMode=yes $h 'mkdir -p /opt/dlami/nvme/dhruv.patil/models && cat > /opt/dlami/nvme/dhruv.patil/models/dl.py && docker rm -f dhruv.patil-dl-qwen >/dev/null 2>&1; docker run -d --name dhruv.patil-dl-qwen --label owner=dhruv.patil -v /opt/dlami/nvme/dhruv.patil/models:/models --entrypoint python3 vllm/vllm-openai:latest /models/dl.py >/dev/null'
  for i in $(seq 1 120); do ssh $O $h 'docker logs --tail 1 dhruv.patil-dl-qwen 2>&1' | grep -q DL_DONE && break; sleep 30; done
fi
[ "$(ssh $O $h 'ls /opt/dlami/nvme/dhruv.patil/models/Qwen3.5-397B-A17B-FP8/*.safetensors 2>/dev/null | wc -l')" -ge 94 ] || { echo "$h model not complete; not starting"; exit 1; }
busy && { echo "$h became busy (${o:-GPU in use}); not starting"; exit 1; }
ssh $O $h 'docker rm -f dhruv.patil-judge >/dev/null 2>&1; docker run -d --gpus all --name dhruv.patil-judge --label owner=dhruv.patil --restart unless-stopped --ipc=host -p 8200:8000 -v /opt/dlami/nvme/dhruv.patil/models:/models:ro vllm/vllm-openai:latest --model /models/Qwen3.5-397B-A17B-FP8 --served-model-name judge --tensor-parallel-size 8 --max-model-len 32768 --gpu-memory-utilization 0.92 --max-num-seqs 256 --kv-cache-dtype fp8 --speculative-config "{\"method\":\"mtp\",\"num_speculative_tokens\":2}" >/dev/null'
for i in $(seq 1 60); do curl -s -m5 $h:8200/v1/models | grep -q judge && break; sleep 20; done
curl -s -m5 $h:8200/v1/models | grep -q judge && { grep -q "$h:8200" $H/judge_urls.txt || sed -i "s|\$|,http://$h:8200/v1/chat/completions|" $H/judge_urls.txt; echo "judge up on $h"; } || echo "judge FAILED on $h"
