#!/bin/bash
# Start (or resume) one dataset/split as N worker processes that share the live server list.
#   bash run_sharded.sh <dataset> <split> [N=12]
# Resume = run the same command again (rows already in any index*.jsonl are skipped). Keep N the same while workers are running.
DS=$1; SPLIT=$2; N=${3:-12}; H=/nvme/dhruv.patil_text_data/sft_qna_pipeline; OUT=/nvme/dhruv.patil_text_data/sft_text_full; L=$OUT/logs
SERVERS=${SERVERS:-$OUT/llm_servers.txt}; mkdir -p $L; cd $H
for k in $(seq 0 $((N-1))); do
  if pgrep -u "$(id -u)" -f "dataset $DS --split $SPLIT .*--shard $k/$N( |$)" >/dev/null; then echo "shard $k/$N already running"; continue; fi
  nohup /nvme/dhruv.patil_text_data/venv/bin/python sft_qna_pipeline.py --dataset $DS --split $SPLIT --src-root /nvme/dhruv.patil_text_data --sample first --limit 100000000 --max-scan 100000000 \
    --out $OUT --work /nvme/sft_qna_work_full_${DS}_${SPLIT}_p$k --no-audio --llm-url-file $SERVERS --shard $k/$N >> $L/${DS}_${SPLIT}.p${k}of${N}.log 2>&1 &
  echo "${DS} ${SPLIT} shard $k/$N pid $!" | tee -a $L/pids.txt
done
