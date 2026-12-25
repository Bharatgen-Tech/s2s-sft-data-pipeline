# Overnight chain (24-25 Dec 2026)

`night.py` runs one night of work across many 8-GPU nodes, phase by phase, and frees the GPUs at the end.
It keeps its state in `night_state.json` and its log in `night.log`, so it can be stopped and started again at any phase.

| Phase | What happens |
|---|---|
| 1 | wait for the BFSI render queue (`BFSI_v3/render_full`) to finish |
| 2 | GPT nodes -> gpt-oss-120b (`start_gptoss_node.sh`), render nodes -> chit-chat render (`start_cc_node.sh`) |
| 3 | wait for the chit-chat render |
| 4 | all nodes -> gpt-oss; 40k caller-first dialogues with `prompt_gen_v3/run_parallel.py`, then one retry round |
| 5 | `prep_full.py` + `rename_parts.py` (parts `caller40k_<part>`, 92 voices); nodes back to Drama 3; `start_render_node.sh` |
| 6 | chit-chat failures requeued once, repaired dialogues added (`prep_cc.py --status passed`); wait for both queues |
| 7 | free every GPU while waiting for the 30k altid scenarios; then all nodes -> gpt-oss, 30k dialogues |
| 8 | 30k retry round |
| 9 | 30k render prep (parts `altid30k_<part>`), nodes -> Drama 3, render |
| 10 | when the 30k render is done: stop every `owner=dhruv.patil` container on every node, and the balancer |

Setup: copy `nodes.env.example` to `nodes.env` and fill in the node IPs (GPT, REN, KEEP). `gpu_watch.sh` reads
`nodes.txt` (last two octets per node) and logs per-node GPU use every 5 minutes. Both files stay out of git.
The gpt-oss balancer is `tts_render_fast/lb.py` on port 8110, with its backends file at `LB` in `night.py`.

Lesson from the night: `start_cc_node.sh` stops the Whisper small.en service on 8090 that the BFSI render needs,
so do not run the chit-chat and BFSI renders on the same node.
