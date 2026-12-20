#!/bin/bash
# Node A, inside the pipeline image (work dir mounted at /w): rewrite every planned dialogue, re-reading the plan file until the planner is finished.
# LLM_URLS: comma-separated gpt-oss chat-completions URLs (all servers on both nodes).
cd /w; U=${LLM_URLS:?set LLM_URLS}
while :; do
  last=0; [ -f plans.DONE ] && last=1
  python -I code/gen3.py plans_all.jsonl gen --workers ${GEN_WORKERS:-160} --url $U
  [ $last = 1 ] && break; sleep 60
done
touch gen/DONE; echo "$(date) gen finished"
