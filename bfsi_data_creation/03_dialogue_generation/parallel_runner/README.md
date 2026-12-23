# Parallel runner for the BFSI dialogue generation

This runs `prompt_gen_v3/generate_dialogues.py` over many gpt-oss-120b servers at once.
The dialogue logic, prompts and checks are unchanged: every piece runs `generate_dialogues.py` with the same settings as `run_generation.sh`.
Only the batch size and the number of processes differ.

## Why

`generate_dialogues.py` works in lock-step:

- Within a batch, every call writes turn 1, then all of them wait for the slowest before turn 2.
- Agent turns and caller turns go one after the other.
- In a retry round, only the calls that failed are written again, so the batch shrinks.

So one process keeps only a few requests at the server. In our 18-call test, 4 model copies were handling 5 requests.

The runner keeps every server full by running many small processes:

- Each part of the scripts (`10k/`, `20k/`, ...) is cut into `--shards` pieces. Each piece is `generate_dialogues.py --shard i/N`.
- Each server has a number of slots, and a free slot takes the next piece.
- A faster server does more pieces, and a server that stops answering makes its slots wait.

| | `run_generation.sh` | `run_parallel.py` (23 Dec 2026) |
|---|---|---|
| Servers | 1 | 5 nodes x 8 GPUs |
| Processes at once | 6 | 960 |
| Requests at the servers | ~5 to 50 | ~2,800 |
| Speed | ~100 calls/hour | ~9,500 to 10,000 calls/hour (5 nodes, about 120k tok/s) |

## Files

- `run_parallel.py`: the driver. Put it in `prompt_gen_v3/`, next to `generate_dialogues.py`.
- `proxy.py`: a small TCP forwarder for a server port. It lets you restart a server without failing the requests sent to it.

## Run

```bash
cd prompt_gen_v3          # with ../scenario_generation/mapping next to it, as in RUN_GUIDE.md
python3 run_parallel.py \
    --scripts-root <scenarios_110k_flow_2026-12-21/scripts> \
    --out-root <dialogues> \
    --servers http://<node-a>:8100/v1=192,http://<node-b>:8100/v1=192 \
    --shards 128 --batch-size 16 --workers 16
```

- `--shards 128` cuts each part of about 10k calls into pieces of about 80 calls.
- 192 slots per 8-GPU server kept the GPUs at about 100% for us. Running the driver on one node takes about 0.5 GB of RAM per slot.
- Options after `--` go to `generate_dialogues.py`. For example, `-- --per-scenario 1` makes a small test.

## Resuming, progress and changing servers

- **Resuming:** run the same command again. Finished pieces are listed in `<out-root>/.pieces_done`. Within a piece, finished calls are skipped by `generate_dialogues.py`.
- **Progress:**
  - `<out-root>/driver.log` has one line per finished piece and a status line every 10 minutes.
  - `python3 progress.py --out <out-root>/<part> --scripts <scripts-root>/<part>` shows passed, for review and failed per scenario.
- **Adding or removing servers while running:** edit `<out-root>/slots.json` (`{"<url>": <slots>}`). The driver reads it every 10 seconds.
  - Retry rounds shrink the batches, so the requests at a server fall over time. Raising the slots puts them back up.
  - A slot above the new number stops after its current piece, which can take a few hours.
- **Known gap:** a slot whose server is down waits for it and keeps its piece. If a server is removed for good, restart the driver so those pieces go to other servers.

## Restarting a server without failing calls

`generate_dialogues.py` retries a failed request 3 times within about 12 seconds. A server that is restarted directly therefore sends its in-flight calls to `_failed/`. To avoid that, put `proxy.py` in front of the server port:

```bash
echo "<other-node>:8100" > backends.txt                          # send this node's traffic to the other servers
docker rm -f <server>                                            # stop the server
python3 proxy.py 8100 backends.txt &                             # take over the port at once
# start the new server on port 8101; when it answers:
echo "127.0.0.1:8101" > backends.txt                             # this node's traffic goes to it again
```

The proxy reads `backends.txt` for every new connection, so routes change without a restart.

## Server settings that worked (vLLM 0.35.0, H100 80 GB)

```
--tensor-parallel-size 1 --data-parallel-size 8 --max-model-len 8192 --gpu-memory-utilization 0.92
```

- One GPU per copy gave about 27k tok/s per node under load. Two GPUs per copy gave about 22k.
- With `--tensor-parallel-size 2`, add `--disable-custom-all-reduce` and `VLLM_ALLREDUCE_USE_SYMM_MEM=0`. Without them, startup fails on some nodes with `CUDA_ERROR_NOT_PERMITTED`.

## Pass rates seen (22 Dec release, 18-call test)

- First try: 9 of 18. After up to 4 attempts: 17 of 18 passed and 1 went to `_review/`.
- In the full run, about 52% passed on the first try, so a call needs about 1.9 attempts on average.
- Most first-try misses are the judge's fact check: the agent states more than the policy clause, for example "the sum insured is the maximum payable" in S02.
