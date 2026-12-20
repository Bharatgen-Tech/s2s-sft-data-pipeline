V=/fsx/speech_data/team_folders/vedant; C=$V/featuredb; F=/opt/dlami/nvme/featuredb
W=/opt/dlami/nvme/dhruv.patil/metrics_smoke; mkdir -p $W/tmp
MIMI=$(ls /opt/dlami/nvme/hf_cache/hub/models--kyutai--moshiko-pytorch-bf16/snapshots/*/tokenizer-*125.safetensors)
audio() { g=$1; n=$2; shift 2
  docker run --rm --ipc=host --gpus "\"device=$g\"" --user "$(id -u):$(id -g)" --label owner=dhruv.patil --name dhruv.patil-fdb-$n \
    -e LD_LIBRARY_PATH=/usr/local/nvidia/lib:/usr/local/nvidia/lib64 -e USER=$USER -e HOME=$W/tmp \
    -e HF_HUB_CACHE=$F/models/hub -e HF_HUB_OFFLINE=1 -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 \
    -e PYTHONPATH=/fsx/speech_data/team_folders/supreet/e2e/moshi/moshi:$F/deps_emo \
    -v /fsx:/fsx:ro -v $F:$F:ro -v /opt/dlami/nvme/hf_cache:/opt/dlami/nvme/hf_cache:ro -v $W:$W \
    --entrypoint $F/venv_audio/bin/python pyannote4-nonroot:1 "$@"; }
