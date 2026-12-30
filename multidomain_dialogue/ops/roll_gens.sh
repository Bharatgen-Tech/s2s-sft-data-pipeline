#!/bin/bash
# restart generators one at a time with the current code; overnight.py brings each back
H=/nvme/dhruv.patil_text_data/multidomain_night
for d in $(ls $H/scenarios_v3 | sed 's/.jsonl//' | shuf); do
  p=$(pgrep -f "python3 gen_dom.py $H/out_judged/$d "); [ -n "$p" ] && kill $p; echo "$(date +%H:%M) stopped $d"
  for i in $(seq 1 60); do sleep 15; pgrep -f "python3 gen_dom.py $H/out_judged/$d " >/dev/null && break; done; echo "$(date +%H:%M) $d back: $(pgrep -f "python3 gen_dom.py $H/out_judged/$d " | wc -l)"; sleep 150
done; echo ROLLED
