#!/bin/bash
# Take a node (or some of its GPUs) out of the live Drama 3 list, let running requests finish, then remove those containers (frees the GPUs).
# Running render jobs notice within a minute and spread the work over the remaining servers; a request that still fails is retried on another server.
#   bash remove_drama3_node.sh <host> [gpu ids, default: all]
H=$1; shift; GPUS="$*"
SERVERS=${SERVERS:-/nvme/dhruv.patil_text_data/sft_text_full/drama3_servers.txt}; NODES=${NODES:-/nvme/dhruv.patil_text_data/sft_text_full/drama3_nodes.txt}
PORT0=${PORT0:-8200}; WAIT=${WAIT:-300}
[ -z "$H" ] && { echo "usage: $0 <host> [gpu ids]"; exit 1; }
S="ssh -o BatchMode=yes -o ConnectTimeout=20 $H"; IP=$($S hostname -I | awk '{print $1}')
if [ -z "$GPUS" ]; then pat="//$IP:"; names='$(docker ps -aq --filter label=owner=dhruv.patil --filter name=dhruv.patil-drama3-)'
else pat="//$IP:($(for g in $GPUS; do printf "%s|" $((PORT0+g)); done | sed 's/|$//'))\$"; names="$(for g in $GPUS; do printf "dhruv.patil-drama3-%s " $g; done)"; fi
grep -Ev "$pat" "$SERVERS" > "$SERVERS.tmp"; mv "$SERVERS.tmp" "$SERVERS"
echo "removed $IP ${GPUS:+GPUs $GPUS }from the list ($(grep -c . "$SERVERS") servers left); waiting $WAIT s for its requests to finish"
sleep $WAIT
$S "ids=$names; [ -n \"\$ids\" ] && docker rm -f \$ids >/dev/null; nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr '\n' ';'"; echo
[ -z "$GPUS" ] && { grep -vx "$H" "$NODES" > "$NODES.tmp"; mv "$NODES.tmp" "$NODES"; }
echo "$H ${GPUS:+GPUs $GPUS }freed"
