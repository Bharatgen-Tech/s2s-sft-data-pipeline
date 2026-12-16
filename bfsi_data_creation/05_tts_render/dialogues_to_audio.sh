#!/usr/bin/env bash
# Dialogue folder -> audio (Fish Audio Drama 3 on the GPU node 10.20.241.38) -> output folder.   Run from any machine that can ssh to the node.
#   bash dialogues_to_audio.sh <dialogue_dir> <out_dir> [options of dialogues_to_audio.py]
#   e.g.  bash dialogues_to_audio.sh /fsx/speech_data/team_folders/dhruv.patil/my_dialogues /fsx/speech_data/team_folders/dhruv.patil/my_audio
#   options: --variants N (render every dialogue N times as name__v1..vN, each with a different agent+customer pair from the pools)  --agent-voice <id[,id,...]>  --customer-voice <id[,id,...]>  (use that voice, or a comma-separated pool: each dialogue gets one;  for the agent / customer in every dialogue; ids: bash dialogues_to_audio.sh --list-voices [filter])
#            --limit N (first N only)  --overwrite  --personas p.json  --keep-work  --workers 64
#   env: NODE=10.20.241.38  NODE_USER=<ssh user, default: your current user>  SSH_OPTS="-i key ..."  HERE=1 (already on the node: no ssh)
# Both folders must be under /fsx/speech_data/... (the node mounts it, so the same path works there). Output per dialogue: <out>/<name>/{dialogue.wav, dialogue_mono.wav, timeline.json, dialogue.json}, plus <out>/manifest.csv.
# Needs the Drama 3 containers running on the node (bash run_node.sh serve). Re-running resumes: finished dialogues are skipped. For a long run use tmux on the node, or: ssh ... then run with HERE=1.
set -uo pipefail
[ "${1:-}" = "--list-voices" ] && exec python3 /fsx/speech_data/team_folders/dhruv.patil/insurance_gen/dialogues_to_audio.py "$@"      # the voice list is a file on /fsx: no ssh needed
[ $# -ge 2 ] || { sed -n 2,10p "$0"; exit 1; }
NODE=${NODE:-10.20.241.38}; SHARE=/fsx/speech_data/team_folders/dhruv.patil/insurance_gen
in=$(realpath "$1"); out=$(realpath -m "$2"); shift 2
for p in "$in" "$out"; do case "$p" in /fsx/speech_data/*) ;; *) echo "folder $p is not under /fsx/speech_data/ : the node would not see it. Use the full /fsx/speech_data/... path."; exit 1;; esac; done
[ -d "$in" ] || { echo "dialogue folder not found: $in"; exit 1; }
if [ -n "${HERE:-}" ]; then exec python3 -u $SHARE/dialogues_to_audio.py "$in" "$out" "$@"; fi
echo "ssh ${NODE_USER:+$NODE_USER@}$NODE : $in -> $out"
ssh -o ConnectTimeout=15 ${SSH_OPTS:-} ${NODE_USER:+$NODE_USER@}$NODE "python3 -u $SHARE/dialogues_to_audio.py $(printf '%q ' "$in" "$out" "$@")"
