# BFSI insurance call data: how the 110k dialogues and about 3,900 hours of audio were made

Everything needed to repeat the BFSI run, step by step: design mapping, scenario scripts, dialogue generation, model hosting, speech rendering and checks.
Code only: no scenarios, dialogues, audio or model weights are in this folder (the data is on S3 under `s3://bg-speech-data/admin/SFT-data/BFSI_final/`).
`01_mapping/`, `02_scenario_generation/` and `03_dialogue_generation/prompt_gen_v2/` are Priti Raychoudhury's design and code (copied from her `S2S_dec_release/BFSI`, 16 Dec 2026); the rest was written during the run.
Paths such as `/fsx/...` and `/nvme/dhruv_gen` are the cluster defaults used for the run; override them with the variables inside each script.

```
 mapping        scenarios            dialogues                 audio                      checks
 (design)  ->   (CPU, no model) ->   (LLM: MiMo / gpt-oss) ->  (Fish Audio Drama-3, TTS) -> (gender, voices, speed, files)
 01_mapping     02_scenario_generation  03_dialogue_generation  05_tts_render              06_quality_checks
                                        04_hosting (starts the LLM and the TTS servers)
```

What was produced: 110,000 dialogues in 11 parts (`10k` ... `110k`, about 10,000 each; 109,516 rendered), each as stereo (customer left, agent right) and mono audio with timeline.json, about 3,900 hours in total, plus a `review/<part>/` set per part.

## Step 1. Design mapping (`01_mapping/`)
`BFSI Dialogue Mapping_narrowed.html` is the design dashboard: how a caller's emotion moves turn by turn, which agent act moves it (A helpful, B unwelcome facts, C mistakes), the acoustic target per emotion, 12 scenarios x 8 patterns = 52 turn plans, turn-taking rules (backchannels, cut-ins) and the TTS tag rules.
`source/` holds its data (`*.json`) and `build_data.py`, which rebuilds the dashboard data. `policies/`, `question_bank/` and `inventory/` hold the policy clauses and questions the scripts quote; `tools/` extracts clauses from the policy PDFs.

## Step 2. Scenario scripts (`02_scenario_generation/`, CPU, about 8 minutes)
```bash
cd 02_scenario_generation
python3 generate_scenarios.py --policies ../01_mapping/policies/policies.json      # writes 110,000 scripts to ../scenarios_100k/
```
One script per dialogue: scene, turn-by-turn beats with emotion and acoustic target, inline emotion tags, the policy clauses to use, backchannels, pauses and a word target per turn. Same seed gives the same output (default `--seed 7`). No two scripts share all of: plan, policy, question, customer persona, names and city. Build all parts in one run so uniqueness is checked across them.

## Step 3. Host the language model (`04_hosting/`)
The dialogues were written by MiMo V2.6 Pro (and gpt-oss-120b for the early trials). Both are served with vLLM, one OpenAI-compatible endpoint per node.
```bash
bash 04_hosting/start_mimo_optimised.sh            # MiMo V2.6 Pro, TP8, max-model-len 4096, fp8 KV cache, port 8812 (about 12x more concurrent requests than the generic recipe)
bash 04_hosting/start_gptoss_dp4.sh 8000           # gpt-oss-120b, 4 data-parallel replicas behind one URL, port 8000
curl -s http://127.0.0.1:8812/v1/models            # check it is up
```
Weights load from node-local NVMe (much faster than /fsx). Containers are named `<user>-...` with a label `owner=<user>` so each person only stops their own.

## Step 4. Generate the dialogues (`03_dialogue_generation/`)
`prompt_gen_v2/generate_dialogues.py` (locked 10 Dec) turns each script into a dialogue, one turn per model call, checks every turn, has the model judge the whole call against its script and retries failures. See `prompt_gen_v2/README_run.md` and `HANDOVER_dialogues.md` for the options.
`run_110k/generate_dialogues_mimo.py` runs it against MiMo without forking it: it patches three gpt-oss-only assumptions at runtime (it drops `reasoning_effort`, turns MiMo's thinking off with `enable_thinking: false` while keeping the JSON schema, and treats an empty answer as an error to retry).
```bash
PARTS="20k 40k 60k 80k 100k" bash 03_dialogue_generation/run_110k/run_all_parts.sh   # one node, 24 shards per part
sbatch 03_dialogue_generation/run_110k/run_dialogues_2node.sbatch                    # or two nodes with Slurm
```
`progress_watch.sh` prints progress; `MIMO_vs_GPTOSS.md` compares the two models on the same scripts. The full 110k run used two 8xH100 nodes. Each dialogue is checked turn by turn and judged against its script; it ends as passed, `_review` (passed the checks, not the judge) or failed, and reruns continue where they stopped. The `_review` dialogues were rendered too, as the `review/<part>/` audio sets.

## Step 5. Host the speech model (`04_hosting/start_fish_drama3_node.sh`)
Fish Audio Drama-3 through vllm-omni, one server per GPU (ports 8191 to 8198):
```bash
bash 04_hosting/start_fish_drama3_node.sh          # image vllm/vllm-omni:v0.32.0, `vllm serve fishaudio/drama-3 --omni`
curl -s http://127.0.0.1:8191/v1/models            # expect fishaudio/drama-3
```
Weights are read from a node-local cache (`HUB=`, mounted read-only, `HF_HUB_OFFLINE=1`). Reference voices are sent to the server as base64 data URIs, so no media path has to be mounted. `GPUS=`/`NGPU=` choose the GPUs.

## Step 6. Render the audio (`05_tts_render/`)
`dialogues_to_audio.py <dialogues> <out> --servers url:http://host:8191,... --python <venv>` chooses voices, renders every turn with `drama3_render.py` (inline `[emotion]` tags, voice cloning from the registry), and assembles stereo and mono with `reassemble.py`. Output per dialogue: `dialogue.wav`, `dialogue_mono.wav`, `timeline.json`, `dialogue.json`; plus `manifest.csv`.
- **Voices:** `voice_registry.jsonl` lists 435 voices (SIES 142, Svarah 195 incl. the `spont_*` ones, IndicTIMIT 78, IndicTTS 19, bgstudio 1) with gender, age group, accent and reference text. `node_scripts/pools_gender2.env` holds the gender pools used for the final run (agent and customer, female and male; 19 SIES/Spont voices that produced loops or skipped phrases removed).
- **Gender matching:** the customer's gender comes from the agent's "sir/madam/ma'am" and the agent's from the customer's, which `node_scripts/gender_prep3.py` reads from the dialogue text (hash fallback for the rare ambiguous ones). Each dialogue is rendered with a female or male voice from the matching pool; the same voice is never used in both roles.
- **Reference audio is not in git.** The renderer clones each voice from a short reference clip: `voice_refs/<voice_id>.wav` (435 files, about 327 MB; `voice_registry.jsonl` lists the path of each) and `drama3_refs_tight/` (clip and text for the default pool, about 56 MB). They are on S3 at `s3://bg-speech-data/admin/SFT-data/BFSI_final/voices/` (`voice_refs/` 435 files, `drama3_refs_tight/` 98 files, `voice_pool_new.jsonl`). Copy them next to `dialogues_to_audio.py`:
  ```bash
  S3=s3://bg-speech-data/admin/SFT-data/BFSI_final/voices
  aws s3 sync $S3/voice_refs        05_tts_render/voice_refs/
  aws s3 sync $S3/drama3_refs_tight 05_tts_render/drama3_refs_tight/
  ```
  (the same files are in `/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/` on the cluster) (or rebuild the registry with `build_voice_registry.py` from the `Voice_Selection_Long` folder). `voice_pool_new.jsonl` is the renderer's default pool, used only when no `--agent-voice`/`--customer-voice` is given; the BFSI run always passed the pools in `node_scripts/pools_gender2.env`.
- **Cloned samples of the selected voices** (what each voice sounds like as an agent and as a customer, about 30 s each, made with Fish Audio Drama-3): `s3://bg-speech-data/admin/SFT-data/BFSI_final/voices/cloned_selected/` has `cloned_long/<voice_id>_agent.wav` and `_customer.wav` for the 245 voices of the final pools (212 SIES/Spont, 33 IndicTIMIT; the 21 dropped voices are not included), `voices_selected.csv` and `selected_voice_ids.txt`. The full set of all 435 is in `/fsx/speech_data/team_folders/dhruv.patil/Voice_Selection_Long/` on the cluster.
- **Null `pause_ms`:** null means "no set gap" and is 0 ms (`reassemble.py`; `NULL_PAUSE_MS` overrides it for tests).
- **Glitch retries:** `drama3_render.py` checks words per second for every turn of 6 or more words and re-synthesizes up to 4 times when it is above 4.9 (skipped words) or below 1.4 (a loop). Variables: `QC_TRIES`, `QC_MIN_WPS`, `QC_MAX_WPS`, `QC_LOG`.
- **Batches:** `node_scripts/render_chunked_g2.sh` + `chunk_worker_g4.sh` split a part into chunks of 100 dialogues (named `<prefix>NNNN_<AgentGender><CustomerGender>`), render 8 chunks in parallel (one per GPU), check voice gender and distinctness against the registry, and upload each chunk as soon as it is done. `queue_A2n.sh` queues several parts and the review sets on a node. Output goes to `s3://bg-speech-data/admin/SFT-data/BFSI_final/<part>/` and `review/<part>/`. One node rendered about 190 dialogues per minute.
- **Re-rendering:** `fix2_select.py` finds every dialogue that used a dropped voice or has a flagged turn, and `fix2_run.sh` re-renders only those.
- Node A paths: scripts use `/nvme/dhruv_gen`; on nodes where that does not exist (for example `/opt/dlami/nvme`), replace the prefix.

## Step 7. Quality checks (`06_quality_checks/`)
`final_check.py` / `final_check_run.sh` run over everything rendered and report: missing or unreadable files, dropped voices, the same voice in both roles, gender mismatch against the text cue, turn-count mismatch against the source dialogue, flagged turns and coverage of the source. Result of the last run on 109,516 dialogues: 0 gender mismatches, 0 same-voice, 0 dropped-voice, 0 missing or unreadable files, 0 turn-count mismatches; 23 dialogues still had one flagged turn and 2 `60k` dialogues were missing.
`asr_check.py` (faster-whisper large-v3) compares the transcript with the text; it finds subtle skips and inserted phrases that the speed check cannot. It needs a free GPU and was not run on the full set. `audio_probe.py` prints duration and level of a clip.

## Known limitations
- The calls share one skeleton: all 52 plans open with greet, question, "let me check", ID digits, and end with a policy answer and a close. Variety is in the scene, persona, policy and emotion, not in the call shape (measured on 240 dialogues: 99.6% ask for the last four digits, 100% say "give me a minute", about half end with the same four closing lines).
- `60k` and `70k` mix two voice families (IndicTIMIT and SIES/Spont) across dialogues.
- `timeline.json` carries placeholder `intent` (`S00`) and `arc` (`linguist`), and the advisor/customer names are swapped; the scenario folder (S01...) is only in the source path.
- The speed check is a lower bound on glitches.
