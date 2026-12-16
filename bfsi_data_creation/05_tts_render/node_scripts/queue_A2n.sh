#!/bin/bash
D=/fsx/speech_data/team_folders/dhruv.patil/mimo_dialogues/pilot/full110k; S3=s3://bg-speech-data/admin/SFT-data/BFSI_final; R=/nvme/dhruv_gen; LOG=$R/logs/render_gender2_$(hostname -s).log
bash $R/render_chunked_g2.sh $D/70k g2_70k $S3/70k $R/out/g_70k
for P in 90k 110k; do bash $R/render_chunked_g2.sh $D/$P g2_$P $S3/$P; done
for P in 50k 70k 90k 110k; do bash $R/render_chunked_g2.sh $D/$P/_review g2_review_$P $S3/review/$P; done
echo "[$(date -u +%H:%M:%S)] QUEUE_A2n ALL DONE" >> $LOG
