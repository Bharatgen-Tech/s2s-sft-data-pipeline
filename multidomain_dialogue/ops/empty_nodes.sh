#!/bin/bash
# prints nodes that are really empty: all 8 GPUs under 500 MB in N checks 45 s apart, and no SLURM job of anyone running, starting or queued for them
H=/nvme/dhruv.patil_text_data/multidomain_night; N=${1:-4}; SKIP="10.20.144.213 10.20.155.194 10.20.229.109"
C=$(cut -f1 /fsx/speech_data/team_folders/dhruv.patil/sft-data/docs/node_names.tsv | grep "^10\."); for k in $(seq 1 $N); do L=""; T=$(mktemp -d)
 for ip in $C; do case " $SKIP $(tr '\n' ' ' < $H/judge_hosts.txt) 10.20.235.133 $(tr "\n" " " < $H/planner_hosts.txt) " in *" $ip "*) continue;; esac
  (m=$(timeout 12 ssh -n -o BatchMode=yes -o ConnectTimeout=5 $ip 'nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | sort -n | awk "{m=\$1;n++} END{print (n==8?m:99999)}"' 2>/dev/null); s=$(squeue -h -w ip-${ip//./-} -t R,CF -o %u 2>/dev/null | head -1)$(squeue -h -t PD -o '%n %r' 2>/dev/null | grep -v JobHeld | grep -w "ip-${ip//./-}"); [ "${m:-99999}" -lt 500 ] && [ -z "$s" ] && touch $T/$ip) & done; wait
 C=$(ls $T); rm -rf $T; [ -z "$C" ] && break; [ $k -lt $N ] && sleep 45; done; for ip in $C; do echo $ip; done
