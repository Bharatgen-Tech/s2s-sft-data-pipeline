#!/bin/bash
# 31 Dec 22:30: nodes were half loaded (exports capped at 60-150 per server). soda + hinglish exports at 220 per server each;
# multidomain v1 export paused at 14 parts (held; v2 writer in progress). When soda+hinglish ALL_DONE: log it (Qwen stays for multidomain v2).
H=/nvme/dhruv.patil_text_data/multidomain_night; T=/nvme/dhruv.patil_text_data/train_render; cd $H
log(){ echo "$(date +%H:%M) $*" >> $T/chain.log; }
log chain3 start
( LB_CAP=220 python3 code/export_train.py soda 4000 >> $T/soda.log 2>&1; log soda export done ) &
( LB_CAP=220 python3 code/export_train.py hinglish 4000 >> $T/hinglish.log 2>&1; log hinglish export done ) &
wait; log soda+hinglish exports done
