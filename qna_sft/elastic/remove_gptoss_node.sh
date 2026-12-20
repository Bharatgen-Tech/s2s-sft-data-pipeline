#!/bin/bash
# Take a node out of the live server list, let its running requests finish, then remove its gpt-oss containers (frees the GPUs).
#   bash remove_gptoss_node.sh <host>
H=$1; SERVERS=${SERVERS:-/nvme/dhruv.patil_text_data/sft_text_full/llm_servers.txt}; NODES=${NODES:-/nvme/dhruv.patil_text_data/sft_text_full/gptoss_nodes.txt}
[ -z "$H" ] && { echo "usage: $0 <host>"; exit 1; }
S="ssh -o BatchMode=yes -o ConnectTimeout=20 $H"; IP=$($S hostname -I | awk '{print $1}')
grep -v "//$IP:" "$SERVERS" > "$SERVERS.tmp"; mv "$SERVERS.tmp" "$SERVERS"; echo "removed $IP from the list ($(grep -c . "$SERVERS") servers left); waiting 4 min for its requests to finish"
sleep 240
$S 'ids=$(docker ps -aq --filter label=owner=dhruv.patil --filter name=dhruv.patil-gptoss-); [ -n "$ids" ] && docker rm -f $ids >/dev/null; nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr "\n" ";"'; echo
grep -vx "$H" "$NODES" > "$NODES.tmp"; mv "$NODES.tmp" "$NODES"; echo "$H freed"
