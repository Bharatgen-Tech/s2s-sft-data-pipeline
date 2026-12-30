#!/bin/bash
# runs ON a judge node: 4-bit Qwen, expert parallel (dp 8), no speculative decoding, recurrent state in bf16. 29 Dec: 8,300-9,200 tok/s per node under production load vs ~5,250 for tp8 + MTP. $1 = model dir
docker rm -f dhruv.patil-judge >/dev/null 2>&1
docker run -d --gpus all --name dhruv.patil-judge --label owner=dhruv.patil --restart unless-stopped --ipc=host --ulimit nofile=1048576 -p 8200:8000 -v $1:/models:ro vllm/vllm-openai:v0.36.0 \
 --model /models/Qwen3.5-397B-A17B-GPTQ-Int4 --served-model-name judge --max-model-len 32768 --kv-cache-dtype fp8 --quantization moe_wna16 --language-model-only -dp 8 --enable-expert-parallel \
 --mamba-ssm-cache-dtype bfloat16 --enable-prefix-caching --gpu-memory-utilization 0.90 --max-num-seqs 60 \
 --reasoning-parser qwen3 --reasoning-config '{"reasoning_start_str":"<think>","reasoning_end_str":"\n\nI have checked enough; now I write the final JSON.\n</think>\n\n"}'
