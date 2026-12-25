# Chit-chat v2: audio render and review repair

## render_cc/ (audio)
- `prep_cc.py <dialogues> <voices.tsv> <render root> --status passed`: takes the dialogues with that writer status and
  gives each one voices from the list. It matches gender, never puts the same voice or a sound-alike in one dialogue,
  prefers different datasets, takes the least-used voice first, and counts slow voices (under 2.8 words/s) as 1.5 uses.
  Backchannels outside the sound list become "Mm.". It adds to `jobs.tsv` and keeps the ids already there.
- `render_cc.py`: the multi-node queue of `tts_render_fast/render_full.py` (claims with leases, take-over of stopped nodes,
  `done/` written after the S3 upload). Per dialogue: `render3.py` -> `barge.py` -> `relayout.py` -> `denoise_full.py`, then
  `dialogue.wav` (stereo), `dialogue_mono.wav`, `timeline.json`, `dialogue.json` to S3.
- `barge.py` needs gpt-oss (`LLM_URLS`) for the words after each cut-off. With `ASR_URL` set it sends audio to
  `asr_server.py` (faster-whisper large-v3 on the GPU, one per GPU on 8191+, `lb.py` on 8190, started by `start_asr.sh`)
  instead of loading Whisper on the CPU in every process, which left the GPUs idle. Same words on a test of 8 clips, word
  end times within 39 ms, 5.3 s against 144 s.

## repair/ (review dialogues)
- `repair_review.py`: rewrites the turns named by the writer's last judge (from `<id>.log`) with `gen_chat2.py`'s own
  `write_turn`, then runs `gen_chat2.py`'s judge loop. The old version is kept as `<id>.review1.json`.
- `run_repair.py`: slot-based driver, live slot count in `dialogues/repair_slots.txt`, resumable.
