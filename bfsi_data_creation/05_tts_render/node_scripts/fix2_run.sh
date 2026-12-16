#!/bin/bash
# usage: fix2_run.sh <waitpid>   -- after the node's queue ends: re-render every dialogue that used a dropped voice or has a flagged turn
R=/nvme/dhruv_gen; D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues/pilot/full110k; S3=s3://bg-speech-data/admin/SFT-data/BFSI_final
export I=/fsx/speech_data/team_folders/dhruv.patil/insurance_gen LOG=$R/logs/fix2_$(hostname -s).log
export URLS=$(for p in 8191 8192 8193 8194 8195 8196 8197 8198; do printf "http://127.0.0.1:$p,"; done | sed 's/,$//')
while kill -0 $1 2>/dev/null; do sleep 30; done
echo "[$(date -u +%H:%M:%S)] fix2 start" >> $LOG
python3 -I $R/fix2_select.py $R $D > $R/logs/fix2_select_$(hostname -s).txt 2>&1; cat $R/logs/fix2_select_$(hostname -s).txt | grep -v SRC >> $LOG
for SD in $(grep '^SRC' $R/logs/fix2_select_$(hostname -s).txt | awk '{print $4}'); do
  base=$(basename $SD); fam=${base: -1}; key=${base#fix2src_}; key=${key%_?}; W=chunk_worker_g3.sh; PF=fi; [ $fam = s ] && { W=chunk_worker_g4.sh; PF=fs; }
  case $key in review_*) S3P=$S3/review/${key#review_};; *) S3P=$S3/$key;; esac
  CD=$R/chunks/fix2_$base; rm -rf $CD; mkdir -p $CD
  echo "[$(date -u +%H:%M:%S)] $base: $(PREFIX=$PF python3 -I $R/gender_prep3.py $SD $CD 100)" >> $LOG
  ls -d $CD/$PF* | xargs -P 8 -I{} bash $R/$W {} fix2_$key $S3P
done
echo "[$(date -u +%H:%M:%S)] fix2 ALL DONE" >> $LOG
