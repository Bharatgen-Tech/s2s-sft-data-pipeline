# sft_data_dhruv: end-to-end spoken SFT data generation

Multi-domain, persona-conditioned two-speaker dialogues for a duplex speech model, following
Moshi §4.3 and PersonaPlex §3. Plan doc: "Spoken SFT data generation plan" (claude.ai artifact).

```
seed (code)  ->  text (gpt-oss: role context / context -> transcript -> rule checks -> judge, retries)
             ->  audio (Fish Drama-3 via insurance_gen renderer, gender-matched voice pools, TTS speed QC)
             ->  package (system prompt + agent voice prompt + meta + final checks)  ->  upload (manual)
```

## Run

Code lives here on /fsx; all data goes to nvme (`/nvme/dhruv.patil_sft/...`).

```bash
cd /fsx/speech_data/team_folders/dhruv.patil/sft_data_dhruv
RUN=/nvme/dhruv.patil_sft/runs/pilot \
PLAN="T1_service:200 T2_knowledge:50 T3_qa:50 T4_style:30 T5_robust:30 T6_math:20 T7_safety:10 T8_identity:10" \
DOMAINS=telecom,banking,ecommerce \
bash run_pipeline.sh
```

| Env | Default | Meaning |
| --- | --- | --- |
| `STAGES` | `seed,text,audio,package` | Subset to run; every stage skips finished samples, so re-running resumes |
| `LLM_URL`, `LLM_MODEL`, `LLM_WORKERS` | `http://127.0.0.1:8000/v1`, `openai/gpt-oss-120b`, 32 | Text generation server |
| `FISH`, `RENDER_WORKERS` | `http://127.0.0.1:8020,http://127.0.0.1:8023`, 16 | Fish Drama-3 servers (unhealthy ones are skipped) |
| `PERSONAS` | `/nvme/dhruv.patil_sft/personas/pool_en_IN.jsonl` | Customer persona pool |
| `SEED` | 0 | Random seed for sampling |

Upload after checking `$RUN/final/report.json` (samples in `bad.json` are skipped):

```bash
RUN=/nvme/dhruv.patil_sft/runs/pilot DEST=s3://<bucket>/<prefix>/pilot bash upload.sh
```

## Output: one folder per sample, `$RUN/final/<track>/<id>/`

| File | Contents |
| --- | --- |
| `dialogue.wav` | Stereo 24 kHz: user/customer left (S1), agent right (S2), overlaps and backchannels kept |
| `dialogue_mono.wav` | Mono mix |
| `timeline.json` | Per utterance: speaker, text with delivery tags, kind, start/end seconds, voice id |
| `system_prompt.json` | Role prompt text (PersonaPlex text prompt) + `voice_prompt.wav` + agent voice id |
| `voice_prompt.wav` | Reference clip of the agent's voice (a different recording than the dialogue) |
| `meta.json` | Track, domain, scenario, arc, persona, transcript, generator, judge verdict, voices, duration, QC; `reserved.thinking` / `reserved.tool_calls` for later phases |

## Tracks (`configs/tracks.yaml`)

| Track | Source | Agent role prompt |
| --- | --- | --- |
| T1_service | PersonaPlex service scenarios: domain -> scenario -> role context -> call | Generated role context per call |
| T2_knowledge | Moshi: context paragraph -> 2-sentence summary -> conversation | `configs/assistant.yaml` role |
| T3_qa | PersonaPlex two-turn QA | Fixed teacher role |
| T4_style | Moshi voice/style requests and roleplay situations | Assistant role |
| T5_robust | Misheard, false premise, unfulfillable, rude, out of scope, unknown | Role context (service traps) or assistant role |
| T6_math | Basic math, grammar, trivia in spoken form | Assistant role |
| T7_safety | Unsafe request -> refusal with safe alternative | Assistant role |
| T8_identity | Questions about the assistant | Assistant role, answers from `identity_facts` |

## Configs

- `configs/domains/*.yaml`: one file per domain (companies, products and rules, scenarios, random fact slots, persona filter). Add a domain by adding a file.
- `configs/tracks.yaml`: tracks, emotional arcs P1-P8, temperaments, robustness types, style/QA/math/safety lists.
- `configs/assistant.yaml`: assistant name and identity facts. **Placeholders (name "Aria")**: set the real values before scaling.
- `configs/names.yaml`: agent first names by gender.
- `configs/voice_pools.env`: gender voice pools (SIES + Spont, 19 glitchy voices removed), from the BFSI run.

## Checks

1. Rule checks (`sft/checks.py`): two speakers, agent first in service calls, no digits/symbols/markdown/URLs, utterance length, backchannel <= 3 words, honorifics match genders, pause range. Mislabelled backchannels/continuations are relabelled as turns instead of rejected.
2. LLM judge (`prompts.judge`, reasoning effort medium): service tracks fail on ANY fact not in the role context; other tracks fail on wrong facts or invented phone numbers/websites; intent/arc followed; naturalness >= 3; speakable. Failed drafts are regenerated with the issues fed back (2 retries), then dropped to `text/_failed/`.
3. TTS QC (renderer): words per second 1.4-4.9 per utterance, up to 4 re-renders.
4. Final checks (`sft/package.py`): files present, distinct voices, voice gender = persona gender, utterance count, speed glitches, voice prompt present.

## Personas

`sft/personas.py` builds the pool from Nemotron-Personas-India (CC BY 4.0) parquet files downloaded to
`/nvme/dhruv.patil_personas/` (3 of 11 en_IN files so far, 113k usable personas). It needs pyarrow:
`PYTHONPATH=/nvme/dhruv.patil_personas/pylib`. The pool follows the census (68% rural, 33% illiterate), so each
domain's `persona_filter` excludes low-literacy personas and raises the urban share.

## Known limits

- T2 context paragraphs are written by gpt-oss (`context_source: llm` in meta), not real Wikipedia/StackExchange as in Moshi.
- Voice pool is 212 unique voices; PersonaPlex used about 26k. `voice_prompt.wav` is the same reference clip used for cloning.
- Audio is rendered turn by turn and stitched (no joint two-speaker TTS).
- First end-to-end test (2026-12-15, `/nvme/dhruv.patil_sft/runs/e2e_test`): 15/15 samples packaged across all 8 tracks, 0.26 h, 0 QC failures. Text ran at about 30-40 samples/min with 8-12 workers on the shared gpt-oss.
