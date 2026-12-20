#!/bin/bash
# Node A (host shell): copy odd-numbered finished scripts to node B, where audio shard 1/2 renders them.
# Skips scripts whose audio already exists on node A. Marks scripts/DONE on node B when node A's text stage has finished.
NODE_B=${NODE_B:-10.20.235.133}; B=${WORK_DIR:-/opt/dlami/nvme/dhruv.patil/bsd_full}; P=$B/pushed_scripts.txt; touch $P
while :; do
  last=0; [ -f $B/scripts/DONE ] && last=1
  (cd $B/scripts && ls | grep -E '^[0-9]+[13579]\.json$' | sort) > $B/.all_odd
  (cd $B/audio && ls -d */* 2>/dev/null | sed 's#.*/##; s#$#.json#' | sort) > $B/.have_audio
  sort $P | comm -23 $B/.all_odd - | comm -23 - $B/.have_audio > $B/.new_odd
  n=$(wc -l < $B/.new_odd)
  if [ $n -gt 0 ]; then
    tar -C $B/scripts -cf - -T $B/.new_odd | ssh $NODE_B "tar -C $B/scripts -xf -" && cat $B/.new_odd >> $P
    echo "$(date +%F_%T) pushed $n"
  fi
  if [ $last = 1 ] && [ $n = 0 ]; then ssh $NODE_B "touch $B/scripts/DONE"; echo done; break; fi
  sleep 60
done
