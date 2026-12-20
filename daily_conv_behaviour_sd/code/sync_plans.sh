#!/bin/bash
# Control machine: push the growing plan file to node A every 10 min while the planner runs; when it exits, push once more and mark plans.DONE.
# Usage: bash sync_plans.sh <planner pid> <local plans_all.jsonl>
P=$1; F=$2; NODE_A=${NODE_A:-10.20.238.24}; R=${REMOTE_DIR:-/opt/dlami/nvme/dhruv.patil/bsd_full}
while kill -0 $P 2>/dev/null; do ssh -o BatchMode=yes $NODE_A "cat > $R/plans_all.jsonl.tmp && mv $R/plans_all.jsonl.tmp $R/plans_all.jsonl" < $F; sleep 600; done
ssh -o BatchMode=yes $NODE_A "cat > $R/plans_all.jsonl.tmp && mv $R/plans_all.jsonl.tmp $R/plans_all.jsonl && touch $R/plans.DONE" < $F
echo "$(date) plans synced and marked done"
