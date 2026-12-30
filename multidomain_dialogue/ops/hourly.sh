#!/bin/bash
# one-shot hourly status
H=/nvme/dhruv.patil_text_data/multidomain_night; cd $H; date +%H:%M; sed -n 3,5p watch_report.md | cut -c1-230; tail -2 watch_alerts.log | cut -c1-200; tail -2 logs/grab_empty.log; tail -2 logs/yield_guard.log; tail -1 logs/sync_fsx.log; tail -1 logs/repair_pass.log; tail -1 logs/roll_gens6.log
echo "gens $(pgrep -f "python3 gen_dom.py $H/out_judged" | wc -l) watch $(pgrep -fc 'python3 code/watch.py') guard $(pgrep -fc yield_guard.sh) grab $(pgrep -f 'bash grab_empty.sh' | wc -l) sync $(pgrep -f sync_fsx.sh | wc -l) judges $(wc -l < judge_hosts.txt)"
T=$(mktemp -d)   # 30 Dec: independent parts run side by side
(bash speed/serve/meter.sh 45 | tail -1; for x in 10.20.235.133 $(cat planner_hosts.txt 2>/dev/null); do for p in 8100 8104; do curl -s -m5 http://$x:$p/metrics | awk '/^vllm:num_requests_running\{/{r=$2} /^vllm:num_requests_waiting\{/{w=$2} END{printf "%d/%d ", r,w}'; done; done; echo planner run/wait) > $T/1 &
python3 code/rate.py 40 > $T/2 & (python3 code/shape_check.py 40 | grep -E "ALERT|share") > $T/3 & (python3 code/listener_audit.py 4000 60 | grep -v "^     " | grep . | head -4) > $T/4 & python3 code/totals.py 40 > $T/5 &
for h in $(cat judge_hosts.txt planner_hosts.txt); do o=$(squeue -h -w ip-${h//./-} -t R,PD -o %u:%j | grep -vE "^root:bash|eval-cron" | tr "\n" " "); [ -n "$o" ] && echo "CONFLICT $h $o"; done > $T/6 &
wait; cat $T/1 $T/2 $T/3 $T/4 $T/6 $T/5; rm -rf $T
