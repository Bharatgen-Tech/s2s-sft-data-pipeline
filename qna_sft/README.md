# SFT Q&A text (S3) -> spoken-form + emotion tags -> Drama 3 audio

One command turns SFT question/answer rows from S3 into audio (stereo + mono) and keeps every text stage next to it.

```
python3 sft_qna_pipeline.py --dataset 17B-general_reasoning-long --split train --limit 100 --out s3://<bucket>/<prefix>
```

Input (default, no download of the 17 GB file): `s3://bgen-posttraining-team/vijay/sft_scripts/sft_scripts/Data/exp_v1b_V1_ThinkDataNRL/per_dataset/<dataset>/<split>/raw_clean.jsonl`
Datasets: `17B-general_reasoning-long`, `17B-ortho_tasks-long`, `1b_bgen_reasoning-long`, `1b_bgen_1b-long`; splits `train` / `test`.

## Options you will use
| option | meaning |
|---|---|
| `--limit N` | number of dialogues WITH audio to produce (default 20) |
| `--out` | local folder or `s3://...` (S3 output is uploaded batch by batch; re-run the same command to resume) |
| `--sample random\|first` | random rows via ranged S3 reads (default) or from the top of the file; `--seed` |
| `--max-words N` | drop rows whose question or answer is longer than N words (0 = no limit, default) |
| `--question-style rewrite\|normalize` | rewrite = question turned into how a person asks it aloud; normalize = same words in spoken form |
| `--density start\|change\|every` | emotion tags in the answer: first sentence / at tone shifts (default) / every sentence |
| `--servers url:http://host:8191,http://host:8192` | Drama 3 servers (default `url:http://127.0.0.1:8023`) |
| `--llm-url` | gpt-oss endpoint (default `http://localhost:8000/v1/chat/completions`) |
| `--no-audio` | text stages only |

## Output per dialogue: `<out>/<dataset>/<split>/<id>/`
- `1_source.json`  original user + assistant messages, untouched, **including the `<think>` reasoning**
- `2_filtered.json`  cleaned question and answer (markdown removed), the thinking kept separately, filter result and reasons
- `3_normalized.json`  spoken question and answer (numbers, maths, symbols in words), checks, status
- `4_final_input.json`  exactly what the TTS got, with `[emotion tags]`
- `dialogue.wav` (stereo: user left, assistant right), `dialogue_mono.wav`, `timeline.json` (per-turn text, tags, times, voices)

Per dataset/split: `index.jsonl` (every row read, with status and reason), `manifest.csv`, `summary.json` (counts, hours). Rows that are filtered out (code, non-English, normalisation failed, over `--max-words`) keep texts 1-3 and have no audio.
The thinking is never spoken.

## Requirements
gpt-oss reachable at `--llm-url`; Drama 3 servers at `--servers`; `aws` CLI with access to the source and output buckets; a python with numpy/soundfile/scipy/requests for the renderer (`--python`). Voices: `voice_pools.env` (gender-matched, bad voices removed). Needs `insurance_gen/dialogues_to_audio.py` and `leadin.py` from the same folder tree.

## Text generation at scale: large text-only runs on many GPUs (`--no-audio`)
- `--llm-url-file servers.txt`: server URLs (one per line), re-read every minute; each request goes to the server with the fewest requests in flight; a server that refuses connections is skipped for 60 s.
- Text-only runs to a local folder stream rows (no batches): `--rows-per-server` (default 350) rows in flight per server, summed over shards.
- `--shard K/N`: N worker processes split the source rows by row number (`row % N == K`); each writes `index.pKofN.jsonl`, ids `..._r<row>`; resume skips rows in any `index*.jsonl`. One Python process is CPU-bound at ~40 rows/s, so use ~12 shards.
- `elastic/add_gptoss_node.sh <host>`: start gpt-oss-120b (one vLLM server per free GPU, weights from /fsx/opensource-models), test each, add to the server list. `elastic/remove_gptoss_node.sh <host>`: take it out and free the GPUs. No worker restarts.
- `elastic/run_sharded.sh <dataset> <split> [N]`: start or resume N workers. `elastic/free_gpus_when_done.sh`: detached watcher that removes the gpt-oss containers on all listed nodes when every worker log ends with PIPELINE_DONE.
- `export_text_jsonl.py <out> <export>`: one JSONL per dataset/split with the original text, spoken text, tagged text, utterances and pauses (merges all shard index files).
- Measured: 40 H100s (5 nodes) + 12 workers, about 130 rows/s; 4.8M general_reasoning rows in about 10 h.

Kept rows from the full text run (Dec 2026): general_reasoning 2,688,983; ortho_tasks 100,585; bgen_reasoning 22,512; bgen_1b 11,383 (about 2.82M).

## Bulk audio for the text rows, rendered in parallel on the GPU nodes (`render_remote.py`)
Turns the kept text rows (`<root>/<dataset>/<split>/<id>/4_final_input.json`) into audio and uploads it to `s3://bg-speech-data/admin/Text-QnA/<dataset>/<split>/<id>/`.

```
nohup python3 render_remote.py --chunk 500 --per-node 2 --mix-per-node 2 > qna_render/remote_nohup.log &
```

How it works:
- This host only prepares text. All rows of all datasets/splits go into one queue of chunks (small datasets first). Each chunk is a tar of the TTS input (`src/<id>.json`) and `meta.jsonl` (the original row, kept for `dialogue.json`).
- Each GPU node in the live Drama 3 list (`drama3_servers.txt`) gets its own chunks, and everything else happens on that node:
  - **GPU stage**: `render/remote_chunk.py --step tts` in a throw-away container, using only that node's 8 Drama 3 servers. `--per-node` chunks run at once.
  - **CPU stage**: `--step mix`, a separate queue per node, so the next chunk's TTS never waits for it. Adds student backchannels on the node's CPUs (`mix_backchannels.py`, one thread per mixer) and writes `dialogue.json`.
  - Then `aws s3 sync` from the node, and the chunk is deleted from the node's NVMe (`/opt/dlami/nvme/dhruv.patil/qna/chunks`).
  - A node without working S3 credentials has its finished chunk copied to this host and uploaded from here.
- Code and backchannel banks are copied to each node once (`/opt/dlami/nvme/dhruv.patil/qna/code`).
- Nodes join and leave with the server list. A node that fails (servers gone, copy or upload error) puts its chunk back in the queue.
- Resumable: uploaded ids are appended to `<work>/done/<dataset>__<split>.txt` and skipped next time.
- Test without uploading: `--only-node <ip> --limit 60 --chunk 30 --no-upload --work <test dir>`.
- `render_full.py` is the older single-host version (TTS on the cluster, mixing on this host). Its CPU became the bottleneck. It shares the same `done/` files; never run both at once.
- Measured with 56 GPUs (7 nodes): GPU utilisation about 86%, about 2,970 h of audio per hour (about 144k conversations per hour). Per 500-row chunk: about 150 s TTS, 3–7 s mixing.

Drama 3 servers on more GPUs:
- `elastic/add_drama3_node.sh <host> [gpus]`: copies the venv and weights to the node's NVMe, starts one server per free GPU (`dhruv.patil-drama3-<gpu>`, port 8200+gpu), tests each, and adds it to the list.
- `elastic/remove_drama3_node.sh <host> [gpus]`: takes it out of the list, waits for in-flight requests, and removes the containers.

Render-time fixes, applied to every row before TTS (defined in `sft_qna_pipeline.py`):

| Fix | What it does |
|---|---|
| `vary_hold` | Thinking of 500+ words: sometimes starts with a holding phrase ("Give me a second.", "Let me think this through.") and a longer pause |
| `merge_stub_pieces` | No cut-off 1–3 word pieces (e.g. "let x be the price" joined to its sentence) |
| `fix_mid_checkins` / `vary_checkin` | "Does that make sense?" varied or dropped; when kept, the student always answers (yes / yeah / got it ...), also mid-answer |
| `vary_opener` | Varied "Good question." opener; removed mid-answer |
| `dedupe_cue` | No repeated cue word |
| `to_rupees` | Dollars become rupees (skipped when another currency or a conversion appears) |

Backchannels (`render/mix_backchannels.py --placement pause --diverse`):
- Only in the teacher's pauses after a complete sentence, never over speech or before a question.
- The word fits the moment: setup gets okay / mm-hmm, a result gets got it / right / I see, a surprise gets oh.
- Rate, gain, spacing and timing are drawn per conversation, so there is no fixed pattern.
- Clips come from per-voice banks rendered in the student's own voice (`banks/bank_<voice>`, phrases in `bank_phrases.json`).
- Voices: `voice_pools_moderate.env` (moderate pace, clear audio).

Output per conversation:
- `dialogue.wav`: stereo, student (S1) left, teacher (S2) right.
- `dialogue_mono.wav`
- `dialogue.json`:
  - the original messages, question, **thinking as it was**, and answer
  - our spoken question and answer
  - the exact TTS input
  - voices (id, gender, age group, accent, role, channel)
  - every turn and backchannel with start/end seconds on the final audio
  - backchannel settings and the fixes applied

## Quality checks in the rewrite
Point of view kept (no "You are Param"); invented multiple-choice options rejected; "does that make sense?" only as the last sentence; questions over 120 words shortened; few-shot dumps (`packed_examples`) excluded; fillers never replace an article.

## Metrics (`metrics/`)
`run_dm.py` / `vad_metrics.py`: turn-taking metrics (Vansh's duplex_metrics) on renderer timelines / on audio with energy VAD; `text_timestamps_metrics.py`: the same from text-estimated timestamps; `sumfeat.py` + `vm_env.sh`: Vedant's feature-DB metrics on rendered clips.
