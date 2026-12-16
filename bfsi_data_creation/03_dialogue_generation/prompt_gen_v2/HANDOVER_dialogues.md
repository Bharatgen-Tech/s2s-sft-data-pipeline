# Making the dialogues: a step-by-step guide

*Updated 8 Dec 2026. This replaces the 7 Dec note.*

## What you are doing

We have 110,000 **scripts** for insurance phone calls. A script says what happens in a call, turn by turn: who speaks, how they feel, and what they say in outline. Your job is to turn each script into a **dialogue**: the actual words each person says. The model **gpt-oss-120b** writes the words, and our code checks every dialogue before saving it.

You do **not** make or change the scripts. They are final.

```
scripts (ready)  ──►  generate_dialogues.py + gpt-oss-120b  ──►  dialogues (your output)
```

The scripts are in 11 folders called **parts**: `10k`, `20k`, … `110k`, about 10,000 calls each. One run does one part.

**Before you start:** tell the team which part(s) you are taking, so two people don't do the same part.

---

## What you need

| | |
|---|---|
| Model | **gpt-oss-120b**. Not the 20b; the 20b is not good enough. |
| How you reach it | **A:** a gpt-oss-120b server you can send requests to, *or* **B:** GPU nodes where you are allowed to run jobs (2 × H100 per copy of the model) |
| vLLM version | **0.10.1 or newer** (we tested with the `vllm/vllm-openai:v0.10.1` container) |
| Python | 3.10 or newer |
| Disk | about 2.5 GB for the copy, plus space for the output |

**GPU rule:** use only nodes you are allowed to use. `free_nodes.sh` lists nodes that *look* free, and some of them are reserved for other teams. If you are not sure, ask before you submit.

---

## Step 1: copy the files (once)

The source folder is read-only for you, so copy what you need into your own space. You need only three things: the code, one settings file and the scripts.

```bash
SRC=/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release
DST=<your folder>/S2S_dec_release          # ← change this

mkdir -p $DST/scenario_generation $DST/dialogues_100k
rsync -a $SRC/prompt_gen      $DST/
rsync -a $SRC/scenarios_100k  $DST/
rsync -a $SRC/scenario_generation/mapping $DST/scenario_generation/
cd $DST/prompt_gen
```

Keep the folder layout exactly as it is: the code finds the other two folders by their position.

**Do you need the question banks or the policy files?** No. Everything the model needs (policy clauses, figures, follow-up questions, names, ID digits) is already written inside each script.

**Check:** `ls $DST/scenarios_100k` should show `10k 20k … 110k summary.json`.

All the commands below are run from `$DST/prompt_gen`.

---

## Step 2: a small test (always do this first)

Make about 20 dialogues and look at them before starting a full part. Pick **A** or **B**.

### A: you have a gpt-oss-120b server

Our server: gpt-oss-120b on **node 9**, `http://10.20.144.213:8000/v1`, model name `openai/gpt-oss-120b` (vLLM, 8192-token
context). Use only this node. The command runs from any login node and uses no GPU itself.

```bash
mkdir -p ../dialogues_test
python3 generate_dialogues.py --backend api \
    --base-url http://10.20.144.213:8000/v1 --model openai/gpt-oss-120b \
    --split --workers 8 --max-tokens 6000 \
    --scripts ../scenarios_100k/10k --out ../dialogues_test --limit 20
```

Check the server is up first: `curl -s http://10.20.144.213:8000/v1/models` should list `openai/gpt-oss-120b`.
Keep `--max-tokens 6000`: gpt-oss thinks before it answers, and the judge needs about 4,300 tokens for that.
For another server, change `--base-url` and `--model`; if it needs a key: `export OPENAI_API_KEY=<key>` first.

### B: you run it on GPU nodes with Slurm

First open `run_dialogues_100k.sbatch` and change these lines for your cluster:

| Line | What to change it to |
|---|---|
| `#SBATCH -p dev` | your partition |
| `#SBATCH --gres=gpu:h100:8` | the GPUs on your nodes |
| `M=...` and `SNAP=...` | where gpt-oss-120b is stored on your cluster |
| `--container-image=vllm/vllm-openai:v0.10.1` | your vLLM image, if it is different (must be 0.10.1 or newer) |

Then submit the test (one copy of the model, 2 calls per scenario):

```bash
mkdir -p ../dialogues_test
PER_NODE=1 PART=10k OUT=../dialogues_test EXTRA="--split --per-scenario 2" \
    sbatch -o ../dialogues_test/slurm-%A.log run_dialogues_100k.sbatch
```

Loading the model takes about 12 minutes before anything is written. Follow it with `tail -f ../dialogues_test/slurm-*.log`.

### Always use `--split`

With `--split`, the code fixes the order of turns and the model writes one turn at a time. This is the mode we tested and approved. Without it, the model writes the whole call at once and makes more mistakes.

---

## Step 3: check the test

**1. The summary line.** At the end of the run you will see:

```
done: N passed, R for review (in _review/), M failed
```

Our last test with `--split` passed 10 of 10. These scripts are new, so we have no pass rate for them yet. **If fewer than about 8 in 10 pass, stop and report back** with the numbers and a few examples from `_failed/`.

**2. Read three or four dialogues.** Print one in a readable form:

```bash
python3 -c "
import json, sys
for u in json.load(open(sys.argv[1]))['utterances']:
    print(u['speaker'], '|', u['text'])
" ../dialogues_test/S04/<file>.json
```

S1 is the customer, S2 is the assistant. Look for:

- [ ] Natural Indian English, with **no Hindi words**
- [ ] ID digits said one by one ("zero zero six eight"), never "oh" for zero, never "double"
- [ ] The customer never names their own feeling ("I'm frustrated", "I'm upset")
- [ ] Every line starts with a tag in square brackets, e.g. `[calm]`, `[irritated, controlled]`
- [ ] Short "mm" / "okay" sounds appear only **between** sentences, never in the middle of one
- [ ] Angry customers stay polite: they keep "sir" / "ma'am", and say no "absurd" or "I demand"

If something looks wrong, save the file name and report it. Don't edit dialogues by hand.

---

## Step 4: run a full part

Same command as the test, with your part and the real output folder.

**A (server, node 9):** run it inside `tmux`, because it takes days:

```bash
tmux new -s dlg10k
cd <your folder>/S2S_dec_release/prompt_gen
mkdir -p ../dialogues_100k/10k
python3 generate_dialogues.py --backend api \
    --base-url http://10.20.144.213:8000/v1 --model openai/gpt-oss-120b \
    --split --workers 8 --max-tokens 6000 \
    --scripts ../scenarios_100k/10k --out ../dialogues_100k/10k 2>&1 | tee -a ../dialogues_100k/10k/run.log
```

Detach with `Ctrl-b d`; come back with `tmux attach -t dlg10k`. Change `10k` (all places) for another part.
Speed (9 Dec test, 8 workers): about 1.7 dialogues a minute, so one 10k part takes about 4 days. More workers
(`--workers 16` or `32`) should be faster if the server is not shared; 8 is what was tested.

**B (Slurm):**

```bash
PART=10k EXTRA="--split" sbatch run_dialogues_100k.sbatch
```

That uses one node with up to 4 copies of the model and takes about 3 hours per part with 4 free GPU pairs (about 7 hours with 1). Different parts can run on different nodes at the same time.

---

## Watching progress

```bash
python3 progress.py
```

It shows, for each part: passed, for review, failed, still to do.

## If it stops

Run **exactly the same command again**. It skips everything already finished and continues.

To retry only the ones that failed or went to review, add `--retry-failed`.

---

## What you get

```
dialogues_100k/10k/
  S01/ S02/ …          ← the finished dialogues, one JSON file per call
  _review/             ← passed our checks but the model's own review had doubts; a person should look
  _failed/             ← failed our checks after all retries
  _judge/              ← the model's review notes for each dialogue
  report*.json         ← pass / review / fail for every call
  logs/                ← run logs (Slurm runs)
```

Each dialogue file is a list of lines (`utterances`). Each line has:

| Field | Meaning |
|---|---|
| `speaker` | S1 customer, S2 assistant |
| `text` | what is said, starting with the voice tag(s) for the TTS |
| `kind` | `turn`, `continuation` (same speaker after a short "mm" from the other), `backchannel` (the short "mm" / "okay"), `interjection` |
| `emotion`, `speech_rate` | for the voice |
| `pause_ms` | gap after this line, in ms. Negative = the next speaker cuts in. Empty (`null`) = the next line starts right after this one ends |
| `duration_scale`, `gain_db` | (backchannels only) make that clip slightly longer/shorter and softer/louder when joining the audio |

---

## Rules

1. Don't rerun the scenario generation and don't edit the scripts. Use them exactly as they are.
2. Always use **gpt-oss-120b** with `--split`.
3. Only use GPUs you are allowed to use.
4. Test before every new setup (new server, new cluster, new vLLM version).
5. Report problems with numbers and file names rather than fixing dialogues by hand.

More detail on every option: `prompt_gen/README_run.md`, or `python3 generate_dialogues.py -h`.
