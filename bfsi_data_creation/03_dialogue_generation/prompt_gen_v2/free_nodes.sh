#!/bin/bash
# Which dev nodes have GPUs free enough for gpt-oss-120b right now (5 Dec 2026: many nodes Slurm shows as idle have
# GPUs in use outside Slurm). Checks every idle node in parallel (about a minute) and prints, best first:
#     <free pairs> <node>   (free MiB per GPU)
# A pair = two GPUs with at least 72,000 MiB free. 4 pairs = a full-speed run (about 3 hours per 10k folder).
# Usage:  bash free_nodes.sh
for n in $(sinfo -p dev -h -t idle -N -o "%N" | sort -u); do
  (
    r=$(timeout 120 srun -p dev -w "$n" --exclusive -N1 --gres=gpu:h100:8 -t 2 \
          nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | tr '\n' ' ')
    [ -z "$r" ] && exit
    ok=$(echo "$r" | tr ' ' '\n' | awk '$1 >= 72000' | wc -l)
    echo "$((ok / 2)) $n   ($r)"
  ) &
done | sort -rn | awk '$1 > 0'
wait
echo "(nodes not listed have no free pair)"
