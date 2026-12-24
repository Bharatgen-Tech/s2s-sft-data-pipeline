# tts_render_fast: the BFSI 8-take render, about 17x faster (24 Dec 2026)

This is the BFSI dialogue-to-audio render (Fish Audio Drama 3 with cloned Indian voices) made fast enough for the full
106k-call set **without changing what it produces**:

- Every line that the original voices 8 times (`PAUSE_TAKES=8`) is still voiced 8 times.
- The take scoring, the choice of take and the prosody step (`PROSODY=1`: comma rise, gentle "Hello", mumbled read-back)
  are the original code, unchanged.

The only code change is where the Whisper word timings come from. The take picker (`choose_takes.py`) and the prosody
step (`comma_rule.py`) loaded openai-whisper small.en **on the CPU in every process**, and that was what made the
render slow: about 155 takes per call, each transcribed on the CPU. Here they ask a Whisper service on the GPUs
instead (`whisper_server.py`, faster-whisper small.en, float32). It uses the same model and the same decoding: greedy,
temperature 0, the same prompt, word timestamps, no VAD.

On top of that, `render_queue.py` streams the calls: it keeps a fixed number of calls in flight on every Drama 3
server and starts the next one as soon as one finishes, so voicing, Whisper and prosody overlap and the GPUs do not
wait.

`README_tts_render.md` describes the render itself: voices, tags, takes, prosody rules and the files it writes.

## The three render folders

| Folder | What it is |
|---|---|
| `05_tts_render/` | The original dialogue-to-audio scripts (`insurance_gen`). The BFSI render was built from them. |
| `05_tts_render/tts_render_priti/` | Priti's BFSI render (22 Dec 2026 release), **exactly as in her folder**, including `original/` (the `insurance_gen` scripts she started from). Only the node IP is replaced, for this public copy (8 lines: `in_container.sh` and `original/dialogue_tts.sh` now need `NODE=<ip>`). Not included: `_archive/` (her older versions) and `refs_cache/` (an empty cache filled at run time). |
| `05_tts_render/tts_render_fast/` | This folder: her render, with only the Whisper calls of `choose_takes.py` and `comma_rule.py` changed, plus the speed-up pieces. `diff -r tts_render_priti tts_render_fast` shows every change. |

Requirements: `requirements_fast.txt` lists all three environments (Drama 3 and render, Praat, Whisper service) with
the versions used. `requirements.txt` is the original render's list (openai-whisper on the CPU).

## Data the render reads (not in this repository)

- **Voices and reference audio**: `dialogues_to_audio.py` reads `voice_registry.jsonl` and `voice_pool_new.jsonl`,
  and `drama3_render.py` reads `ref_bank_spont.json`, `pron_lexicon.json`, `voice_pool.jsonl` and the reference clips
  in `drama3_refs_tight/`. They come from `DATA` at the top of `dialogues_to_audio.py` (the `insurance_gen` folder on
  the shared disk). The two registries are also in `05_tts_render/`.
- **Voice ratings** for the job prep: `sies_voice_reviews.csv` (BFSI voice reviews, 142 voices). A copy is in this
  folder. `prep_render_test.py` and `make_samples.py` read it from the BFSI release folder (`B` at their top).
- **openai-whisper model folder** (`results/pause_check_2026-12-21/_whisper`): only for the original CPU path, when
  `WHISPER_URL` is unset.
- **Loudness per emotion**: `loudness_by_emotion.json` is in this folder.

## Results (one node, 8x H100 80 GB, 24 Dec 2026)

| Setup | Audio h per wall h, per node |
|---|---|
| Original render, 8 takes, Whisper on CPU (16 calls) | 2.3 |
| This folder, 200 calls | 40 for the whole run (61 in the middle, inflated: all calls started together) |
| **This folder, 800 calls, streaming** | **40 sustained** (41 for the whole run), 0 failures, GPUs at 90-100% |

Where the GPU time goes: about 70% Drama 3 voicing (8 takes per line) and about 30% Whisper. About 40 audio h per
node per hour means about 3,200 audio hours (the 106,342 BFSI calls) in about 4.5 h on 18 nodes.

**Same output as the original.**

- The original picker (openai-whisper on the CPU) and this one were run on the same 120 takes (15 lines x 8).
  They kept the same take on all 15 lines, and every score was identical (largest difference 0.0).
  The original took 2 min 10 s of wall time and 30 CPU-minutes; this one took 3.8 s.
- Separately, faster-whisper gave the same words and word times (0 ms difference) as openai-whisper on 60 takes.
- Not used: faster-whisper's `BatchedInferencePipeline`. It is faster, but its words matched on only 75% of takes,
  which would change the choices.

## What runs on one node

```
GPU g (x8):  Drama 3 server  dhruv-d3-<g>   port 8020+g   stage 0 (backbone) + stage 1 (DAC decoder)
             Whisper process  whisper_server.py   port 8091+g   ~1.5-3 GB
all GPUs:    lb.py on port 8090 in front of the 8 Whisper processes   (container dhruv.patil-whisper)
CPU:         render_queue.py -> one dialogues_to_audio.py per call -> drama3_render.py -> choose_takes.py / reassemble.py
```

Everything runs in the `pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel` image with `--network host`. Every container
gets `--label owner=<you>`.

## Setup

`$ROOT` below is a node-local folder on the big NVMe disk (here `/nvme/dhruv_gen`). `/fsx` is the shared file system
mounted on all nodes.

### 1. Drama 3 environment (once per node, about 15 min)

Use `04_hosting/run_node.sh setup`. In a container it installs:

- Python 3.12 venv at `$ROOT/venv` (through uv);
- `vllm==0.33.0` (`--torch-backend=cu130`);
- `vllm-omni` from `git+https://github.com/vllm-project/vllm-omni.git@v0.33.0rc1`;
- `numpy scipy soundfile pyarrow pandas`;
- the model `fishaudio/drama-3` (about 39 GB, 15 shards) into `$ROOT/hf`.

`run_node.sh fetch` checks or resumes the model download.

The render scripts run on this same venv, so it also needs parselmouth (Praat) for the prosody step. It is
installed once, on fsx, for Python 3.12:

```bash
pip install --target /fsx/<team folder>/_pylib praat-parselmouth==0.4.7      # Praat 6.1.38
# then run the render with PYTHONPATH=/fsx/<team folder>/_pylib
```

parselmouth is needed **only for rendering** (`comma_rule.py`, `reassemble.py`), not for dialogue generation.

### 2. Start the 8 Drama 3 servers

Use `fish_omni_bfsi.yaml`, a copy of vllm-omni's `fish_omni.yaml` with two changes:

| Setting | Original | Here | Why |
|---|---|---|---|
| `max_num_seqs` (both stages) | 128 | **256** | about 10% more voicing per GPU (measured: 9 against 8 audio h/h per GPU) |
| stage 0 `gpu_memory_utilization` | 0.78 | **0.68** | leaves about 10 GB per GPU for Whisper. At 0.74 the server grew to 77-80 GB and the Whisper process on the same GPU died with "CUDA out of memory". The KV cache is then 205,763 tokens, still enough for 256 requests at once. |

Prefix caching stays off, as in the original config: prompt rows carry codes that token-id prefix hashing does not see.

```bash
IMAGE=pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel
PRE='apt-get update -qq && apt-get install -y -qq --no-install-recommends libgl1 libglib2.0-0 git ca-certificates >/dev/null'
for g in 0 1 2 3 4 5 6 7; do
  docker run -d --label owner=<you> --name dhruv-d3-$g --pull never --gpus device=$g --ipc=host --network host --cpus 24 \
    -v $ROOT:$ROOT -v /fsx:/fsx -e HF_HOME=$ROOT/hf -e HF_HUB_OFFLINE=1 -e VLLM_USE_FLASHINFER_SAMPLER=0 \
    -e PATH=$ROOT/venv/bin:/opt/conda/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin $IMAGE \
    bash -lc "$PRE; exec $ROOT/venv/bin/vllm serve fishaudio/drama-3 --omni --deploy-config <path>/fish_omni_bfsi.yaml --port $((8020+g))"
done
# ready when all answer:  for g in 0 1 2 3 4 5 6 7; do curl -s localhost:$((8020+g))/v1/models >/dev/null && echo $g up; done
```

A server takes about 5 min to come up: package install, loading about 37 GB, compile, warm-up. Two things can go wrong:

- **One container hangs in `apt-get`** (the Ubuntu mirror) when all 8 start at the same moment. It shows 0 MiB on its
  GPU for minutes. `docker restart dhruv-d3-<g>` fixes it. Starting the containers a few seconds apart avoids it.
- **Stage 1 runs out of memory** while it profiles next to stage 0 at start-up, and the container exits. Remove it and
  start it again on its own.

### 3. Whisper environment (once per node)

```bash
uv venv --python 3.12 $ROOT/fw_venv
$ROOT/fw_venv/bin/pip install faster-whisper==1.2.1 ctranslate2==4.9.4 soundfile scipy numpy \
    nvidia-cublas-cu12 nvidia-cudnn-cu12            # tested: cublas 12.9.3.13, cudnn 9.29.0.40, numpy 2.5.5
HF_HOME=$ROOT/hf $ROOT/fw_venv/bin/python -c "from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu')"
```

The last line downloads `Systran/faster-whisper-small.en`.

CTranslate2 needs the cuBLAS and cuDNN libraries from those wheels on `LD_LIBRARY_PATH`:

```bash
SP=$ROOT/fw_venv/lib/python3.12/site-packages
LD_LIBRARY_PATH=$SP/nvidia/cublas/lib:$SP/nvidia/cudnn/lib
```

### 4. Start Whisper (after the Drama 3 servers are up)

```bash
SP=$ROOT/fw_venv/lib/python3.12/site-packages
docker run -d --label owner=<you> --name dhruv.patil-whisper --gpus all --network host -v $ROOT:$ROOT -v /fsx:/fsx \
  -e HF_HOME=$ROOT/hf -e HF_HUB_OFFLINE=1 -e PY=$ROOT/fw_venv/bin/python \
  -e LD_LIBRARY_PATH=$SP/nvidia/cublas/lib:$SP/nvidia/cudnn/lib \
  pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel bash <this folder>/start_whisper.sh
curl -s localhost:8091/health     # {"ok": true, "gpus": [0], "done": ..., "per_s": ...}
```

`start_whisper.sh` starts one `whisper_server.py` per GPU on ports 8091-8098, behind `lb.py` on port 8090. `lb.py`
checks the processes every 5 s and skips one that is down.

- **One process per GPU**, not one for all GPUs: a single process tops out near 9 takes/s, because its audio
  preparation is Python on the CPU. With 8 processes it does about 63-80 takes/s.
- **4 CPU threads per process** (`OMP_NUM_THREADS`, `cpu_threads`). Without the limit one process used 57 cores.

Settings: `BASE` (8090), `GPUS` (0,...,7), `PER` (2 workers per process), `PY` (python of the Whisper venv).

### 5. Prepare the jobs

```bash
python3 -I prep_render_test.py <dialogues part dir> <scripts part dir> <out dir> <n calls> <server list or none>
```

This picks n passed calls round-robin over the scenarios and voices them with the rules of `make_samples.py`:

- voices rated "good" with no tags and no noise in `sies_voice_reviews.csv`, M851 and M348 skipped;
- gender and role match; F751 and F7 never as agents;
- the customer never gets the agent's voice or one from the same sound-alike group;
- the least-used voice first.

It writes `<out>/input/<call>/<call>.json`, `personas.json`, `voices.json` and `jobs.tsv` (call, agent voice,
customer voice, url).

### 6. Render

```bash
docker run -d --label owner=<you> --name dhruv.patil-render --network host -v $ROOT:$ROOT -v /fsx:/fsx \
  -e PAUSE_TAKES=8 -e PROSODY=1 -e WHISPER_URL=http://127.0.0.1:8090 -e CHOOSE_PROCS=4 -e OMP_NUM_THREADS=2 \
  -e PYTHONPATH=/fsx/<team folder>/_pylib \
  pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel $ROOT/venv/bin/python <this folder>/render_queue.py \
    <out>/jobs.tsv <out>/input <out>/personas.json <render dir> \
    --servers $(seq -s, -f 'http://127.0.0.1:80%g' 20 27) --per-server 16 --workers 32
docker logs -f dhruv.patil-render    # every minute: calls done, audio hours, h/h overall and over the last 10 min
```

Output for each call: `<render dir>/audio/<call>/` with `dialogue.json`, `dialogue.wav` (stereo), `dialogue_mono.wav`
and `timeline.json`.

`render_queue.py` skips calls that already have a `dialogue.wav`, so a restart continues where it stopped. A failed
call is tried once more on another server.

| Setting | Value | Meaning |
|---|---|---|
| `PAUSE_TAKES` | 8 | takes per line that the original voices more than once |
| `PROSODY` | 1 | run the comma, Hello and read-back prosody rules |
| `WHISPER_URL` | `http://127.0.0.1:8090` | where Whisper runs (several URLs separated by commas). **Unset = the original CPU Whisper.** |
| `CHOOSE_PROCS` | 4 | processes per take picker (now light: Praat pitch only, words come from the service) |
| `--per-server` | 16 | calls in flight per Drama 3 server (128 per node) |
| `--workers` | 32 | voicing requests at once per call |

## Checking it is healthy

- `nvidia-smi`: all 8 GPUs at 85-100% and about 70-72 GB used.
  A GPU at 0% in the middle of a run means its Whisper process died: `curl localhost:809<g+1>/health` and the logs
  in `/tmp/whisper_<port>.log` inside the Whisper container.
- CPU load about 60-90 on 192 cores. With the original CPU Whisper it was about 3,800.
- Drama 3 queue: `curl -s localhost:8020/metrics | grep -E 'num_requests_(running|waiting)'`.

## Files changed from the original render

| File | Change |
|---|---|
| `choose_takes.py` | with `WHISPER_URL`, words come from the service (`whisper_client.py`); otherwise as before |
| `comma_rule.py` | the same, for the lines voiced once |
| `whisper_server.py`, `whisper_client.py`, `start_whisper.sh`, `lb.py` | new: the Whisper service |
| `render_queue.py` | new: streaming driver |
| `fish_omni_bfsi.yaml` | new: Drama 3 config |
| `prep_render_test.py`, `run_render_test.sh` | new: test job prep, and the all-at-once test runner used for the benchmarks |
| `make_fast_copy.py` | rebuilds this folder from the original: copies it and applies only the two Whisper edits, checking each edit matches exactly once |
| `in_container.sh`, `dialogues_to_audio.py` | node address replaced by a setting or a placeholder for this public copy (as in `tts_render_priti/`) |
| `requirements_fast.txt`, `sies_voice_reviews.csv` | new: requirements of this path, and a copy of the voice ratings |

## Planned, not built yet

- One shared queue on fsx for many nodes (a node claims a call before rendering it), so nodes can join and drop.
- Upload of each finished call to S3, then deletion of the local copy.
- More speed: batching Whisper so it takes less GPU time, and Whisper in float16. Each is to be kept only if it gives
  the same scores.
