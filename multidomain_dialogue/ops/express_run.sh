#!/bin/bash
# starts 24 shards; each one restarts by itself until its list is finished
H=/nvme/dhruv.patil_text_data/multidomain_night; mkdir -p $H/logs/express
for i in $(seq 0 23); do ( until python3 $H/code/express_mass.py $i 24 210 >> $H/logs/express/$i.log 2>&1; do sleep 10; done ) & done; wait
