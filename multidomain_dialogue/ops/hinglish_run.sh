#!/bin/bash
# Hinglish/Hindi full run: 24 shards of seeds (in/0..23.json); each restarts by itself until finished. Stop: pkill -f hinglish_run.sh; pkill -f "hinglish_conv.py"
H=/nvme/dhruv.patil_text_data/multidomain_night; D=/nvme/dhruv.patil_text_data/hinglish_conv; mkdir -p $D/logs
for i in $(seq 0 23); do ( until python3 $H/code/hinglish_conv.py $i 300 >> $D/logs/run_$i.log 2>&1; do sleep 10; done ) & done; wait
