#!/bin/bash
# User 30 Dec: run Hinglish right after SODA on the same nodes. Waits for soda_run.sh to exit (all 24 shards finished), then starts hinglish_run.sh.
H=/nvme/dhruv.patil_text_data/multidomain_night
while pgrep -f "[s]oda_run.sh" >/dev/null; do sleep 120; done
echo "$(date '+%d %b %H:%M') SODA done -> Hinglish full run start"; nohup bash $H/hinglish_run.sh > /dev/null 2>&1 &
