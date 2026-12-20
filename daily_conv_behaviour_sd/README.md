# Daily_conv-Behaviour_SD: Indian English duplex dialogues from Behavior-SD

This folder turns the 108,174 English two-person dialogues of
[Behavior-SD](https://huggingface.co/datasets/yhytoto12/behavior-sd) into Indian English two-channel
conversations. They use Indian names, cities and everyday details, have Indian-accented voices, and keep
natural backchannels and barge-ins. Each dialogue becomes a two-channel FLAC, a timeline of every turn,
backchannel and barge-in, and a script with its plan, emotions and voices.

This README is the setup doc for the **optimised two-node run** (20 Dec 2026). It covers what runs where,
the commands to start each part, and how to monitor and tune it.

## Contents

- [Pipeline](#pipeline)
- [Optimised setup across two nodes](#optimised-setup-across-two-nodes)
- [Requirements](#requirements)
- [Running it, step by step](#running-it-step-by-step)
- [Monitoring](#monitoring)
- [Tuning](#tuning)
- [Output format](#output-format)
- [Metrics](#metrics)
- [Troubleshooting](#troubleshooting)
- [Files](#files)

## Pipeline

```
Behavior-SD json -> plan.py -> gen3.py -> bsd_pipeline.py text -> bsd_pipeline.py audio -> upload_loop.sh -> S3
                    (CPU)      (gpt-oss)  voices, backchannels,   Drama 3 speech, barge-ins,
                                          emotions (gpt-oss)      timing, denoise (Drama 3 +
                                                                  gpt-oss + Whisper on CPU)
```

| Stage | Script | What it does |
| --- | --- | --- |
| Plan | `plan.py`, `pools.py` | Uses spaCy to find entities, then plans every Indian detail in code: names for each speaker (304 names over 10 regions), a city (77), swaps for Western items, 1–2 everyday details, and the code-switch mode (pure English, or English with Indian terms). The least-used option goes first. |
| Rewrite | `gen3.py` | gpt-oss rewrites the dialogue in Indian English to the plan. A rule checker covers names, structure, length, Indian-word limits, no Hindi sentences, “bas” only as an exclamation, and distance from the source. It gets up to 3 tries with feedback, and about 4.5% fail. |
| Script | `bsd_pipeline.py text` → `bc_llm.py`, `anchor_llm.py`, `emo_llm.py` | Picks a voice for each speaker: same gender, natural pace 2.3–2.8 words/s (99 SIES/Svarah voices), the region's accent when that voice isn't already used more than ~20% above average, otherwise the least-used voice. Counts are seeded from existing scripts, so the balance holds across restarts. `revoice.py` re-picks voices for scripts not yet rendered. Backchannels are chosen in context, each with a tone and anchored to the words it reacts to. Emotions are set for the whole conversation with a level (low/medium/high). |
| Speech | `render3.py` | Drama 3 voices each line with an emotion direction. Long turns are voiced in pieces with pauses. Backchannels are short and soft, placed in the first pause of at least 0.22 s after their anchor words. |
| Barge-ins | `barge.py` | A cut-off line is extended past the cut by gpt-oss, Whisper finds the cut word, and the speaker keeps going 0.3–0.45 s over the interrupter before stopping. A trailing line instead gets a thinking pause, then a restart that is cut into. |
| Timing and mix | `relayout.py` | Gaps of 0.15–0.9 s, about one barge-in a minute at most, and backchannels 8 dB below the listener's speech. |
| Denoise | `denoise_full.py` | Stationary denoise on each channel. Nothing is added (no room tone). |
| Save | `bsd_pipeline.py audio` | Writes `dialogue_stereo.flac` (16-bit), `timeline.json` and `script.json`. |
| Upload | `upload_loop.sh` | Pulls finished dialogues from both nodes, then deletes the FLAC on the node (`timeline.json` and `script.json` stay as done markers). It runs `aws s3 mv` to `s3://bg-speech-data/admin/Daily_conv-Behaviour_SD/<id[:4]>/<id>/`. |

Every stage watches the previous stage's output folder and skips work that is already done. Files are
written atomically, so all stages run at once and any of them can be restarted at any time without losing
work.

## Optimised setup across two nodes

| Machine | GPUs | Containers / processes |
| --- | --- | --- |
| **Node A** (`10.20.238.24`, 8×80 GB) | 4 × gpt-oss-120b, TP=2 (ports 8100–8103) | `dhruv.patil-bsd-gen` (rewrite, 240 workers), `dhruv.patil-bsd-text` (script, 128 workers), `dhruv.patil-bsd-audio` (audio shard 0/2, even ids), `push_scripts.sh` (host shell) |
| **Node B** (`10.20.235.133`, 8×80 GB) | 4 × Drama 3 (GPUs 0–3, ports 8200–8203) and 2 × gpt-oss-120b, TP=2 (GPUs 4–5 and 6–7, ports 8104–8105) | `dhruv.patil-bsd-audio` (audio shard 1/2, odd ids) |
| **Control machine** | none | `plan.py`, `sync_plans.sh`, `upload_loop.sh` (the nodes' own S3 credentials don't work) |

Why it is laid out this way:

- **gpt-oss is the main cost.** Every dialogue needs it for the rewrite (up to 3 tries), backchannels,
  anchors, emotions and barge-in continuations. The first layout (4 gpt-oss, 8 Drama 3) had all gpt-oss
  GPUs at 100% while most Drama 3 GPUs sat idle. Moving 4 GPUs to two more gpt-oss servers took rewrites
  from about 4,300 to about 8,400 an hour.
- **Audio is CPU-heavy as well as GPU-heavy.** Whisper (for barge-ins), denoising and resampling run on
  CPU. With all audio on node A its CPUs were about 90% busy. Splitting audio by id parity (`--shard 0/2`
  on A, `--shard 1/2` on B) halves that and uses B's idle CPUs. `push_scripts.sh` copies the odd-numbered
  scripts to B.
- **Audio parallelism is latency-bound.** Each dialogue goes through several sequential steps, so the
  Drama 3 GPUs stayed 35–70% busy at 12 workers per server. 20 workers per server (80 per node) keeps them
  fuller.
- All gpt-oss URLs are given to every job (`LLM_URLS`, comma-separated), and each request picks one at
  random.

Measured on 20 Dec 2026, about 80 s of audio per dialogue:

| Layout | Rewrites / h | Audio / h | Time for 108k |
| --- | --- | --- | --- |
| 4 gpt-oss + 8 Drama 3, audio on A, 8 workers/server | ~4,300 | ~4,500 | ~25 h |
| 6 gpt-oss + 4 Drama 3, audio split, 12 workers/server | ~8,400 | ~6,200 (now the limit) | ~17 h |
| same, 20 workers/server | ~8,500 | ~6,750 (first 10 min after restart) | ~12 h for the remainder |

## Requirements

- **Two 8-GPU nodes** (80 GB GPUs), with docker and passwordless ssh from the control machine to both
  nodes and from node A to node B.
- **Images:**
  - `vllm/vllm-openai:latest` for gpt-oss.
  - `pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel` plus the Drama 3 venv for Drama 3 (see `launch_servers.sh`).
  - The pipeline image built from `Dockerfile`:
    ```bash
    docker build -t dhruv.patil-bsd:1 daily_conv_behaviour_sd
    ```
- **Weights:**
  - gpt-oss-120b HF cache (61 GB). Copy it between nodes with `tar | ssh` rather than downloading again.
  - Drama 3 venv + HF cache.
  - faster-whisper large-v3: read from the team HF cache on `/fsx`, or set `WHISPER_DIR`.
- **Data:**
  - Behavior-SD as one json per dialogue: `behavior_sd_json/{train,validation,test}/<id[:4]>/<id>.json` (942 MB). Copy it to every node that runs audio; the renderer reads the original timing.
  - `voice_registry.jsonl` (voice ids and reference audio paths, on `/fsx`).
  - `pace_all.json` (words per second for each voice, included here).
- **Control machine:**
  - spaCy with `en_core_web_sm`, for the planner.
  - The `aws` CLI with write access to the bucket.

## Running it, step by step

The paths below are the ones used in this run. Set `WORK_DIR`, `REMOTE_DIR`, `LOCAL_DIR`, `NODE_A`, `NODE_B`
and `NODES` to override them in the shell scripts.

```bash
W=/opt/dlami/nvme/dhruv.patil/bsd_full          # work dir on both nodes
# W/code  = this folder's code/,  W/behavior_sd_json = source dialogues
```

**1. Model servers.** Run this on each node:

```bash
# node A
bash code/launch_servers.sh gptoss 8100 0,1 2,3 4,5 6,7
# node B
bash code/launch_servers.sh drama3 8200 0 1 2 3
bash code/launch_servers.sh gptoss 8104 4,5 6,7
```

Wait until each one answers:

```bash
curl -s localhost:<port>/v1/models
```

gpt-oss takes about 4 minutes to load.

**2. Plan.** Run this on the control machine. It takes about 4 hours for 108k on CPU, and the other stages
start on the partial file.

```bash
cd code
nohup env PYTHONPATH=<spacy dir> python3 plan.py <local>/plans_all.jsonl --n 1000000 --seed 1 \
  --root <local>/behavior_sd_json > <local>/plan.log 2>&1 &
nohup bash sync_plans.sh $! <local>/plans_all.jsonl > <local>/sync_plans.log 2>&1 &
```

**3. Rewrite and script.** Run this on node A:

```bash
U=http://127.0.0.1:8100/v1/chat/completions,http://127.0.0.1:8101/v1/chat/completions,http://127.0.0.1:8102/v1/chat/completions,http://127.0.0.1:8103/v1/chat/completions,http://<nodeB>:8104/v1/chat/completions,http://<nodeB>:8105/v1/chat/completions
MNT="-v $W:/w -v $W/behavior_sd_json:/nvme/dhruv.patil_domains/open_dialog/behavior_sd_json:ro"
docker run -d --name dhruv.patil-bsd-gen  --label owner=dhruv.patil --network host -e LLM_URLS=$U -e GEN_WORKERS=240 $MNT \
  dhruv.patil-bsd:1 bash /w/code/gen_loop.sh
docker run -d --name dhruv.patil-bsd-text --label owner=dhruv.patil --network host -e LLM_URLS=$U $MNT \
  dhruv.patil-bsd:1 python -I /w/code/bsd_pipeline.py text --gen /w/gen --scripts /w/scripts --pace /w/code/pace_all.json --workers 128
```

The source path is mounted at the same place it had on the control machine, because the plans refer to it.

**4. Audio.** Both nodes use the same `drama3_servers.txt`, with one URL per line, for example
`http://<nodeB>:8200`.

```bash
REG=/fsx/speech_data/team_folders/dhruv.patil/sft-data/scripts/sft_qna_pipeline/render/voice_registry.jsonl
AUD="python -I /w/code/bsd_pipeline.py audio --scripts /w/scripts --audio /w/audio --registry $REG --servers /w/drama3_servers.txt --per-server 20"
# node A: even ids, uses node A's gpt-oss for barge-in continuations
docker run -d --name dhruv.patil-bsd-audio --label owner=dhruv.patil --network host --cpus 170 \
  -e TMPDIR=/w/tmp -e ASR_THREADS=3 -e LLM_URLS=<the 4 node-A URLs> -v /fsx/speech_data:/fsx/speech_data:ro $MNT \
  dhruv.patil-bsd:1 $AUD --shard 0/2
nohup bash $W/code/push_scripts.sh > $W/push_scripts.log 2>&1 &      # node A host shell: feeds node B
# node B: odd ids
docker run -d --name dhruv.patil-bsd-audio --label owner=dhruv.patil --network host --cpus 150 \
  -e TMPDIR=/w/tmp -e ASR_THREADS=3 -e LLM_URLS=<all 6 URLs> -v /fsx/speech_data:/fsx/speech_data:ro $MNT \
  dhruv.patil-bsd:1 $AUD --shard 1/2
```

**5. Upload.** Run this on the control machine:

```bash
nohup bash code/upload_loop.sh >> <local>/upload.log 2>&1 &
```

Each stage stops by itself once the stage before it is finished, in this order: `plans.DONE` → `gen/DONE` → `scripts/DONE` → upload.

**6. After the run**

```bash
python3 -I code/fix_timelines.py          # safe to rerun; only for dialogues rendered before the direction-tag fix
python3 code/metrics_run.py ...           # Vansh's and Vedant's metrics on a sample (see the script header)
```

## Monitoring

```bash
# progress (node A; on node B count its own audio dir)
B=/opt/dlami/nvme/dhruv.patil/bsd_full
echo gen $(ls $B/gen|wc -l) scripts $(ls $B/scripts|wc -l) audio $(find $B/audio -mindepth 2 -maxdepth 2 -type d|wc -l)
docker logs --tail 2 dhruv.patil-bsd-text      # {'ok','skip','error'}, rate per hour, in flight
docker logs --tail 2 dhruv.patil-bsd-audio     # also hours of audio so far
docker logs dhruv.patil-bsd-gen 2>&1 | tail    # per dialogue: tries, seconds, ok
docker logs dhruv.patil-bsd-text 2>&1 | grep ERR
nvidia-smi --query-gpu=index,utilization.gpu --format=csv,noheader; top -bn1 | sed -n 3p
tail <local>/upload.log
```

The rewrite log is `gen/log.jsonl`, with one line per dialogue and `ok` false when it failed after 3 tries.

## Tuning

Find the slow stage by comparing its count with the one before it. A growing gap means that stage is the
limit.

- **Rewrite is slow and the gpt-oss GPUs are at 100%:** move Drama 3 GPUs to gpt-oss in pairs, then add the
  new URLs to `LLM_URLS` and restart the gen and text containers. Finished work is skipped.
- **Audio is slow and the Drama 3 GPUs are under 80%:** raise `--per-server` and recreate the audio
  containers (in-flight dialogues are simply redone).
- **Audio is slow and the Drama 3 GPUs are near 100%:** move a gpt-oss pair back to two Drama 3 servers.
- **Audio is slow and the CPU is near 100%:** lower `ASR_THREADS`, or move more audio to the other node with
  a different shard split.
- **A rough balance:** one gpt-oss server (2 GPUs) gives about 1,400 rewrites an hour, and one Drama 3 GPU
  gives about 1,500 dialogues an hour when kept busy.

## Output format

`Daily_conv-Behaviour_SD/<first 4 digits of id>/<id>/`

| File | Contents |
| --- | --- |
| `dialogue_stereo.flac` | Two channels, one speaker each (left = first speaker), 16-bit, denoised, about 80 s / 1.5 MB. Mono is `mean` of the two channels. |
| `timeline.json` | `channels` (left/right speaker), `speakers` (voice, gender, words/s, accent, original Behavior-SD name), `duration_s`, and `timeline`, a list of events (`kind` turn/backchannel, `speaker`, `start`, `end`, `text`, `direction` = the Drama 3 voice direction, `interrupt`). |
| `script.json` | `source` (Behavior-SD file), `narrative` (one-line scene), `code_switch`, `city`, `speakers`, and `utterances` (`sp`, `emo` as `emotion\|level`, `interrupt`, `text`, `bc`: backchannels with `text`, `emo`, `after` anchor words). |

## Metrics

On 300 rendered dialogues (`metrics_run.py`; results in
`sft-data/docs/bsd_indianise_metrics/` on `/fsx`), median per dialogue:

| | Ours | Behavior-SD |
| --- | --- | --- |
| Length | 80 s | 71 s |
| Words per minute | 142 | 161 |
| Speaker changes per minute | 6.7 | 7.7 |
| Backchannels per minute | 1.5 | 3.9 |
| Barge-ins per minute (mean) | 0.4 | 1.7 |
| Overlapping speaker changes | 0% (mean 5%) | 22% |
| Gap before reply, p50 / p90 | 0.43 / 0.68 s | 0.35 / 0.59 s |
| Overlap share / silence share | 2.1% / 8% | 4.5% / 4% |
| Quieter speaker's talk share | 40% | 41% |

Vedant's quality checks pass the single-speaker test on every channel. His speech-ratio and SNR gate is
built for monologues and reads low on single channels of a dialogue, so don't use it as-is to filter
duplex data.

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `IndexError` in `bc_llm.py` (about 0.1%) | The rewrite gave both speakers the same name. The dialogue is skipped; rerun those with a fix if needed. |
| A turn's `text` in `timeline.json` starts with `[... accent ...]` | The dialogue was rendered before the fix. Run `fix_timelines.py`. |
| The upload fails on a node with `InvalidToken` | The nodes' S3 credentials are broken. Run the uploader from the control machine. |
| `scp` not found on a node | Copy with `ssh host "cat > path" < file` or `tar | ssh`. |
| Drama 3 invents long speech for a laugh-only line | Already handled: such lines become “Haha, yes!”. |
| The text stage needs the source path | The plans store the absolute Behavior-SD path, so mount the source at that same path in the containers. |

## Files

`code/`: `plan.py`, `pools.py`, `gen3.py`, `bsd_pipeline.py`, `bc_llm.py`, `anchor_llm.py`, `emo_llm.py`,
`render3.py`, `barge.py`, `relayout.py`, `denoise_full.py`, `metrics_run.py`, `fix_timelines.py`,
`pace_all.json`, `launch_servers.sh`, `gen_loop.sh`, `sync_plans.sh`, `push_scripts.sh`, `upload_loop.sh`.

The listening rounds that shaped these choices, and the full metrics, are on the team page *Duplex data
rubric*, in the tabs “How we built it” and “Pipeline & metrics”.
