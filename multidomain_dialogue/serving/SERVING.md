# Serving the Qwen writer/judge and the gpt-oss planner (30 Dec 2026)

All servers are plain `docker run` on whole 8×H100 nodes. No SLURM. Containers carry `--label owner=dhruv.patil` and the name prefix `dhruv.patil-`.

## Qwen3.5-397B-A17B, 4-bit GPTQ (Int4): writer and judge

**Use 4-bit GPTQ (Int4).** It is not FP4: NVFP4 needs Blackwell GPUs (B200/GB200), and on H100 it does not run fast.

Fastest setup measured on 8×H100: `serving/run_judge_ep.sh <model_dir>`
- vLLM image `vllm/vllm-openai:v0.36.0`. v0.30 runs Int4 at about half speed.
- `-dp 8 --enable-expert-parallel`: expert parallel across 8 data-parallel ranks, no tensor parallel.
- `--quantization moe_wna16 --kv-cache-dtype fp8 --mamba-ssm-cache-dtype bfloat16 --enable-prefix-caching --language-model-only`
- `--max-num-seqs 60` per rank (480 per node), `--gpu-memory-utilization 0.90`, `--max-model-len 32768`
- No MTP / speculative decoding. It is slower under heavy batch load.
- `--reasoning-parser qwen3` plus a `--reasoning-config` that ends thinking cleanly when a thinking budget is hit.
  Clients pass `thinking_token_budget` (judge 3000, writer 2000).

| setup (8×H100, production load) | output tok/s per node | preemptions |
|---|---|---|
| FP8, tp8 + MTP | 4,540 | 0 |
| Int4, tp8 + MTP | 5,250 | 0 |
| **Int4, dp8 expert parallel, 60 seqs/rank** | **~8,500** | 0 |
| same, 68 seqs/rank | 7,900 | some |
| same, 96 seqs/rank | 6,300 | many |

Model download (about 236 GB) is in `ops/start_int4_node.sh`. That script also refuses a busy node and guards it: if another user's SLURM job lands, it removes our container and takes the node out of `judge_urls.txt`.
Measure a node with `serving/meter.sh SECONDS`: tok/s, running, waiting, preemptions, KV use.

## gpt-oss-120b: planner and SODA checker
One container per GPU, ports 8100 to 8107:
`docker run -d --gpus device=$g -p $((8100+g)):8000 -e HF_HUB_OFFLINE=1 vllm/vllm-openai:v0.31.0 --model openai/gpt-oss-120b --max-model-len 24576 --gpu-memory-utilization 0.92 --max-num-seqs 256`
With 16 Qwen nodes, a single planner node becomes the bottleneck: plans queue and the Qwen nodes run short of work. Use one planner node per about 8 Qwen nodes.

## Operations (`ops/`)
- `overnight.py`: scheduler. Starts one generator per domain, shares workers by how far behind each domain is (FIRST_H), and stops at TARGET_H.
- `yield_guard.sh` (every 20 s) and `grab_empty.sh` (every 5 min; pause with the file `grab_off`): leave a node at once for others' jobs, take empty nodes.
- `hourly.sh`: status in one shot. `sync_fsx.sh`: hourly copy of approved dialogues to /fsx.
