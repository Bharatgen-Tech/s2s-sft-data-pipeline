#!/bin/bash
# Runs a command on node 9 in the voice tool's docker image. No GPU is taken: the lines go to the Drama 3 server that already runs on
# GPU 3 (port 8023). The image's python only works as root (as in the original tool), so the output folder is handed back to you at the end.
#   OUT=<output folder> ./in_container.sh python3 script.py ...
NODE=${NODE:?set NODE to the GPU node IP}; D=$(pwd); : "${OUT:?set OUT to the output folder}"
case "$(realpath -m "$OUT")" in /fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release/BFSI/results/?*) ;; *) echo "OUT must be under BFSI/results/"; exit 1;; esac
# Praat (parselmouth) for the comma / Hello / echo rules in reassemble.py: not in the image, so it is read from an unpacked copy on FSx.
# Elsewhere: pip install praat-parselmouth in the container, or set PYTHONPATH to your own copy.
: "${PYTHONPATH:=/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release/BFSI/results/pace_fix_2026-12-22/_pylib}"; : "${OMP_NUM_THREADS:=8}"
OUT=$(realpath -m "$OUT"); mkdir -p "$OUT" "$D/refs_cache"; C=$(printf '%q ' "$@")
I="$C; rc=\$?; chown -R $(id -u):$(id -g) $(printf %q "$OUT") $(printf %q "$D/refs_cache"); exit \$rc"
R="docker run --rm --network host -e PYTHONDONTWRITEBYTECODE=1 $(for v in BC_TRIES BC_MAX_HELD PAUSE_TAKES PROSODY HELLO_SHARE OMP_NUM_THREADS PYTHONPATH; do [ -n "${!v}" ] && printf -- '-e %s=%q ' $v "${!v}"; done) -v /fsx:/fsx -w $(printf %q "$D") moshi-ablation:torch211-cu126-flex-fa3 bash -c $(printf %q "$I")"
if hostname -I | tr ' ' '\n' | grep -qx $NODE; then eval "$R"; else ssh -n -o BatchMode=yes $NODE "$R"; fi
