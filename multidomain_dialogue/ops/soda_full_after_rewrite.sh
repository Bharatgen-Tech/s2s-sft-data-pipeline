#!/bin/bash
# 30 Dec: when the express rewrite finishes, give SODA the whole cluster (24 shards x 300 = 7,200 in flight, ~480 per node on 15 nodes)
H=/nvme/dhruv.patil_text_data/multidomain_night
while pgrep -f "[e]xpress_mass.py" >/dev/null; do sleep 60; done
echo "$(date +%H:%M) rewrite finished; SODA to 300 workers/shard"
sed -i 's/soda_mass.py $i 120/soda_mass.py $i 300/' $H/soda_run.sh
pkill -f "[s]oda_run.sh"; pkill -f "[s]oda_mass.py"; sleep 5
cd $H && XLEVEL=natural nohup setsid bash soda_run.sh > /dev/null 2>&1 &
sleep 30; echo "$(date +%H:%M) SODA shards $(pgrep -fc '[s]oda_mass.py')"
