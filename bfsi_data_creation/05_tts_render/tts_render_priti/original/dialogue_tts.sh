#!/usr/bin/env bash
# Dialogue JSON folder -> two-channel audio with Fish Audio Drama 3 on node 9 (<node-ip>), GPU 3 by default.
# Works from ANY node: if you are not on node 9 it connects there by ssh and runs the same command.
#
#   bash dialogue_tts.sh <dialogue_dir | dialogue.json> <out_dir> [options]
#   bash dialogue_tts.sh --list-voices [filter]          # voice ids, e.g. --list-voices female / tamil / sies
#
# Options (passed to dialogues_to_audio.py):
#   --agent-voice ID[,ID..]     voice(s) for the agent (S2); several = a pool, each dialogue gets one
#   --customer-voice ID[,ID..]  voice(s) for the customer (S1)
#   --variants N                render every dialogue N times (name__v1..vN), each with a different voice pair
#   --limit N                   only the first N dialogues (test runs)
#   --overwrite                 re-render dialogues that are already done (default: skip them, so re-running resumes)
#   --workers N                 parallel lines sent to Drama 3 (default 64)
# Environment:
#   GPU=3          which node-9 Drama 3 server to use (port 8020+GPU; live today: 0 -> 8020, 3 -> 8023)
#   DETACH=1       start in the background on node 9 and return at once; progress in <out_dir>/_run.log
#   NODE=<node-ip>   NODE_USER=<ssh user>   SSH_OPTS="-i key"
# Both folders must be under /fsx/speech_data/ (node 9 sees the same paths). Output files are made readable and
# writable by everyone, so you can delete or move them afterwards.
set -uo pipefail
NODE=${NODE:?set NODE to the GPU node IP}; GPU=${GPU:-3}; PORT=$((8020 + GPU))
H=/fsx/speech_data/team_folders/dhruv.patil/insurance_gen; SELF=$H/dialogue_tts.sh
IMG=moshi-ablation:torch211-cu126-flex-fa3
if [ "${1:-}" = "--list-voices" ]; then shift; exec python3 $H/dialogues_to_audio.py --list-voices "${1:-}"; fi
[ $# -ge 2 ] || { sed -n 2,23p "$0"; exit 1; }
in=$(realpath -m "$1"); out=$(realpath -m "$2"); shift 2
for p in "$in" "$out"; do case "$p" in /fsx/speech_data/*) ;; *) echo "ERROR: $p is not under /fsx/speech_data/ (node 9 would not see it). Use the full /fsx/speech_data/... path."; exit 1;; esac; done
[ -d "$in" ] || [ -f "$in" ] || { echo "ERROR: dialogue folder or file not found: $in"; exit 1; }

# not on node 9 -> run this same script there
if ! hostname -I 2>/dev/null | tr ' ' '\n' | grep -qx "$NODE"; then
  echo ">> connecting to node 9 ($NODE)"
  exec ssh -o ConnectTimeout=15 ${SSH_OPTS:-} ${NODE_USER:+$NODE_USER@}$NODE \
    "GPU=$GPU DETACH=${DETACH:-} bash $SELF $(printf '%q ' "$in" "$out" "$@")"
fi

# on node 9
curl -s -m 5 -o /dev/null "http://127.0.0.1:$PORT/v1/models" || { echo "ERROR: no Drama 3 server on GPU $GPU (port $PORT) of node 9. Live ones: $(for p in $(seq 8020 8027); do curl -s -m 2 -o /dev/null http://127.0.0.1:$p/v1/models && echo -n "GPU $((p-8020)) "; done)"; exit 1; }
pre=""; src="$in"
if [ -f "$in" ]; then   # a single dialogue file: copy it into <out>/_input/ and render that folder
  case "$in" in *.json) ;; *) echo "ERROR: $in is not a .json file"; exit 1;; esac
  src="$out/_input/$(basename "$in" .json)"; pre="mkdir -p $(printf %q "$src") && cp $(printf %q "$in") $(printf %q "$src")/ && "
  echo ">> node 9, Drama 3 on GPU $GPU (port $PORT); 1 dialogue file $in -> $out"
else
  n=$(find "$in" -name '*.json' -not -path '*/_*' | wc -l); echo ">> node 9, Drama 3 on GPU $GPU (port $PORT); $n dialogue files in $in -> $out"
fi
q=$(printf '%q ' "$src" "$out" "$@")
cmd="${pre}mkdir -p $(printf %q "$out"); python3 -u dialogues_to_audio.py $q --servers url:http://127.0.0.1:$PORT --python python3; rc=\$?; chmod -R a+rwX $(printf %q "$out"); exit \$rc"
name=dialogue-tts-$(date +%Y%m%d-%H%M%S)-$$
if [ -n "${DETACH:-}" ]; then
  docker run -d --rm --name "$name" --network host -v /fsx/speech_data:/fsx/speech_data -w $H $IMG \
    bash -c "mkdir -p $(printf %q "$out") && { $cmd; } > $(printf %q "$out")/_run.log 2>&1" >/dev/null || exit 1
  echo ">> started in the background as container $name"
  echo "   progress:  tail -f $out/_run.log      (from any node)"
  echo "   stop:      ssh $NODE docker stop $name"
  exit 0
fi
docker run --rm --name "$name" --network host -v /fsx/speech_data:/fsx/speech_data -w $H $IMG bash -c "$cmd" 2>&1 \
  | grep -v -E '^(=+|== CUDA ==|CUDA Version|Container image|This container image|By pulling|https://developer.nvidia|A copy of this license|WARNING: The NVIDIA Driver|   Use the NVIDIA|   https://docs.nvidia)|^$'
