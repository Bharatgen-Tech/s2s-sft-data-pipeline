#!/bin/bash
# every 5 min: per node, average GPU util, GPUs under 20% util, our containers. Log: gpu.log
NODES=${NODES:-$(cat "$(dirname "$0")/nodes.txt")}   # last two octets per node, e.g. 12.34; nodes.txt is kept out of git
while true; do
  echo "== $(date '+%F %T IST')"
  for n in $NODES; do ( r=$(ssh -o ConnectTimeout=10 -o BatchMode=yes ${PREFIX:-10.20}.$n "u=\$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | tr '\n' ' '); low=\$(echo \$u | tr ' ' '\n' | awk '\$1<20' | wc -l); c=\$(docker ps --filter label=owner=dhruv.patil --format '{{.Names}}' | sed -E 's/-[0-9]+$//' | sort | uniq -c | awk '{print \$2\"x\"\$1}' | tr '\n' ' '); echo \"util [\$u] idle_gpus=\$low | \$c\"" 2>&1 | tail -1); echo "${PREFIX:-10.20}.$n $r" ) & done; wait
  sleep 300
done
