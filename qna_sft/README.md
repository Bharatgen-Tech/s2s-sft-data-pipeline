# SFT Q&A: S3 text -> spoken form + emotion tags -> Drama 3 audio  (branch `qna-sft-pipeline`)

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
gpt-oss reachable at `--llm-url`; Drama 3 servers at `--servers`; `aws` CLI with access to the source and output buckets; a python with numpy/soundfile/scipy/requests for the renderer (`--python`). Voices: `../configs/voice_pools.env` (gender-matched, bad voices removed). Set `INS=<insurance_gen folder>` (needs `dialogues_to_audio.py`, `leadin.py`, `drama3_render.py`, `reassemble.py`, `voice_registry.jsonl`).
