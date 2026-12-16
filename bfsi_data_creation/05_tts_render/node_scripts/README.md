# Parallel Fish Audio rendering (node scripts)

How the audio was rendered fast without GPU idle gaps: the renderer writes its output only at the end of a run, so a part is cut into chunks of 100 dialogues and 8 chunks run at the same time, each against the 8 Fish servers (one per GPU, ports 8191-8198) with 16 renderer threads, and every finished chunk is checked and uploaded to S3 right away.

```
render_chunked_g2.sh <srcdir> <name> <s3prefix>       cut the part into chunks of 100 (gender_prep2.py), then xargs -P 8 chunk_worker_g2.sh per chunk
  gender_prep2.py          reads the dialogue text, decides agent/customer gender from "sir/madam/ma'am", names chunks n####_<AgentGender><CustomerGender>
  chunk_worker_g2.sh       renders one chunk with the matching SIES+Spont voice pools (pools_gender2.env), checks voice gender and distinct voices against voice_registry.jsonl, uploads to S3
queue_A2n.sh             runs several parts, then the review sets, one after another on a node
```
Fix passes (re-rendering dialogues that used a dropped voice or had a flagged turn): `fix2_select.py` (choose), `fix2_run.sh` (run), with `gender_prep3.py`, `chunk_worker_g3.sh` (IndicTIMIT pools, `pools_gender.env`) and `chunk_worker_g4.sh` (SIES+Spont pools).
The scripts expect the work folder `/nvme/dhruv_gen` (replace it where that path does not exist, for example `/opt/dlami/nvme/dhruv_gen`), the renderer in `insurance_gen` (`I=`), and the 8 Fish servers up.
