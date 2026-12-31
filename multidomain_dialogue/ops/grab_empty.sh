#!/bin/bash
# User, 29 Dec 21:40: "If anything is empty we can grab", docker only, no SLURM jobs. Every 5 min: a node with all 8 GPUs empty in 4 checks (~3 min)
# and no SLURM job of anyone on it or queued for it gets a 4-bit Qwen server (start_int4_node.sh re-checks before starting).
# yield_guard.sh + the start script leave within 20-60 s when anyone's job lands there. Stop file: grab_off
H=/nvme/dhruv.patil_text_data/multidomain_night
while [ ! -f $H/grab_off ]; do
  for ip in $(bash $H/empty_nodes.sh 4); do pgrep -f "start_int4_node.sh $ip$" >/dev/null && continue
    t=$(grep "^$ip " $H/hand_removed.txt 2>/dev/null | tail -1 | cut -d" " -f2); [ -n "$t" ] && [ $(( $(date +%s) - t )) -lt 3600 ] && continue   # someone removed us by hand: stay away 1 h (user 30 Dec: "why 12 hours, keep checking every hour")
    echo "$(date '+%d %b %H:%M') empty: $ip -> starting"; nohup bash $H/start_int4_node.sh $ip >> $H/logs/int4_$ip.log 2>&1 &
  done; sleep 300; done
