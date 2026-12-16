# 100k dialogue generation: model choice and how long it takes

Measured 10 Dec 2026 on one 8x H100 node (ml.p5.48xlarge), part `20k`, real scenario data.
Scripts in this folder. Quality baseline from Priti's `dialogues_100k/10k/report.json`.

## Verdict

**Use gpt-oss-120b with sharded clients. Ask for 10 nodes for ~2 hours.**

MiMo V2.6 Pro is ~70x slower and its quality edge is measured on only 53 turns.
The speed problem was never the model -- it was client-side configuration.

| | gpt-oss-120b sharded | MiMo V2.6 Pro |
|---|---|---|
| Rate | 4.9x the 10k run's config | 0.38 dialogues/min |
| One 10k part | **~1.74 h** | ~18 days |
| Remaining 90k | **~2 h on 10 nodes** | months |
| beat `followed` | 92.9% (4,950 turns) | 100% (**53** turns) |
| fact `major` | 1.3% | 0% |
| GPUs per copy | 2 (4 copies/node) | all 8 |
| Weights | 60 GB | 573 GB |
| Active params/token | ~5.1B (4 of 128 experts) | ~42B (8 of 384 experts) |

## How the time was won: 4.9x, all client-side

`generate_dialogues.py --split` is **latency-bound, not throughput-bound**. Each turn
starts with a burst, then collapses to a handful of requests during the turn-retry
rounds (`--turn-retries 3`), and those thin tails dominate the wall clock. Agent and
Customer turns are also issued as two *sequential* `_ask` calls, halving peak
concurrency.

Measured concurrency against a 1024-request-capable server:

| Client config | mean | median | max | util | speedup | per 10k part |
|---|---|---|---|---|---|---|
| 1 process, `--batch-size 50` | 33 | 6 | 256 | 8% | 1x | ~8.5 h |
| 1 process, `--batch-size 400` | 33 | 6 | 256 | 8% | 1x | ~8.5 h |
| 8 shards | 120 | 121 | 255 | 29% | 3.6x | ~2.4 h |
| **24 shards** | **167** | 158 | 256 | 40% | **5.0x** | **~1.7 h** |
| 24 shards, `max_num_seqs` 64->256/replica | 163 | 138 | 328 | - | 4.9x | ~1.74 h |

### Three things that are NOT the lever (all tested)

1. **`--batch-size`.** 50 -> 400 changed utilization not at all (8% both). The
   command circulating in the team (`--workers 128 --batch-size 400`) would not
   have sped anything up.
2. **`--workers`.** Concurrency is set by the number of jobs handed to
   `ThreadPoolExecutor`, i.e. roughly `batch_size/2`, not by `--workers`.
3. **`--max-num-seqs`.** Raising it 64 -> 256 per replica (cap 256 -> 1024) left the
   mean unchanged (166.7 -> 162.6). `num_requests_waiting` is **0.0** throughout:
   the server never queues, so it was never the constraint.

Also note: vLLM's startup line "Maximum concurrency ... 104.11x" assumes every
request uses the full 16,384-token context. Real requests average ~1,152 prompt
tokens, so the KV cache (1.7M tokens/replica) supports roughly 1,100 concurrent
per replica. KV cache is not a limit for this workload.

**The remaining limit is the client.** Going past 24 shards needs a larger
`--batch-size` per shard as well, since each shard caps at `batch_size/2` in flight.
Beyond that, scale horizontally -- which is what the sbatch does.

### Server config changes (smaller but free)

- vLLM `v0.10.1` -> `v0.31.0`
- 4 separate TP2 processes -> ONE server, `--data-parallel-size 4 --tensor-parallel-size 2`,
  so `--backend api` has a single url with all 4 replicas behind it
- weights from `/fsx` (94% full) -> node-local NVMe: **3 s to load** vs the ~12 min
  the old sbatch notes
- `--gpu-mem 0.85` -> `0.92`
- engine init 108 s (MiMo, for comparison: 330 s)

## Why MiMo cannot do the bulk job

573 GB of weights in 652 GB of VRAM leaves ~47 GB for KV cache -- 50,072 tokens,
which vLLM reports as **3.06x** concurrency at 16k context. Live during its run:
`Running: 3 reqs, Waiting: 0`, 336.7 tok/s across 8 GPUs at 100% util. It also
needs all 8 GPUs for one copy, so the node cannot hold 4 copies. Measured: 3
dialogues in 8 minutes.

Dropping context to 8k only takes it to ~6x. There is no single-node config that
closes this.

## Quality

Priti's `10k` report (gpt-oss, 4,983 dialogues): **passed 92.9%, for_review 6.8%,
failed 0.28%**, with_warnings 1,694.

Turn level, 300 dialogues / 4,950 turns:

| | gpt-oss-120b | MiMo (53 turns) |
|---|---|---|
| beat followed | 92.9% | 100% |
| beat partial | 7.0% | 0% |
| beat missed | 0.1% | 0% |
| fact major | 1.3% | 0% |
| fact minor | 2.2% | 5.7% |

MiMo looks better on beat adherence and major facts. **But 53 turns vs 4,950 is not
enough to act on** -- it is a signal, not a result. MiMo also scored *worse* on minor
fact notes.

Two verified points on MiMo's config (teammate's suggestion, both correct):
- 16k context was already set (`--max-model-len 16384`).
- Thinking can genuinely be turned off: its chat template has
  `{%- if enable_thinking is false -%}{{- '<think></think>' -}}`, and
  `chat_template_kwargs: {"enable_thinking": false}` works. With thinking off the
  JSON schema can stay on, which is better than dropping it.
- Caveat: with thinking *on*, MiMo also emitted zero reasoning tokens on a short
  prompt, so the "thinking eats max_tokens" risk is smaller than first assumed.

### Where MiMo could still earn its place

Regenerate only what gpt-oss flags: 340 `for_review` + 14 `failed` = ~354 dialogues
per part, not 10,014. Roughly 1/30th the cost, lifting the bad 7% to MiMo's level
while the clean 93% keeps gpt-oss's style and speed. Untested -- worth a pilot,
not worth blocking the 100k run.

## Files

| File | Purpose |
|---|---|
| `run_dialogues_fast.sbatch` | **Run this.** One Slurm job per part, 10 parts in parallel |
| `run_sharded.sh` | N parallel shard clients against one server (the 4.9x) |
| `start_gptoss_dp4.sh` | Server: DP4 x TP2, NVMe weights, `max_num_seqs` |
| `generate_dialogues_mimo.py` | Runtime patches for MiMo; gpt-oss behaviour unchanged |

Submit the remaining parts (`10k` is already done):

    for P in 20k 30k 40k 50k 60k 70k 80k 90k 100k 110k; do
        PART=$P sbatch run_dialogues_fast.sbatch
    done

27 `ml.p5.48xlarge` nodes were idle at the time of writing; 10 are needed.

## MiMo integration notes (if it is ever used)

Pointing `--backend api` at MiMo is not just a url swap. Three gpt-oss assumptions
in `generate_dialogues.py` need patching -- `generate_dialogues_mimo.py` does this at
runtime so Priti's file stays untouched and her edits still apply:

1. `APIBackend._one` sends `reasoning_effort` on every request (line ~610), a field
   her own `--help` calls "gpt-oss only".
2. `is_reasoning_model()` (line ~520) matches only `model_type == "gpt_oss"` or
   `"gpt-oss"` in the path, so MiMo (`mimo_v2`) is misdetected as non-reasoning.
3. `content is None` returns a generic `ERROR: empty answer`; now falls back to
   `reasoning_content`.

## Operational notes

- **`/fsx` quota for uid 2015 is exhausted**: 521.9 G against a 500 G soft quota,
  grace expired, so writes as that user fail silently mid-file. Everything here is
  created as root inside `dhruv_container`, which is not subject to it. The real run
  writes into Priti's tree (uid 2082), so this does not block it -- but it will block
  any output written as dhruv.patil.
- Containers are named `<user>-<role>` with an `owner=<user>` label, so the node
  shows whose they are.
- MiMo's 535 GB stays cached at `/opt/dlami/nvme/.cache/huggingface/local/mimo-v26-pro`
  on this node; `start_mimo_v26_pro.sh` in the aset-pipeline repo brings it back.

## Open / unverified

- **No gpt-oss quality number from this node yet.** The 480-dialogue sharded run was
  still generating at write time; judging runs only after all turns finish. The 92.9%
  above is Priti's 10k figure, which used a single remote server and
  `reasoning_effort: low`.
- Priti's `run_dialogues_100k.sbatch` header claims "about 3 hours per part". The
  unsharded config measured 8.5 h here. Unreconciled -- possibly the `10k` scenarios
  have fewer turns than `20k`'s. The sharded 1.74 h figure supersedes both.
- `reasoning_effort: low` -> `medium` was never tested as a quality lever. It costs
  tokens, not GPUs, and there is now throughput headroom to spend on it. Cheapest
  untried route to closing the 7% gap without changing models.
- Shards currently start 2 s apart in the sbatch; in the measured runs they started
  together and their bursts coincided, which is part of why 24 shards gave only 1.4x
  over 8.

---

# FINAL MEASURED RESULTS (supersede the projections above)

End-to-end run completed 10 Dec 2026, 24 shards, one node, part `20k`.
`pilot/final/20k`, 24 shard reports.

## Throughput -- measured, not extrapolated

    504 dialogues, full pipeline (generation + language check + judge + fact check)
    wall clock : ~24.5 min   (shards launched 07:34, last dialogue written 07:59)
    rate       : 20.4 dialogues/min
    errors     : 0

    => one 10k part  = 10,014 / 20.4 = ~8.2 h on one node

**CORRECTION.** The "~1.74 h per part" in the table above is WRONG. It was built by
dividing an 8.5 h baseline -- itself extrapolated from a 90-second request-rate
sample -- by the 4.9x concurrency ratio. Two stacked extrapolations; the real
end-to-end run does not support it. The 4.9x concurrency gain is real and measured.
The absolute wall-clock number derived from it was not. Use 8.2 h.

Nothing above this line that is a *measured concurrency* figure is affected. Every
*projected hour* figure above is superseded by this section.

## Nodes and time to quote

| Nodes | Config | Remaining 90k |
|---|---|---|
| 10 | one part per node, 24 shards | **~8 h** |
| 20 | `--array=0-1`, two nodes per part | **~4 h** |

27 `ml.p5.48xlarge` were idle at the time of writing.

## Quality -- gpt-oss-120b on this node, 410 dialogues / 6,934 turns

| | this node (20k) | Priti's 10k | MiMo (53 turns) |
|---|---|---|---|
| beat followed | **93.2%** | 92.9% | 100% |
| beat partial | 5.8% | 7.0% | 0% |
| beat missed | **1.0%** | 0.1% | 0% |
| fact major | 1.2% | 1.3% | 0% |
| fact minor | 0.7% | 2.2% | 5.7% |

Dialogue level, 480 dialogues across 24 shard reports:
**passed 85.4%, for_review 14.4%, failed 0.21%**, warnings 220.

Turn-level quality reproduces Priti's baseline almost exactly (93.2% vs 92.9%
followed, 1.2% vs 1.3% major facts). So the DP4 server, vLLM 0.31.0 and the
`generate_dialogues_mimo.py` wrapper do **not** change gpt-oss's output quality.

### Two unexplained regressions -- resolve before committing 90k

1. `beat missed` **1.0% vs 0.1%** in the 10k run (10x worse).
2. Dialogue-level pass **85.4% vs 92.9%**; `for_review` 14.4% vs 6.8%.

Candidate causes, untested:
- the `20k` scenarios may simply be harder than `10k`'s;
- `--batch-size 20` per shard vs her 400 (fewer dialogues per batch changes how
  fixed per-batch passes -- language check, judge -- amortize, and may interact with
  the per-turn retry logic).

Recommended: one controlled run on `10k` scripts with this config, compared against
her existing `10k` report. That isolates scenario difficulty from configuration.
If the regression is batch size, raise `--batch-size` per shard (which also lifts
per-shard concurrency, since each shard caps at `batch_size/2` in flight).

## Verdict unchanged

gpt-oss-120b sharded remains the right choice: ~8 h/part versus MiMo's ~18 days,
at turn-level quality that matches the existing baseline. MiMo's quality edge
(100% vs 93.2% beat-followed, 0% vs 1.2% major facts) is still only 53 turns and
still not actionable.

---

# SPEED OPTIMISATION -- final measured results

All on ONE node (ip-10-20-227-40, 8x H100). No other node was ever used.

## The win: `--batch-size` per shard, 4.0x

| Config | req/s | dialogues/min | per 10k part |
|---|---|---|---|
| 1 client, batch 50 | 5.53 | 20.4 | 8.2 h |
| 24 shards, batch 20 | 5.53 | 20.4 | 8.2 h |
| **24 shards, batch 200** | **22.27** | **82** | **2.04 h** |
| 24 shards, batch 200, 4x TP2 pinned | **24.13** | **89** | **1.88 h** |

`--batch-size 200` per shard took the server from starving (`running 163,
waiting 0.0`) to saturated (`running 1024, waiting ~500`) and the GPUs from
8% to 92-100%. **This is the whole speedup.** It is now the sbatch default.

Note the subtlety: batch size does nothing on a *single* client (50 -> 400 moved
nothing, both 8%) because retry tails dominate there. It only works once many
shards run together. Both levers are needed; neither works alone.

## What did NOT work (all measured, so nobody retries them)

| Attempt | Result |
|---|---|
| `--workers` 64 -> 128 -> 400 | no effect; concurrency comes from job count (~batch/2) |
| `--max-num-seqs` 64 -> 256/replica | 166.7 -> 162.6 mean. Unchanged. `waiting` stayed 0.0 |
| `--gpu-memory-utilization` higher | KV was never binding: 1.7M tokens/replica, requests ~1,152 |
| 4x TP2 pinned vs 1x DP4 | only **1.08x**. Prefix hit 42.1% -> 47.1% |
| MiMo V2.6 Pro instead | ~70x slower |

### Why the prefix-cache idea mostly failed

Prefill is **72.8%** of all tokens processed (every turn re-sends the growing
dialogue), and the prefix cache hit rate is only **42%**. The hypothesis was that
`--data-parallel-size 4` round-robins a dialogue's consecutive turns onto different
replicas, each with its own cache. Pinning each shard to its own TP2 server raised
the hit rate only 42.1% -> 47.1% and throughput 1.08x.

So routing was not the problem -- **cache eviction** is. Within one shard ~100
dialogues are in flight at different turns, so by the time a dialogue's turn N+1
arrives, ~100 other requests have evicted its prefix. The remaining theoretical
win (prefill is 73% of compute) needs fewer interleaved dialogues per server,
which trades directly against the concurrency that produced the 4x. There is
likely an optimum between the two; it was not found.

## Final numbers to quote

    one 10k part, one node : ~1.9-2.0 h
    remaining 90k, 10 nodes: ~2 h wall clock
    remaining 90k, 20 nodes: ~1 h   (--array=0-1, two nodes per part)

Config now in `run_dialogues_fast.sbatch`: 24 shards, `--batch-size 200`,
`--workers 128`, one DP4 x TP2 server, NVMe-staged weights, `max_num_seqs 256`.
The 4x-TP2-pinned variant (`start_gptoss_x4.sh` + `run_sharded_x4.sh`) is 8%
faster and kept as an option, not the default -- 8% is not worth the extra
moving parts in a batch job.

## A failure worth recording

The first `start_gptoss_x4.sh` launched 4 servers with
`--gpus "\"device=$GPUS\""` inside a quoted heredoc. The escaped quotes survived
as literal characters, Docker never parsed the device selector, and all four
containers targeted the same GPUs: one took 79,559 MiB of GPU 0+1 and the other
three died with `WorkerProc failed to start`. Using
`--gpus all -e CUDA_VISIBLE_DEVICES=0,1` (what Priti's sbatch does) fixed it --
memory then spread evenly, 36,323 MiB on each of the 8 GPUs.

---

# MiMo trial vs gpt-oss -- measured 2026-12-10 14:28 UTC

Same `20k` scenario scripts, same `prompt_gen_v2` (re-locked for ALL patterns),
same judge. This replaces the 53-turn MiMo sample used earlier in this document.

## MiMo server config (optimised)

    --max-model-len 4096      (was 16384)
    --kv-cache-dtype fp8
    --max-num-seqs 64
    --max-tokens 1500         (must shrink to fit 4k context)
    --batch-size 64, --workers 128, TP8

    vLLM reported: GPU KV cache 99,541 tokens, Maximum concurrency 24.30x
    (was 50,072 tokens / 3.06x at 16k context)
    Observed in flight: 64 -- max_num_seqs became the limit, not KV cache.

## Turn-level quality

| metric | MiMo V2.6 Pro | gpt-oss-120b |
|---|---|---|
| dialogues judged | 100 | 7288 |
| turns | 1530 | 134838 |
| beat followed | 98.2% | 90.6% |
| beat partial | 1.8% | 8.7% |
| beat missed | 0.0% | 0.7% |
| fact major | 0.1% | 0.6% |
| fact minor | 2.4% | 0.2% |

## Dialogue-level (finished shards only)

| model | n | passed | for_review | failed |
|---|---|---|---|---|
| MiMo | 640 | 13.9% | 79.2% | 6.88% |
| gpt-oss | 4800 | 92.8% | 6.8% | 0.40% |

## Throughput

| | dialogues/min | note |
|---|---|---|
| MiMo, generic recipe (16k ctx) | 0.38 | 3 dialogues in 8 min, 3 concurrent |
| MiMo, optimised (4k + fp8) | ~8 | ~21x faster; 64 concurrent |
| gpt-oss-120b (24 shards, batch 200) | ~144 | avg since first write |

MiMo optimised is still ~18x slower than gpt-oss, so it remains unusable for
the 110k bulk run -- but the 4k-context + fp8-KV change (suggested by the team,
initially under-rated in this document) is worth ~21x and should be kept for any
future MiMo work.

## IMPORTANT: the dialogue-level numbers above are an artifact, not a quality result

Status breakdown of the MiMo trial: pass 89, fail 44, **review 507**.
Of those review cases, **472 are "judge gave no usable verdict"** -- the judge
failed to return a parseable response. The remaining problems are word-count
overruns of 1-3 words, all flagged "(allowed)".

A truncation check found **100 of 100** sampled MiMo dialogues had >=10 turns, so
the dialogues themselves were NOT cut short.

**Root cause: the `--max-tokens 1500` in this trial's config, which was required to
fit the 4096-token context.** Generation needs only ~430 tokens per turn, so it was
unaffected. But the judge must emit a verdict for EVERY turn of a 25+ turn dialogue
in a single response, and 1500 tokens truncates that, making it unparseable.

So:
- MiMo's **generation** quality is good: 98.2% beat-followed, 0.1% fact-major over
  1,530 turns (vs gpt-oss 90.6% / 0.6%). Still a filtered subset -- only the 100
  dialogues that got a usable verdict are represented -- but far stronger evidence
  than the 53-turn sample this document started with.
- MiMo's **13.9% dialogue pass rate is not a quality finding.** It measures a broken
  judge.

### If MiMo is used again

The 4k-context + fp8-KV change is worth ~21x on throughput and should be kept for
GENERATION. But it must not starve the judge:

    --max-model-len 8192  --max-tokens 3000      (judge needs room for per-turn verdicts)
    or: generate with MiMo, judge with gpt-oss on a separate endpoint

Do not reuse `--max-model-len 4096 --max-tokens 1500` for an end-to-end run that
includes judging.
