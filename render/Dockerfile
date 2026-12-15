# Small runtime for the insurance_gen renderer (dialogues_to_audio.py -> drama3_render.py -> reassemble.py).
# The Fish Drama-3 servers themselves run separately (vllm-omni); this image only calls them over HTTP.
FROM python:3.10-slim
RUN pip install --no-cache-dir numpy soundfile scipy pyyaml pandas pyarrow && apt-get update && apt-get install -y --no-install-recommends libsndfile1 && rm -rf /var/lib/apt/lists/*
LABEL owner=dhruv.patil purpose=spoken-sft-render
