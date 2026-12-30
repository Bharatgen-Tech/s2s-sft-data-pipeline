#!/bin/bash
# 30 Dec: top the 10 short domains up so the CLEANED set has >=1,000 h each, then clean, rewrite the new talks, then give SODA the whole cluster.
H=/nvme/dhruv.patil_text_data/multidomain_night; L=$H/logs/topup.log; cd $H
soda(){ sed -i -E "s/soda_mass.py \\\$i [0-9]+/soda_mass.py \$i $1/" soda_run.sh; pkill -f "[s]oda_run.sh"; pkill -f "[s]oda_mass.py"; sleep 5; XLEVEL=natural nohup setsid bash soda_run.sh > /dev/null 2>&1 & sleep 20; echo "$(date +%H:%M) SODA at $1 workers/shard, shards $(pgrep -fc '[s]oda_mass.py')" >> $L; }
echo "$(date +%H:%M) top-up start" >> $L; [ "$(grep -o "soda_mass.py \$i [0-9]*" soda_run.sh | grep -o "[0-9]*$")" = 120 ] || soda 120
N=$(grep -n "overnight.py start" overnight.log | tail -1 | cut -d: -f1)   # only lines of the current run count
pgrep -f "[o]vernight.py" >/dev/null || nohup python3 overnight.py >> overnight.out 2>&1 &
sleep 120; until tail -n +$N overnight.log | grep -q "OVERNIGHT_DONE\|all domains reached"; do sleep 120; done
echo "$(date +%H:%M) top-up generation done; cleaning" >> $L; pkill -f "[g]en_dom.py $H/out_judged/"
python3 code/clean_english.py >> $L 2>&1
while pgrep -f "[e]xpress_mass.py" >/dev/null; do sleep 60; done
bash express_run.sh & sleep 120
while pgrep -f "[e]xpress_mass.py" >/dev/null; do sleep 60; done
echo "$(date +%H:%M) rewrite of new talks done" >> $L; soda 300
