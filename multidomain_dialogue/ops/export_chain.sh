#!/bin/bash
# 31 Dec night: training export chain for the render session. multidomain (running) -> soda (after soda chai fix) ->
# hinglish (after writing + chai fix, one more fix pass for leftovers) -> stop Qwen on all 14 nodes -> flag file.
H=/nvme/dhruv.patil_text_data/multidomain_night; T=/nvme/dhruv.patil_text_data/train_render; E=/nvme/dhruv.patil_text_data/endfix; cd $H
log(){ echo "$(date +%H:%M) $*" >> $T/chain.log; }
mkdir -p $T; log start
while [ ! -f $T/multidomain/ALL_DONE ]; do sleep 60; done; log multidomain done
while pgrep -f "code/fix_endings.py soda" >/dev/null; do sleep 60; done; log soda fix done
LB_CAP=120 python3 code/export_train.py soda 2400 >> $T/soda.log 2>&1; log soda export done
while pgrep -f hinglish_run.sh >/dev/null; do [ $(pgrep -f "code/hinglish_conv.py" | wc -l) -eq 0 ] && break; sleep 120; done; log hinglish writing done
pkill -f hinglish_run.sh
while pgrep -f "code/fix_endings.py hinglish" >/dev/null; do sleep 60; done
LB_CAP=200 python3 code/fix_endings.py hinglish 2400 >> $E/hinglish.log 2>&1; log hinglish fix done (incl leftovers)
LB_CAP=200 python3 code/export_train.py hinglish 3000 >> $T/hinglish.log 2>&1; log hinglish export done
# all exports done: free the Qwen nodes for Drama (render session)
pkill -f grab_empty.sh
for ip in $(tr ',' '\n' < $H/judge_urls.txt | sed -E 's#.*//([0-9.]+):.*#\1#' | sort -u); do
  timeout 30 ssh -n -o BatchMode=yes $ip 'docker rm -f $(docker ps -q --filter label=owner=dhruv.patil --filter name=dhruv.patil-judge) >/dev/null 2>&1'; echo "$ip" >> $T/qwen_stopped_nodes.txt; done
: > $H/judge_urls.txt; touch $T/QWEN_STOPPED; log qwen stopped on $(wc -l < $T/qwen_stopped_nodes.txt) nodes
docker run --rm --label owner=dhruv.patil --name dhruv.patil-trflag -v /fsx:/fsx -v $T:/t:ro --entrypoint bash vllm/vllm-openai:latest -c "cp /t/QWEN_STOPPED /t/qwen_stopped_nodes.txt /t/chain.log /fsx/speech_data/team_folders/dhruv.patil/sft-data/train_render/"
