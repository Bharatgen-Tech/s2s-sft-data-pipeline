# BFSI copy of the dialogue-to-audio tool (20 Dec 2026, updated 22 Dec)

Copied from `/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/` (untouched; the files as copied are in `original/`).

| Changed | Original | This copy |
|---|---|---|
| Backchannel timing | starts before the agent's phrase ends | starts where the voice ends; the agent goes on where the backchannel ends |
| Backchannel length and loudness | not read | `duration_scale` (pitch kept) and `gain_db` from our dialogue files |
| Stretched backchannel | lines under 6 words are not checked | taken again, up to 6 times, while it stays near full loudness for over 0.30 s (`BC_TRIES`, `BC_MAX_HELD`) |
| Loudness per emotion | every line at the same loudness | the acoustic mapping's value, middle of its range (`loudness_by_emotion.json`, made by `build_loudness.py`); a backchannel's `gain_db` is added to it |
| Emotion tags | some get words added ("worried" is sent as "worried, concerned") | sent as written; only "with a clear Indian English accent" is added, as before |

| Takes per line (21 Dec) | one take | `PAUSE_TAKES` takes (8 in our runs); `choose_takes.py` keeps the one whose pauses and pitch before commas fit best (Whisper word times) |
| Line speed (22 Dec) | `duration_scale` only on backchannels | also applied to whole lines |
| Comma rise (22 Dec) | none | a word before a mid-line comma gets the Indian English rise (H*LH: +1.5 / -1 / +3 semitones), no lengthening; words that already rise are left alone |
| Gentle "Hello" (22 Dec) | none | a mild rise (+1.2 semitones, last syllable 1.2x) on the opening "Hello," of a share of anxious or worried callers (`HELLO_SHARE`, 0.5 for now) |
| Mumbled read-back (22 Dec) | none | a caller repeating the agent's just-explained phrase as a statement slides into the disappointed values (slower, lower, quieter) and eases back; a sir/ma'am right after it is cut |
| Agent voices (22 Dec) | - | sies_F751 and sies_F7 are not used as agents (`make_samples.py`) |

The three 22 Dec rules are in `comma_rule.py`, run by `reassemble.py` after voicing, with safeguards (pitch limited to the speaker's range, a line is put back as voiced if an edited word jumps more than 5 semitones, only the edited words are re-synthesised). Spec: `../scenario_generation/mapping/prosody_rules.json`. The acoustic mapping (`emotions_spec.json`) is not changed.

**Requirements:** `requirements.txt`. Praat (`praat-parselmouth`) is not in the docker image: `in_container.sh` points `PYTHONPATH` to an unpacked copy on FSx; elsewhere, `pip install praat-parselmouth` in the container. Without it, `reassemble.py` stops with an error; `PROSODY=0` voices without the three rules.

Settings passed into the container: `BC_TRIES`, `BC_MAX_HELD`, `PAUSE_TAKES`, `PROSODY`, `HELLO_SHARE`, `OMP_NUM_THREADS` (8 by default; more makes the Praat step crawl on a busy node), `PYTHONPATH`.

Not changed: `speech_rate` is still not used.

Run from this folder. It uses the Drama 3 server already running on node 9, GPU 3 (ask Priti first):

    OUT=<folder under BFSI/results> ./in_container.sh python3 dialogues_to_audio.py <dialogue folder> <same OUT, full path> --personas <p.json> --workers 32 --servers url:http://127.0.0.1:8023 --python python3

Test of 200 backchannels: `../../results/tts_backchannel_test_2026-12-20/` (`make_test.py`, `check_test.py`).

Pitch and speed per emotion: `pick_forty.py`, `pick_extra.py`, `measure_emotions.py`; results in `../../results/tts_pitch_speed_2026-12-20/emotion_measures.txt`.

Wording test (20 Dec 2026): `make_wording_test.py`, `measure_wording.py`, `check_words.py`; 432 clips in `../../results/tts_wording_test_2026-12-20/`. Stronger tag wording moves pitch and speed
only a little (strongest: disappointed -0.8 st and -8%, happy +1.6 st and +1%, empathetic -0.2 st and -5%, reassuring -0.2 st and -3%), well short of the mapping. Nothing in the tool was changed.
