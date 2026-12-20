# s2s-sft-data-pipeline

End-to-end generation of **spoken, two-speaker SFT data** for full-duplex speech-to-speech models.
It follows the data recipes of [Moshi](https://arxiv.org/abs/2410.00037) (§4.3, speech-text instruct data) and
[PersonaPlex](https://arxiv.org/abs/2602.06053) (§3, role prompts and voice prompts).

Every sample is a stereo conversation (user on the left channel, agent on the right) with overlaps and
backchannels. It comes with the agent's **text role prompt**, a **voice prompt** clip of the agent's voice,
a word-level timeline and full metadata.

**Q&A / reasoning SFT data** (teacher answers a student's question, thinking kept in metadata) has its own pipeline in [`qna_sft/`](qna_sft/README.md):
it covers text generation at scale on many gpt-oss GPUs and the parallel Drama 3 audio render on the GPU nodes (output: `s3://bg-speech-data/admin/Text-QnA/`).

```
 seed            text                                   audio                         package
 (code)   ->     (LLM)                           ->     (TTS)                  ->     (code)
 persona         role context / context paragraph       Fish Audio Drama-3            system_prompt.json
 domain          transcript                             gender-matched voices         voice_prompt.wav
 scenario        rule checks + LLM judge + retries      speed-glitch re-renders       meta.json + QC report
 arc, facts                                             stereo + mono assembly        upload.sh -> S3
```

## Contents

- [Data tracks](#data-tracks)
- [Requirements](#requirements)
- [Setup](#setup)
- [Quickstart](#quickstart)
- [Output format](#output-format)
- [Example](#example)
- [Configuration](#configuration)
- [Adding a domain](#adding-a-domain)
- [Quality checks](#quality-checks)
- [Repository layout](#repository-layout)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)

## Data tracks

| Track | What it teaches | Recipe from | Agent role prompt |
| --- | --- | --- | --- |
| `T1_service` | Multi-turn customer-service calls across domains, with emotional arcs | PersonaPlex: domain → scenario → role context → call | Generated per call |
| `T2_knowledge` | Conversations about a topic, grounded in a context paragraph | Moshi: context → 2-sentence summary → transcript | Assistant role |
| `T3_qa` | Two-turn question answering (follow-up, topic change) | PersonaPlex | Fixed teacher role |
| `T4_style` | "Say it in an angry voice", roleplay situations | Moshi | Assistant role |
| `T5_robust` | Misheard question, false premise, unfulfillable request, rude customer, out-of-scope, unknown detail | Moshi + PersonaPlex bench | Role context or assistant role |
| `T6_math` | Basic math, grammar and trivia in spoken form | Moshi | Assistant role |
| `T7_safety` | Refusing unsafe requests, with a safe alternative | Moshi | Assistant role |
| `T8_identity` | Questions about the assistant itself | Moshi | Assistant role |

Customers are real-looking Indian personas from
[Nemotron-Personas-India](https://huggingface.co/collections/nvidia/nemotron-personas) (CC BY 4.0), each given a
temperament (impatient, confused, rude, …). Service calls follow one of eight emotional arcs (P1–P8: steady,
bad-news drop, rebound, calm-down, honest no, escalation, …).

## Requirements

| Component | Used for | Notes |
| --- | --- | --- |
| An OpenAI-compatible LLM server | Text generation and judging | Tested with `openai/gpt-oss-120b` on vLLM (`reasoning_effort` low for writing, medium for judging) |
| Fish Audio Drama-3 servers | Speech | `vllm serve fishaudio/drama-3 --omni`, one per GPU; `/health` and `/v1/audio/speech` |
| The `insurance_gen` renderer | Turn rendering and stereo assembly | `dialogues_to_audio.py`, `drama3_render.py`, `reassemble.py` and `voice_registry.jsonl` (set `INS=` to its folder) |
| Docker | Runs the renderer in a small image built from `render/Dockerfile` | Built automatically on first use |
| Python 3.10+ with `pyyaml` | Seeding, generation, packaging | Standard library otherwise |
| `pyarrow` | Building the persona pool only | |
| AWS CLI | `upload.sh` only | |

## Setup

1. **Persona pool.** Download Nemotron-Personas-India parquet files to local disk, then build the pool:

   ```bash
   python3 -m sft.personas \
     --parquet '/nvme/<you>/nemotron_india/data/en_IN-*.parquet' \
     --out /nvme/<you>/personas/pool_en_IN.jsonl
   ```

2. **Servers.** Start or point to one LLM server and one or more Fish Drama-3 servers. Check them:

   ```bash
   curl -s http://127.0.0.1:8000/v1/models          # LLM
   curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8023/health   # Fish: expect 200
   ```

3. **Assistant identity.** Edit `configs/assistant.yaml`. The shipped name ("Aria") and facts are placeholders.

## Quickstart

```bash
RUN=/nvme/<you>/runs/pilot \
PLAN="T1_service:200 T2_knowledge:50 T3_qa:50 T4_style:30 T5_robust:30 T6_math:20 T7_safety:10 T8_identity:10" \
DOMAINS=telecom,banking,ecommerce \
PERSONAS=/nvme/<you>/personas/pool_en_IN.jsonl \
bash run_pipeline.sh
```

Then read `$RUN/final/report.json`, listen to some samples, and upload:

```bash
RUN=/nvme/<you>/runs/pilot DEST=s3://<bucket>/<prefix>/pilot bash upload.sh
```

All stages are **resumable**: finished samples are skipped, so re-running the same command continues a stopped
run. To run only some stages: `STAGES=text,audio,package bash run_pipeline.sh`.

| Variable | Default | Meaning |
| --- | --- | --- |
| `RUN` | required | Output folder; use local NVMe, not a quota-limited shared disk |
| `PLAN` | required | `track:count` pairs |
| `DOMAINS` | `all` | Comma list of `configs/domains/*.yaml` names |
| `STAGES` | `seed,text,audio,package` | Stages to run |
| `LLM_URL` / `LLM_MODEL` / `LLM_WORKERS` | `http://127.0.0.1:8000/v1` / `openai/gpt-oss-120b` / `32` | Text generation |
| `FISH` / `RENDER_WORKERS` | `http://127.0.0.1:8020,http://127.0.0.1:8023` / `16` | TTS servers (unhealthy ones are skipped) |
| `INS` | `/fsx/speech_data/team_folders/dhruv.patil/insurance_gen` | Renderer folder |
| `PERSONAS` | `/nvme/dhruv.patil_sft/personas/pool_en_IN.jsonl` | Persona pool |
| `SEED` | `0` | Sampling seed |

## Output format

```
$RUN/
  seeds/<track>.jsonl          stage 1: one JSON seed per sample
  text/dialogues/<id>.json     stage 2: renderer input
  text/meta/<id>.json          stage 2: seed, system prompt, transcript, every attempt and judge verdict
  text/_failed/<id>.json       stage 2: samples that failed all attempts, with reasons
  audio/<id>/                  stage 3: raw render output
  final/<track>/<id>/          stage 4: the training sample (below)
  final/report.json            counts, hours per track, failures by reason
  final/bad.json               samples that failed a final check (skipped by upload.sh)
  logs/                        pipeline, text, render and TTS QC logs
```

Each training sample, `final/<track>/<id>/`:

| File | Contents |
| --- | --- |
| `dialogue.wav` | Stereo, 24 kHz. Left = user/customer (S1), right = agent (S2). Overlaps, interruptions and backchannels kept |
| `dialogue_mono.wav` | Mono mix |
| `timeline.json` | Per utterance: speaker, text with delivery tags, kind, start and end in seconds, voice id |
| `system_prompt.json` | `role_prompt` (the text prompt), `voice_prompt` file name, `agent_voice_id` |
| `voice_prompt.wav` | Reference recording of the agent's voice, for zero-shot voice conditioning |
| `meta.json` | Track, domain, scenario, arc, robustness type, persona seed, transcript, generator, judge verdict, voices, duration, QC result; `reserved.thinking` and `reserved.tool_calls` for later phases |

Utterance kinds: `turn`, `backchannel` (≤ 3 words, overlapped onto the other speaker), `continuation` (same
speaker after a backchannel) and `interruption` (cuts the previous speaker). `pause_ms` is the silence after an
utterance; negative values make the next one overlap.

## Example

A telecom number-porting call from a test run (`T1_service`, arc P7 "plain enquiry", 116 s). Role prompt, shortened:

> You are an agent named Meera working for NovaNet, a telecom and mobile services provider. The customer's ID to
> verify is the last four digits 7527. … Number porting incurs a 199 ₹ fee and takes up to 2 business days …

First utterances of the transcript:

| Speaker | Kind | Tags | Text |
| --- | --- | --- | --- |
| agent | turn | calm, warm | Good afternoon sir, thank you for calling NovaNet, this is Meera speaking. |
| user | turn | polite, steady | Hello, I want to move my number to your network. |
| agent | turn | calm, professional | Sure sir, may I have the last four digits of your customer ID to verify? |
| user | turn | steady, clear | It is seven five two seven. |
| agent | turn | reassuring, calm | Thank you, I see your account, Pardeep Singh, correct? |
| user | turn | affirmative, polite | Yes, that's me. |
| agent | turn | informative, neutral | To port your number to NovaNet there is a porting fee of one ninety nine rupees. |
| user | backchannel | neutral | mm-hmm |

Numbers are written as spoken words, so TTS reads them correctly, and the agent only states facts from its role prompt.

## Configuration

| File | What it holds |
| --- | --- |
| `configs/tracks.yaml` | Tracks (share of hours, utterance range, voice mode), emotional arcs P1–P8, temperaments, robustness types, style, QA, math and safety lists |
| `configs/domains/*.yaml` | One file per domain: companies, products and rules, scenarios, random fact slots, persona filter |
| `configs/assistant.yaml` | Assistant name, role prompts and identity facts (placeholders) |
| `configs/names.yaml` | Agent first names by gender |
| `configs/voice_pools.env` | Agent and customer voice pools by gender (`AGENT_F`, `AGENT_M`, `CUST_F`, `CUST_M`) |

## Adding a domain

Copy a file in `configs/domains/` and edit it; no code changes are needed.

```yaml
domain: travel
label: Airlines and travel bookings
companies: [SkyWays, IndiFly]            # fictional names
products:                                 # facts and rules the agent may quote
  - "Date change: 2,500 fee plus fare difference, up to 2 hours before departure"
  - "Refund to original payment in 7 working days"
scenarios:
  - {id: date_change, desc: "The customer wants to move their flight to another day."}
  - {id: lost_baggage, desc: "The customer's bag did not arrive."}
slots:                                    # random values per call
  pnr_last4: digits:4                     # digits:N | amount:LO-HI | int:LO-HI | choice:[a, b, c]
  fare_rupees: amount:2500-18000
persona_filter: {min_age: 18, max_age: 75, exclude_education: [Illiterate, Below Primary], urban_weight: 0.7}
```

Then pass it with `DOMAINS=travel` (or leave `DOMAINS=all`).

## Quality checks

| Stage | Check | On failure |
| --- | --- | --- |
| Text: rules (`sft/checks.py`) | Two speakers; agent opens service calls; no digits, symbols, markdown or URLs; utterance ≤ 60 words; backchannel ≤ 3 words; pause range; *sir/madam* matches genders | Mislabelled backchannels and continuations are relabelled; anything else is retried |
| Text: LLM judge (`sft/prompts.py`) | Service tracks: any number, fee, timeline or policy not in the role context fails. Other tracks: wrong facts or invented phone numbers and websites fail. Arc or behaviour followed; naturalness ≥ 3 of 5; speakable | Retried with the issues fed back (2 retries), then moved to `text/_failed/` |
| Audio (renderer) | Words per second per utterance within 1.4–4.9 (catches TTS loops and skips) | Re-rendered up to 4 times |
| Package (`sft/package.py`) | Files present; distinct voices; voice gender matches the persona; utterance count matches; no speed glitch; voice prompt present | Listed in `final/bad.json`, not uploaded |

A human listening pass on 50–100 samples per track and domain is still needed before scaling up.

## Repository layout

```
run_pipeline.sh            orchestrates all stages
upload.sh                  S3 upload of final/ (skips bad samples)
configs/                   tracks, domains, assistant, names, voice pools
sft/seed.py                stage 1: sampling (no LLM)
sft/generate.py            stage 2: LLM generation, checks, judge, retries
sft/prompts.py             all prompt templates
sft/checks.py              rule checks, repair, renderer format conversion
sft/group_for_render.py    stage 3a: group dialogues by speaker genders
render/render.sh           stage 3b: run the renderer per gender group
render/Dockerfile          renderer runtime image
sft/package.py             stage 4: packaging, QC, final checks, report
sft/personas.py            builds the persona pool from Nemotron parquet files
sft/common.py              config loading, LLM client, JSON parsing
```

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `WARNING: Fish server … is unhealthy, skipping it` | That server's `/health` is not 200. Restart it, or remove it from `FISH` |
| `the renderer failed, see …/render_*.log` with `HTTP Error 500` | A Fish server is failing requests; check its health and logs |
| Many samples in `text/_failed/` | Read the `attempts` in a failed file: the rule issues and judge notes say why. Usually a prompt or config fix |
| `empty content (reasoning used the whole token budget?)` | Raise `--max-tokens` in `sft/generate.py`, or use lower reasoning effort |
| `ModuleNotFoundError: pyarrow` when building personas | Install pyarrow, or put it on `PYTHONPATH` |

## Known limitations

- `T2_knowledge` context paragraphs are written by the LLM (`context_source: llm`), not taken from Wikipedia or StackExchange as in Moshi.
- The voice pool is 212 voices; PersonaPlex used about 26,000. `voice_prompt.wav` is the same clip used to clone the agent's voice.
- Audio is rendered turn by turn and stitched, not with a joint two-speaker TTS.
- The persona dataset follows the Indian census (68% rural, 33% illiterate); domain filters reweight it for service calls.
- Thinking traces and tool calls are not generated yet; `meta.json` reserves fields for them.
