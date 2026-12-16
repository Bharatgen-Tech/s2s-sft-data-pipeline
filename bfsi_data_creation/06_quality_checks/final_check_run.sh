#!/bin/bash
R=/nvme/dhruv_gen; D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues/pilot/full110k
while kill -0 $1 2>/dev/null; do sleep 30; done
python3 -I $R/final_check.py $R $D > $R/logs/final_check_$(hostname -s).txt 2>&1
echo "[$(date -u +%H:%M:%S)] FINAL CHECK DONE" >> $R/logs/final_check_$(hostname -s).txt
