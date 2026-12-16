# Audio generation: Drama 3 on the 8xH100 node -> S3

Generates two-speaker conversational audio (S1 left channel, S2 right channel) from text, with cloned Indian-English voices, and uploads it to S3.
Two kinds of input are supported (formats at the end):
1. **Dialogue JSON** (insurance / linguist conversations, with emotion tags and interruptions).
2. **Chat SFT jsonl** (`messages`, e.g. the `exp_v1b_V1_ThinkDataNRL` S3 dataset). User -> S1, assistant -> S2.

Everything is run from this folder (`/fsx/speech_data/team_folders/dhruv.patil/insurance_gen`, also `insurance_gen/` in the `bg-talkforge` repo, branch `dhruv_audio`).

## 0. What you need
- Shell on the node (`ip-10-20-241-38`, 8x H100, p5.48xlarge) as your own user, with `docker` access.
- `aws` CLI on the node with write access to the output bucket (default `s3://bg-speech-data/admin/SFT_data/Part1`) and read access to the source bucket.
- Free local disk on `/nvme` (about 500 GB for env + model + scratch). Everything on `/nvme` is ephemeral: a reboot wipes it.
- Ask the cluster admins to **reserve or drain the node**. Our containers use the GPUs outside Slurm; another user's Slurm job on the same GPUs will clash with ours.
- Licence: Fish Audio Drama 3 output may not be used to train speech/audio models without permission. Keep written confirmation.

## 1. One-time node setup (run in this order)
```
cd /fsx/speech_data/team_folders/dhruv.patil/insurance_gen
bash run_node.sh check      # read-only: docker, GPU runtime, cached image, disk space
bash run_node.sh setup      # env (vllm 0.33.0 + vllm-omni v0.33.0rc1) and 39 GB model into /nvme/dhruv_gen   (~15-25 min)
bash run_node.sh fetch      # only if setup was interrupted: completes/verifies the model download (expect "15 of 15" shards, ~39G)
```
The image `pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel` must already be cached on the node. Env and models live in `/nvme/dhruv_gen`, mounted into the containers. No image is built.

## 2. Start the servers (one container per free GPU)
```
bash run_node.sh serve      # ~5 min; waits until ready; prints "ready GPUs: 0 1 2 3 4 5 6 7"
bash run_node.sh status     # containers dhruv-d3-<gpu>, ports 8020+gpu
bash run_node.sh bench 96   # optional speed test: renders 96 test dialogues over all servers
```
A GPU counts as free when under 2 GB is in use. Containers are named `dhruv-d3-<gpu>`; `stop` removes only those.

## 3. Generate
### 3a. The S3 SFT data -> audio -> S3 (the main job)
```
nohup bash run_node.sh s3all > ~/s3all.out 2>&1 &
```
Runs all four datasets (`1b_bgen_1b-long`, `1b_bgen_reasoning-long`, `17B-ortho_tasks-long`, `17B-general_reasoning-long`), test then train, smallest first, using every live server. Resumable (finished chunks are skipped), retries a failed dataset up to 5 times, stops if all servers are down.
Optional environment variables: `HOURS=<n>` cap per dataset/split, `GR_HOURS=<n>` cap for general_reasoning, `GR_STRIDE=<n>` take every nth row of it, `DEST=s3://...` other output location, `WORKERS`, `CPUS`.

One dataset/split only:
```
bash run_node.sh s3gen <dataset> <test|train> <hours> [stride]      # e.g. bash run_node.sh s3gen 1b_bgen_1b-long test 5
```
How it works (`s3_pipeline.py`): downloads the source jsonl once to `/nvme/dhruv_gen/work`, cuts it into chunks of 400 rows, converts rows to dialogues (`s3_to_dialogues.py`), renders 2 chunks at the same time over all GPUs, assembles stereo audio, runs a speed QC, writes a manifest, uploads, deletes the local chunk.
**Keep `--chunk-rows` at 400 for a given dataset**: chunk numbers identify rows, so changing it breaks resume.

### 3b. Your own dialogue folder (insurance / linguist text) -> audio on the node
```
bash run_node.sh render <dir_with_s*.json> <out_dir>      # renders over all servers, then assembles to <out_dir>_v2
```
Output per dialogue: `<out_dir>_v2/sNNN/dialogue.wav` (stereo), `dialogue_mono.wav`, `timeline.json` (text, `text_sent`, timings, voices, how overlaps were assembled). Per-turn wavs are in `<out_dir>/sNNN/turns/`.
Outputs go to `/nvme`, not `/fsx` (97% full). Copy results with `aws s3 sync`.

### 3c. Linguist scenarios -> LLM writes the dialogue -> audio (for the 10k scenario list)
```
# defaults: LLM_URL=http://10.20.144.213:8001/v1  LLM_MODEL=deepseek-ai/DeepSeek-V4-Flash (run the audio on 10.20.241.38; the check fails fast if the LLM host is unreachable). Any OpenAI-compatible server works; Qwen2.5-7B was too weak (breaks the format rules)
LIMIT=6 CHUNK=3 bash run_node.sh scen /path/Generated_Scenarios /nvme/scen_test          # small test first (a local dest works too)
nohup bash run_node.sh scen /path/Generated_Scenarios s3://bg-speech-data/admin/<folder> > ~/scen.out 2>&1 &
```
The scenario folder can be local or in S3 (`bash run_node.sh scen s3://bg-speech-data/admin/SFT-data/Finance_scenarios ...`; the files are synced to the node's local disk at the start, so new files must be in place before starting).
Per scenario (`BFSI-*.json`, folders called `_failed` skipped): `scenario_to_dialogue.py` sends the whole scenario to the LLM with the prompt in that file (turn count from the beats, spoken-form numbers, vivid inline emotion tags like `[shocked, gasping, fearful, voice trembling]`, strong reaction to bad news), validates the answer and retries up to 3 times; `scenario_pipeline.py` reads the personas (names, ages, agent gender) from the scenario text, converts, renders with `voice_pool_new.jsonl` (24 SIES voices) and `--inline-tags`, assembles, QC, uploads. Chunks of 200 scenarios, resumable (`_DONE`), the LLM stage of the next chunk overlaps with audio rendering. Failed scenarios are listed in the chunk's `failed.json`. Default destination `s3://bg-speech-data/admin/SFT-data/Finance/`, one folder per dialogue number (position in the sorted scenario list): `<NNNNNN>/scenario.json`, `<NNNNNN>/dialogue.json` (LLM text with tags), `<NNNNNN>/audio/{dialogue.wav, dialogue_mono.wav, timeline.json}`; resume markers and per-chunk `manifest.jsonl`/`qc.json`/`failed.json` are in `_meta/chunk_NNNN/`. Do not add/remove scenarios mid-run (numbers shift); use `--number-offset` for a new batch.
Reasoning models spend most of the time thinking (about 70 s per dialogue); set `LLM_WORKERS` as high as the server tolerates (default 48). Keep `CHUNK` fixed for a destination.

## 4. What lands in S3
```
Part1/<dataset>/<split>/chunk_0007/
    manifest.jsonl     one line per dialogue: id, dataset, split, chunk, source_row, turns, words, duration_s, flags
    qc.json  _DONE     _DONE means the whole chunk is uploaded
    s700001/dialogue.wav     stereo 24 kHz, S1 left / S2 right
    s700001/timeline.json    original text, text_sent (what the model got), timings, voices, source_dataset/split/row/file
```
Dialogue ids are `chunk*100000 + n`, so they are unique within a dataset/split; numbers have gaps because rows are skipped (turn over 150 words, non-English, too short).
**Flags** in the manifest: a turn of 6+ words spoken slower than 1.0 or faster than 4.5 words/s (slow voice, long pause, or skipped words). Flagged dialogues are kept, only marked. Roughly 5-7% of dialogues are flagged. Listen before deciding to drop them.
Size is about 330 MB per hour of audio. Do not recursively list the whole bucket; read a chunk's `manifest.jsonl` directly.

## 5. Monitor and stop
```
tail -n 3 ~/s3all.out                                  # chunk lines: "total X h ... audio-h per wall-h"
tail -n 3 /nvme/dhruv_gen/logs/s3gen_<dataset>.log
ls /nvme/dhruv_gen/work/*/                             # chunks currently being processed; render_N.log inside
nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader
pkill -f run_node.sh; pkill -f s3_pipeline.py          # stop the job (uploaded chunks stay)
bash run_node.sh stop                                  # remove the dhruv-d3-* containers
```
Measured: about 38-44x real time per GPU on speech seconds; the node ran about 290 audio h/wall h on a 96-dialogue bench and about 610 audio h/wall h on the full run (short-turn data). Throughput on long-turn or math-heavy data can be lower.

## 6. What the text goes through before the model
- `s3_to_dialogues.py`: removes `<think>...</think>`, strips markdown marks only (not `* _ >` inside math/code), skips non-English rows and any row with a turn over `--max-words` (default 150, the team rule). Multi-turn rows may be longer overall.
- `speech_norm.py` (TTS input only; the stored text is never changed): LaTeX and math to words, Unicode math symbols, rupee amounts with lakh/crore, `no.` -> number, titles and units, camel-case splitting, acronym respellings. Switch off with `--no-norm`.
- `drama3_render.py`: adds `[with a clear Indian English accent]` (plus an emotion direction when the turn has one) to every turn of 3+ words, respells words in `pron_lexicon.json` (e.g. status -> stay-tus), splits turns into chunks of at most 50 words (one generation is capped at ~23 s), tightens pauses, levels loudness.

## 7. Input formats
### 7a. Dialogue JSON (one file per dialogue, named `s*.json`, in one folder)
```json
{
  "ok": true,
  "id": 1,
  "policy_id": "icici-lombard__elevate__wordings",
  "intent": "wants to choose the right sum insured for a family",
  "arc": "curious -> decisive",
  "advisor":  {"name": "Vinoth Rao", "gender": "male", "age": 39},
  "customer": {"name": "Ravi Ran",   "gender": "male", "age": 40},
  "utterances": [
    {"speaker": "S1", "kind": "turn", "text": "Hello, this is Vinoth Rao from ICICI Lombard. How can I assist you today?", "emotion": "calm", "pause_ms": 0},
    {"speaker": "S2", "kind": "turn", "text": "I need some help choosing the right insurance for my family.", "emotion": "curious", "pause_ms": 150},
    {"speaker": "S1", "kind": "backchannel", "text": "Mm-hmm.", "emotion": "neutral", "pause_ms": 100}
  ]
}
```
- Required: `ok` (must be true, otherwise the file is skipped), `id` (integer), `policy_id`, `intent`, `arc` (stored only), `advisor` and `customer` (`name`, `gender` male/female, `age`), and `utterances`.
- Per utterance: `speaker` S1 (advisor/user) or S2 (customer/assistant), `text`, `emotion`, `kind`, `pause_ms` (silence before the turn, ms).
- `kind`: `turn` (normal), `backchannel` (short "mm-hmm", only up to 3 words overlap the other speaker; longer ones are treated as normal turns), `interruption` (starts before the previous speaker finishes; the previous line is cut at a quiet point). If the interrupted line's text already ends with an em dash, its audio is used whole.
- Voices are chosen from `voice_pool.jsonl` (23 voices) by gender and age band, and S1 and S2 always get different voices.
- Accepted `emotion` values (mapped to Drama 3 directions): calm, reassuring, serious, assertive, determined, tense, analytical, angry, impatient, frustrated, annoyed, concerned, worried, sympathetic, sad, embarrassed, happy, grateful, amused, excited, proud, confused, curious, surprised. Anything else (neutral, hopeful, ...) gets only the accent tag. Turns of under 3 words never get an emotion direction. To add or remap tags, edit `DIRECT` in `drama3_render.py`.
- Write numbers, amounts and IDs as people would write them (`Rs. 5,00,000`, `HDFC1234567890`); `speech_norm.py` handles the spoken form.

The linguists' own format (with their emotion-to-conversation mapping) has not been received yet. A converter to the JSON above, with their labels mapped to the emotions listed here, still has to be written.

### 7b. Chat SFT jsonl (S3 datasets): one JSON object per line
```json
{"messages": [{"role": "user", "content": "Are you based on GPT-4?"},
              {"role": "assistant", "content": "<think>...</think>I am Param, developed by BharatGen."}]}
```
Source files are `s3://bgen-posttraining-team/vijay/sft_scripts/sft_scripts/Data/exp_v1b_V1_ThinkDataNRL/per_dataset/<dataset>/<split>/raw_clean.jsonl`. `<think>` blocks are removed from assistant turns before audio. The row must start with a user turn and have at least two turns.

## 8. Troubleshooting (things that actually happened)
- **`docker exec` with piped input does nothing**: needs `-i` (already fixed in `bench`).
- **"Permission denied" deleting work files**: containers must run as your user (`--user`, already set in `s3_pipeline.py`). Old root-owned files: `docker exec dhruv-d3-0 rm -rf /nvme/dhruv_gen/work`.
- **GPUs show 0% for a moment**: normal between chunks; a few chunks in a row with 0% and no new `chunk N:` lines in the log means it is stuck, look at `work/*/chunk_*/render_*.log`.
- **Do not start two copies of `s3all`**: check `ps aux | grep -E "run_node|s3_pipeline" | grep -v grep`.
- **Node setup shows a missing library or git**: the `PRE` line in `run_node.sh` installs `libgl1 libglib2.0-0 git ca-certificates` inside the container.
- **Server out of memory**: a Drama 3 server needs a whole free H100 (about 74 GB); `serve` skips GPUs that other jobs already use.
