# BFSI insurance dialogues: the 100k run

Updated 9 Dec 2026. The intern guide with copy buttons and a checklist is `HANDOVER_dialogues.html` (same folder).
The previous version of this file is in `_archive/handover_2026-12-07/README_run.md`.

## What this is

Speech-to-speech training data: phone calls between an Indian English insurance policy assistant (S2) and a customer
(S1), in 9 scenarios (S01, S02, S04, S05, S06, S08, S10, S11, S12).

1. **Scripts (done, rebuilt 9 Dec 2026).** `scenario_generation/generate_scenarios.py` wrote 110,000 scripts to
   `scenarios_100k/`, in eleven folders of about 10,000 (`10k/` ... `110k/`). Each script plans one call turn by turn:
   speaker, emotion and acoustic target, inline emotion tags, what happens, the policy clauses the assistant must use,
   backchannels, cut-ins, the lookup pause, planned mistakes and a word target per turn. No two scripts are the same.
2. **Dialogues (this run).** `prompt_gen/generate_dialogues.py --split` turns each script into a dialogue, one turn
   per model call, checks every turn, has the model judge the whole call against its script, and retries failures.

Do not rerun the script step. Dialogues must be made from these exact 110,000 scripts.

### Call length (9 Dec)

- Escalation calls (P8, and the heated P5 of S03/S11/S12): 25 turns. Anger is reached through anxious and frustrated,
  and comes down one step a turn: frustrated, anxious, worried, then disappointed (or neutral).
- Other calls: 15 to 21 turns (S11-P3: 23).

## Set up (once)

The source folder is read-only for other users, so work in your own copy. Only three things are needed: the code, the
mapping, and the scripts. The policy clauses and questions are already inside each script, so the question banks and
policy folders are **not** needed.

```bash
SRC=/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release
DST=<your folder>/S2S_dec_release
mkdir -p $DST/scenario_generation $DST/dialogues_100k
rsync -a --exclude '_scratch*' $SRC/prompt_gen/ $DST/prompt_gen/
rsync -a $SRC/scenario_generation/mapping/ $DST/scenario_generation/mapping/
rsync -a $SRC/scenarios_100k/ $DST/scenarios_100k/
```

The sbatch file finds its own folder, so no paths need editing.

## GPUs: ask first

Run only on nodes you are allowed to use. Some nodes that Slurm shows as idle are reserved for others; `free_nodes.sh`
can list them as free. Check with Priti before submitting any GPU job.

## Run (gpt-oss-120b on Slurm)

Always add `--split`. It is the tested and approved mode. One job per 10k folder, from `prompt_gen/`:

```bash
cd $DST/prompt_gen
PART=10k EXTRA="--split" sbatch -w <allowed node> run_dialogues_100k.sbatch
```

- The job runs inside the `vllm/vllm-openai:v0.10.1` container, offline, with the shared model at
  `/fsx/opensource-models/hub/models--openai--gpt-oss-120b`. vLLM must be 0.10.1 or newer for gpt-oss.
- Several folders one after another on the same node:
  ```bash
  for p in 10k 20k 30k; do PART=$p EXTRA="--split" sbatch --dependency=singleton -w <node> run_dialogues_100k.sbatch; done
  ```
- Resubmitting a folder continues where it stopped: passed, review and failed dialogues are skipped.
- Small test first (6 per scenario, one pair of GPUs):
  ```bash
  mkdir -p ../dialogues_test
  PER_NODE=1 PART=10k OUT=../dialogues_test EXTRA="--split --per-scenario 6" sbatch -w <node> -o ../dialogues_test/slurm-%A.log run_dialogues_100k.sbatch
  ```
- The job needs pairs of GPUs with about 72,000 MiB free each. If the log says `no free pair of GPUs`, pick another
  allowed node.

## Run on node 9 (gpt-oss server, no Slurm) — current route

gpt-oss-120b is served by vLLM on node 9: `http://10.20.144.213:8000/v1`, model `openai/gpt-oss-120b`, 8192-token context.
Use only node 9. The command below runs on the login node and uses no GPU itself. Check the server first:
`curl -s http://10.20.144.213:8000/v1/models`.

```bash
tmux new -s dlg10k
cd $DST/prompt_gen
mkdir -p ../dialogues_100k/10k
python3 generate_dialogues.py --backend api --base-url http://10.20.144.213:8000/v1 --model openai/gpt-oss-120b \
    --split --workers 8 --max-tokens 6000 \
    --scripts ../scenarios_100k/10k --out ../dialogues_100k/10k 2>&1 | tee -a ../dialogues_100k/10k/run.log
```

- Test first with `--limit 20 --out ../dialogues_test`.
- Rerunning the same command continues where it stopped. `--retry-failed` gives review/failed ones new attempts.
- 9 Dec test (20 scripts + 1 heated call, 8 workers): 18 of 20 passed, 0 failed, 11.8 min, about 1.7 dialogues
  a minute, so about 4 days per 10k part. More workers should be faster; 8 is what was tested.
- Another OpenAI-compatible server: change `--base-url` and `--model`.

- `--max-tokens` includes gpt-oss's thinking. The judge at medium effort thinks for about 4,300 tokens, so use
  `--max-tokens 6000` for gpt-oss (recent vLLM trims it to fit an 8k context). An empty answer counts as a failed
  attempt, and the judge then reports "no usable verdict". For Qwen3, 2500 is enough.
- `--per-scenario N`, `--limit N` or `--files list.json` for a test.
- Reasoning text in `<think>...</think>` (Qwen3) or gpt-oss channels is removed before the answer is read.

## Progress

```bash
python3 progress.py
```

Prints per folder: scripts, passed, review, failed and still to do. Logs: `dialogues_100k/slurm-<job>_0.log` and
`dialogues_100k/<part>/logs/shard<N>.log`.

## What is checked

- **Per turn (split mode):** word limit, inline tags exactly as planned (every utterance opens with a tag, two tags
  never side by side), planned `{bc}`, `{cut}` and `{pause}` marks, no digits or symbols, no Hindi or transliterated
  words, "zero" never "oh", no "double"/"triple", ID digits exactly as planned (a planned wrong set included), no stage
  directions, every figure the assistant says comes from the clause, scene or customer.
- **Wording:** the customer never uses judgement words (absurd, unacceptable, ridiculous, "I demand" and similar),
  even when angry; anger is controlled. A senior is asked for only in the angry turn of P8. The assistant never
  repeats an acknowledgement in the same call ("I understand" at most once; others like "I can see why this is
  frustrating", "That is completely understandable" vary). This applies to all calls, heated or not.
- **Logic (9 Dec):** a planned mistake is made concrete from what was actually said (the customer's summary gets
  one figure wrong that the assistant really gave; the correction names it), or dropped if there is no figure. The
  judge also lists turns that do not follow from what was said before; each sends the call back.
- No tacked-on or repeated "sorry"; the assistant's "sir"/"ma'am" must match the customer's gender.
- A failing turn is rewritten up to 3 times; then the whole call is retried.
- **Judge:** the model reads the whole dialogue against its script and clauses. Planned mistakes (P4 assistant slip,
  wrong ID digits, wrong summary point) are not held against it. The judge is a filter, not proof; a person still
  checks a sample.

## Output

| Path | Content |
|---|---|
| `dialogues_100k/<part>/<scenario>/<id>.json` | One dialogue per script, same file name: `{"utterances": [...]}` |
| `dialogues_100k/<part>/report_shard<N>-of-4.json` | Pass, review or fail per dialogue, with errors and warnings |
| `dialogues_100k/<part>/_review/` | Passed the checks, not the judge; verdict in `_review/_judge/`. A person decides. |
| `dialogues_100k/<part>/_failed/` | Last attempt of dialogues that failed after all retries |
| `dialogues_100k/<part>/_judge/` | The judge's verdict for every passed dialogue |

Voice genders come from the script metadata (`agent_voice`, `customer_gender` in `scenarios_100k/<part>/metadata/`).

### Utterance fields

Each utterance: `speaker`, `text`, `kind`, `emotion`, `speech_rate`, `pause_ms`, `turn`, `cut`, and for backchannels
`starts`, `next_starts`, `duration_scale`, `gain_db`. The model writes only the text; everything else comes from the
script.

| `kind` | What it is |
|---|---|
| `turn` | the start of a planned turn |
| `continuation` | the same speaker going on after a backchannel or the lookup pause (repeats the tag in force) |
| `backchannel` | the listener's "mm-hmm", "okay", "yes", or a figure repeated back |
| `interjection` | the customer during the lookup: "Sure." or "Hello? Are you still there?" |

Text opens with a Fish Audio S3 tag, e.g. `"[irritated, controlled] I have paid every year. [angry, controlled] And
now you are telling me this?"`. Frustrated is `[irritated, controlled]`, angry is `[angry, controlled]`; bridge tags
such as `[upset]`, `[doubtful]`, `[resigned]`, `[nervous]` mark the step between two emotions.

### Timing

- `pause_ms` is the gap from the end of this utterance to the start of the next. A negative value is an overlap:
  a turn with `"cut": true` is overlapped by the next turn by 350-450 ms.
- **Backchannels have no gap in ms.** Around them `pause_ms` is `null`; the backchannel starts immediately after the
  previous phrase ends (`starts`), and the speaker goes on immediately after it (`next_starts`). Place them at the
  offset of the phrase, not inside it.
- `duration_scale` (0.80-1.20) and `gain_db` (-1 to +2; at most 0 for a quiet, worried or disappointed listener)
  shape the backchannel audio. A word already used earlier in the call is shorter and quieter.
- The lookup silence is 2-4 s (5.5-7 s when the customer says "Hello?").

## Alternative: dialogues from Claude (prepared 7 Dec 2026, not approved, not run)

`claude_batch.py` can produce the dialogues with Claude through the Message Batches API. Do not run it without
Priti's approval. It has not been updated for split mode.

```bash
python3 claude_batch.py export --scripts ../scenarios_100k/10k --per-scenario 6 --model claude-sonnet-5-5 --work ../claude_work/pilot
python3 claude_batch.py run --work ../claude_work/pilot        # needs API access: ant auth login, or ANTHROPIC_API_KEY
python3 claude_batch.py import --work ../claude_work/pilot
python3 generate_dialogues.py --backend file --responses ../claude_work/pilot/responses \
    --files ../claude_work/pilot/files.json --scripts ../scenarios_100k/10k --out ../dialogues_claude_pilot --retries 0
```

## If something goes wrong

| Message | Meaning and fix |
|---|---|
| `no free pair of GPUs on this node` | Outside jobs use the GPUs. Pick another allowed node and resubmit with `-w`. |
| The job ends at once with no log | `dialogues_100k/` does not exist. Create it and resubmit. |
| `set PART, e.g. PART=10k ...` | `PART=` was left off the `sbatch` line. |
| `Error retrieving safetensors: Repo id must be ...` | Harmless: vLLM looks online first, then loads from disk. |
| `No available memory for the cache blocks` / `CUDA out of memory` | GPU memory was taken after the start. Resubmit; finished batches are kept. |
| `no scripts to do: all are done` | That folder is finished. `--retry-failed` retries `_review/` and `_failed/`. |
| `maximum context length` (api backend) | Lower `--max-tokens`. |
| Many dialogues fail the same check | Do not change scripts or settings. Send the folder path and `progress.py` output. |

## What to send back

The path of your `dialogues_100k/` folder, the job IDs, the `python3 progress.py` output, and any error in full.
