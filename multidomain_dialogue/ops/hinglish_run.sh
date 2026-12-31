#!/bin/bash
# Hinglish/Hindi full run: 24 shards of seeds (in/0..23.json); each restarts by itself until finished. Stop: pkill -f hinglish_run.sh; pkill -f "hinglish_conv.py"
H=/nvme/dhruv.patil_text_data/multidomain_night; D=/nvme/dhruv.patil_text_data/hinglish_conv; mkdir -p $D/logs
export LB_CAP=${LB_CAP:-20}   # 31 Dec: 20 per server per process x 24 = 480 per node; HW threads high so new nodes fill by themselves
for i in $(seq 0 23); do ( until python3 $H/code/hinglish_conv.py $i ${HW:-600} >> $D/logs/run_$i.log 2>&1; do sleep 10; done ) & done; wait
