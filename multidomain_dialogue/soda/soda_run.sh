#!/bin/bash
# 24 shards; each restarts by itself until finished. Stop: pkill -f soda_run.sh; pkill -f soda_mass.py
H=/nvme/dhruv.patil_text_data/multidomain_night; S=/nvme/dhruv.patil_text_data/soda_conv
for i in $(seq 0 23); do ( until python3 $H/code/soda_mass.py $i 340 >> $S/logs/$i.log 2>&1; do sleep 10; done ) & done; wait
