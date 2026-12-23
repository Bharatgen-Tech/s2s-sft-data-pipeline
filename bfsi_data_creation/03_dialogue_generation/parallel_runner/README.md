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

| | `run_generation.sh` | `run_parallel.py`, 5 nodes | `run_parallel.py` + `lb.py`, 12 nodes |
|---|---|---|---|
| Servers | 1 | 5 nodes x 8 GPUs | 12 nodes x 8 GPUs |
| Processes at once | 6 | 1,408 | 2,200 to 3,000 |
| Requests at the servers | ~5 to 50 | ~4,000 | ~8,800 |
| Speed | ~100 calls/hour | ~5,500 calls/hour (112k tok/s) | ~13,000 calls/hour (266k tok/s) |

One finished call takes about 86 model requests (about 77k tokens): split turns, turn retries, the language and clipped-line passes, the polish step, the judge and the fact check, and about 1.9 attempts per call.

## Files

- `run_parallel.py`: the driver. Put it in `prompt_gen_v3/`, next to `generate_dialogues.py`.
- `lb.py`: a load balancer with health checks in front of all the servers (24 Dec 2026). Use this one; see below.
- `proxy.py`: a small TCP forwarder for one server port, to restart that server without failing its requests. `lb.py` covers this too.
- `clean_superseded.py`: after a rerun with `--retry-failed`, moves the old `_review/` and `_failed/` copies of calls that now have a newer result to `_superseded/`.

## Run

The recommended setup is one balancer in front of every server, with the driver sending all requests to it:

```bash
# on the driver node: one host:port per line, read again every 5 seconds
printf '%s\n' <node-a>:8100 <node-b>:8100 <node-c>:8100 > lb_backends.txt
python3 lb.py 8110 lb_backends.txt &

cd prompt_gen_v3
python3 run_parallel.py \
    --scripts-root <scenarios_110k_flow_2026-12-21/scripts> \
    --out-root <dialogues> \
    --servers http://<driver-node>:8110/v1=2200 \
    --shards 512 --batch-size 16 --workers 16
```

- Run the driver container with `--network host`, or it cannot reach the balancer.
- Use enough shards that pieces keep waiting in the queue: with fewer pieces than slots, every piece is handed out at the start and new servers get nothing to do.
- Each slot is one `generate_dialogues.py` process of about 0.55 GB of RAM: 3,000 slots used 1.7 of 2 TB on our driver node, so we ran 2,200.

Without the balancer, give each server its own slots:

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
- **Known gap without the balancer:** a slot whose server is down waits for it and keeps its piece. With `lb.py` this does not happen.

## Servers that stop (lb.py)

Other jobs on shared nodes may stop our servers. `lb.py` keeps the run going:

- Every 5 seconds it sends `GET /v1/models` to each server and uses only the ones that answer.
- Each request goes to the healthy server with the fewest open requests. If a connection is refused, the server is marked down at once and the next one is tried.
- The requests running on a server that stops fail once. `generate_dialogues.py` retries them, and the retries go to the other servers.
- A server that comes back is used again within 5 seconds. To add or remove a server, edit `lb_backends.txt`; nothing needs a restart.
- Its log shows each server going UP or DOWN, and the open requests per server every 10 minutes.
- The driver node is the one weak point: if the driver or the balancer is stopped, run the same command again and it resumes.

## Rerunning the review and failed calls

```bash
python3 run_parallel.py ... --servers http://<driver-node>:8110/v1=704 --shards 64 --batch-size 16 --workers 16 -- --retry-failed
python3 clean_superseded.py <dialogues>          # dry run: prints what would move
python3 clean_superseded.py <dialogues> --do
```

- `--retry-failed` redoes only the calls whose latest status is review or fail; passed calls are skipped.
- Use a different `--shards` from the main run, so the pieces are not already in `.pieces_done`.
- `progress.py` takes the newest report for each call, so its counts are right before the cleanup too.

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

## Server settings that worked (vLLM 0.35.0, also 0.28 to 0.31; H100 80 GB)

```
--tensor-parallel-size 1 --data-parallel-size 8 --max-model-len 8192 --gpu-memory-utilization 0.92
```

- One GPU per copy gave about 27k tok/s per node under load. Two GPUs per copy gave about 22k.
- With `--tensor-parallel-size 2`, add `--disable-custom-all-reduce` and `VLLM_ALLREDUCE_USE_SYMM_MEM=0`. Without them, startup fails on some nodes with `CUDA_ERROR_NOT_PERMITTED`.

## Full run results (110k scripts, 22 Dec release, 23 to 24 Dec 2026)

Before the rerun of review and failed calls: 99,174 passed (90.2%), 8,109 for review (7.4%), 2,717 failed (2.5%).

| Scenario | Scripts | Passed | Pass rate |
|---|---|---|---|
| S10 | 7,918 | 7,816 | 99% |
| S04 | 15,826 | 15,161 | 96% |
| S05 | 17,995 | 16,874 | 94% |
| S11 | 11,662 | 10,955 | 94% |
| S12 | 10,953 | 10,305 | 94% |
| S01 | 11,472 | 10,221 | 89% |
| S06 | 11,471 | 9,970 | 87% |
| S02 | 14,076 | 11,254 | 80% |
| S08 | 8,627 | 6,618 | 77% |

## Pass rates seen (22 Dec release, 18-call test)

- First try: 9 of 18. After up to 4 attempts: 17 of 18 passed and 1 went to `_review/`.
- In the full run, about 52% passed on the first try, so a call needs about 1.9 attempts on average.
- Most first-try misses are the judge's fact check: the agent states more than the policy clause, for example "the sum insured is the maximum payable" in S02.
