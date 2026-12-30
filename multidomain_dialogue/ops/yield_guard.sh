#!/bin/bash
# Our nodes are only borrowed (user, 29 Dec: no SLURM holds). Every 20 s: if another user's SLURM job is on one of our nodes, remove our containers there at once
# and drop the node from the run for good. Nodes 18 and 31 are shared with the user's OK (root bash, vansh eval cron): only NEW job names count there.
H=/nvme/dhruv.patil_text_data/multidomain_night; O="-n -o BatchMode=yes -o ConnectTimeout=8"
while true; do
  J=$(squeue -h -t R,CF -o '%u|%j|%N' 2>/dev/null | grep -v '^dhruv.patil|' | while IFS='|' read u j n; do for x in $(scontrol show hostnames "$n" 2>/dev/null); do echo "$u $j $x"; done; done)
  for h in $(cat $H/judge_hosts.txt) 10.20.235.133 $(cat $H/planner_hosts.txt 2>/dev/null); do n=ip-${h//./-}; w=$(echo "$J" | awk -v n=$n '$3==n' | grep -vE "^root bash |^vansh.pundir vansh.pundir-eval-cron " | head -1); [ -z "$w" ] && continue
    ssh $O $h 'docker rm -f $(docker ps -aq --filter label=owner=dhruv.patil --filter name=dhruv.patil-judge --filter name=dhruv.patil-gptoss) >/dev/null 2>&1'
    flock $H/.urls.lock python3 - "$h" <<'P'
import sys; h=sys.argv[1]; H="/nvme/dhruv.patil_text_data/multidomain_night/"
for f in ("judge_urls.txt","urls.txt"):
    u=[x for x in open(H+f).read().strip().split(",") if x and f"//{h}:" not in x]; open(H+f,"w").write(",".join(u))
l=[x for x in open(H+"judge_hosts.txt").read().split() if x!=h]; open(H+"judge_hosts.txt","w").write("\n".join(l)+"\n")
P
    echo "$h   # left $(date '+%d %b %H:%M') for $w; do not retake" >> /nvme/dhruv.patil_text_data/night/taken_by_other.txt; echo "$(date '+%d %b %H:%M:%S') left $h for $w"
  done; sleep 20; done
