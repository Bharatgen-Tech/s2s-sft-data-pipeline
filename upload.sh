#!/usr/bin/env bash
# Upload packaged samples to S3 (run only after reviewing <run>/final/report.json).
#   RUN=/nvme/dhruv.patil_sft/runs/pilot DEST=s3://bucket/prefix/pilot bash upload.sh
# Samples listed in final/bad.json are skipped unless INCLUDE_BAD=1.
set -euo pipefail
RUN=${RUN:?set RUN}; DEST=${DEST:?set DEST (s3://...)}
EX=()
if [ "${INCLUDE_BAD:-0}" != 1 ] && [ -s "$RUN/final/bad.json" ]; then
  while read -r id; do EX+=(--exclude "*/$id/*"); done < <(python3 -c "import json,sys;[print(b['id']) for b in json.load(open('$RUN/final/bad.json'))]")
fi
aws s3 sync "$RUN/final/" "$DEST/" --only-show-errors "${EX[@]}"
aws s3 cp "$RUN/final/report.json" "$DEST/report.json" --only-show-errors
echo "uploaded $RUN/final -> $DEST (${#EX[@]} exclude args)"
