# Step 1: scenario scripts (CPU, no model)

`generate_scenarios.py` writes one script per dialogue: scene, turn-by-turn beats with emotion and acoustic target, and
the policy clauses the assistant must use. Step 2 (`../prompt_gen/`, GPU) turns each script into a dialogue.

## Run

```bash
cd S2S_dec_release/scenario_generation
python3 generate_scenarios.py --policies ../policies/policies.json
```

It takes about 8 minutes and writes 110,000 scripts (1.9 GB) to `../scenarios_100k/`, in eleven folders of about
10,000: `10k/`, `20k/`, ... `110k/`. Each folder is a complete set (scenario folders, `metadata/`), with the same
scenario mix; `summary.json` at the top covers all of them. 110k rather than 100k so that 100k or more remain after the
dialogues that fail the checks. The output is the same every time for the same inputs and `--seed` (default 7).

When rebuilding, first move the old set aside (do not write over it):

```bash
mv ../scenarios_100k ../_archive/scenarios_100k_<date>_before_<change>
```

**Current set: built 7 Dec 2026**, with all the changes below. Earlier sets are in `../_archive/`.

Build all parts in one run: separate runs would not check uniqueness against each other, and with the same seed they
would repeat each other's scripts.

Then step 2 (dialogues, one GPU node per part): see `../prompt_gen/run_dialogues_100k.sbatch`.

### Every script is unique

No two scripts share all of: plan, policy (or pair), follow-up question, sum insured, customer persona, customer gender,
opening style, assistant gender, customer name and city. If the generator cannot find a new combination for a script in
200 tries it stops with an error instead of writing a repeat. The random policy ending and mobile number are not counted
(they are cosmetic).

What this does and does not mean: the clauses and question bank give 573 different conversation cores (plan, policy,
follow-up question), so at 110k each core is used about 190 times on average (at most 1,375), each time with a different
customer and assistant around it. Built on 4 Dec 2026 (same rule and counts on 7 Dec): 110,000 scripts, 0 identical files, 0 repeated combinations; 18,141
different combinations of everything except names and city, each used 4 times at the median, 82 at most.

| Option | Default | Meaning |
|---|---|---|
| `--total N` | 110000 | number of scripts |
| `--out DIR` | `../scenarios_100k` | output folder (delete it first when rebuilding, so no old scripts stay behind) |
| `--scenarios S01,S05` | all that can be built | only these scenarios |
| `--part-size N` | 10000 | scripts per sub-folder (`10k/`, `20k/`, ...); 0 writes one folder |
| `--seed S` | 7 | random seed |
| `--agent-voice "..."` | not set | fix the assistant's voice for every script; by default it is female or male per script, half each |

## What a script plans (7 Dec 2026)

Each script is meant to give realistic call audio, not only correct policy answers. On top of the turn plan, emotions
and clauses, every script now plans:

| What | How it is planned | In the 110k set |
|---|---|---|
| Customer backchannels ("mm-hmm", "yes, yes", "okay, okay", "hmm", or repeating a figure back: "thirty days?") while the assistant answers | every answer the customer is not angry about gets about one per ten words (one to three); words chosen by the customer's emotion | about 9 in 10 answer turns |
| Assistant backchannels ("mm-hmm", "yes", "right") while the customer explains | about half of the customer's longer turns | |
| Customer cutting in on the assistant | by the customer's emotion: angry 0.9, frustrated 0.75, confused / worried / anxious 0.5, disappointed 0.2, calm 0.2; plus the cut-ins the plan asks for; none in the wrap-up or on the ID turn | 72% of calls have at least one |
| Anger | new `angry` tag (above frustrated); P8 plan in all nine scenarios; P4 and some P3 / P5 plans reach anger | 31% of calls |
| ID check | the assistant asks for the last four digits of the policy number, health card number or customer ID (varies per call); the customer says them digit by digit | every call |
| Lookup | "Thank you. Give me a minute, sir / ma'am, let me check." - customer: "Sure." - silence of 2 to 4 seconds - "Okay, I have your policy here." About 1 in 8 waits 5.5 to 7 seconds and the customer says "Hello? Are you still there?" | every call |
| Customer mistakes the assistant corrects | wrong ID digit (about 6% of calls: "no record matches", the customer apologises and gives the right digits); a wrong figure or condition in the customer's summary (25%, 40% if the customer was confused, worried or anxious), gently corrected, then "Oh, okay, my mistake" | 6% and 33% of calls |
| Assistant mistakes the customer corrects | P4 plans: asks again for the ID, then answers the wrong topic; the customer corrects it, irritated, then angry | 8% of calls |
| Hesitations ("um", "uh", a restarted phrase) | mostly worried, anxious, confused and frustrated customers | |
| Understanding check | the assistant asks "Is that clear?" / "Does that answer your question?"; the customer confirms by summing up ("So just to confirm, ..."); the assistant never quizzes the customer | every call |
| Section names | the assistant names a section or clause number only right after the customer pushes back, says the assistant got it wrong, or is angry; otherwise it just says what the policy says | about 10% of calls |
| Turn length | each turn has a target ("up to about N words; never pad") and a limit about 1.6 times that: assistant answers 20 (first answer 28, two-policy answer 55), customer turns 12, ID digits 8 | |

The dialogue model marks these in the text as `{bc}`, `{cut}` and `{pause}`; `../prompt_gen/generate_dialogues.py`
turns them into separate timed utterances (see `../prompt_gen/README_run.md`). The plan for each turn is in the
metadata record (`bc`, `cut`, `cuts_in`, `lookup`, `wrong_digits`, `wrong_summary`, `target_words`, `max_words`).
Timing sources (research note, 7 Dec 2026): gaps between turns 100-300 ms (Stivers et al. 2009; Heldner & Edlund
2010); interruptions overlap 350-450 ms (Behavior-SD 2025); real call-centre turns average about 16 words (NatCS, 2023).

S06's two-policy answer names, for the accident policy, the section that holds the hospitalisation cover (the last
part of its coverage clause: NIVA-SSB three point two, ABHI-PAC Accidental In-patient Hospitalization Cover, REL-PA
section eight), not the death benefit that comes first.

Python 3 standard library only; nothing to install.

## Output

| Path | Content |
|---|---|
| `<scenario>/<id>.json` | one script (the model input), format as `../inventory/broadband_outage_script.json` |
| `metadata/<scenario>_meta.json` | one record per script: plan, policy, names, clauses, turn plan with TTS instructions and checks |
| `summary.json` | counts by scenario, pattern, plan, policy, agent and customer gender, plus what was skipped and why |

## What goes in

| Input | Where | Notes |
|---|---|---|
| Turn plans, emotions, acoustics, patterns | `mapping/` | exported from the mapping dashboard (`../source/build_data.py`) |
| Policy clauses | `../policies/policies.json` | built from the extract specs, see below |
| Follow-up questions (S02, S04 only) | `../question_bank/<scenario>.json` | the other scenarios' plans have no follow-up slot |
| Spoken forms of numbers and clause names | `../prompt_gen/spoken.py` | shared with step 2 |

Scenarios: S01, S02, S04, S05, S06, S08, S10, S11, S12 (S03, S07, S09 are out of scope: no term or endowment
wordings in the corpus). Policies: 10 health and 4 personal accident wordings from the HF corpus
(`../inventory/shortlist.md`). Each pattern's share is split evenly over the scenarios that use it, then over each
scenario's policies.

### Rebuilding the policy clauses

The clause text is copied verbatim from the converted wordings
(`insurance-bot-data/rag/policies_md/`) using the page and start/end anchors in `../policies/extract_spec_*.json`:

```bash
cd S2S_dec_release
python3 tools/extract_clauses.py policies/policies.json policies/extract_spec_S02.json policies/extract_spec_S04.json \
    policies/extract_spec_S01_S05.json policies/extract_spec_S06_S10.json policies/extract_spec_S08_S11.json
```

It must end without `ERRORS`. Every change to a spec or the question bank is logged in `../question_bank/CHANGES.md`,
with the previous file in `_archive/`.

Each script draws its random choices from its own seed (scenario, pattern, policy, plan, slot), so changing one
policy or question changes only the scripts that use it.
