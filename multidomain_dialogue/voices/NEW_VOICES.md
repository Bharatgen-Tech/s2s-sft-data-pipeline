# New voice pool (voices_v2): how it was built

Built 30–31 Dec 2026 for cloning with Fish Drama 3 in the duplex renders.
**Status (31 Dec, afternoon):** the linguist liked the new voices, and the pool was widened to **1,312 voices** (v3, below). Renders will not use the old pool. Renders will not use the old pool: The old pool (Svarah, SIES, IndicTIMIT; `insurance_gen/voice_registry.jsonl`) is not used. The user decided this after listening to both pools.

## Files

| What | Where |
|---|---|
| New-only registry (64 voices, used by `render_encode.sh` by default) | `voices/voice_registry_new_only.jsonl` here; `/fsx/speech_data/team_folders/dhruv.patil/sft-data/voices_v2/voice_registry_new_only.jsonl` |
| Old + new registry (499) | `voices/voice_registry_v2.jsonl`; fsx `voices_v2/voice_registry_v2.jsonl` |
| Reference clips that are not on fsx DATA2 (online sets) | fsx `voices_v2/refs/` |
| Scores for every candidate (108) | `voices/react2_scores.json`; fsx `voices_v2/react2.json` |
| Scripts | `voices/tools/` (listed at the end) |

## Step 1: collect candidates (108 clips)

| Source | Where it came from | Candidates |
|---|---|---|
| IndicVoices-R (AI4Bharat), Hindi | `/fsx/speech_data/DATA2/indicvoices-r/indicvoices-r/hindi/train/audios/` | 90 |
| Rasa (AI4Bharat expressive TTS) | `/fsx/speech_data/DATA2/rasa/` | 12 |
| Online (Hugging Face) | `En1gma02/indian_accent_english`, `SPRINGLab/IndicTTS-English`, `SPRINGLab/IndicTTS-Hindi` | 6 |

- **Clip selection:** we only took clips that already had a checked transcript. These came from the team's F5-TTS evaluation lists, so the reference text matches the audio. Reading the full 62 GB Rasa parquet was too slow, which is why the lists were used.
- **Clip filters:**
  - length 4–12 s;
  - transcript 50–170 characters;
  - one speaker per clip;
  - one clip per speaker.
- **Not used:** LIMMITS 2024 (`iAkashPaul/limmits-2024`), because its rows could not be downloaded.
- `look.py` and `look2.py` were used to read the parquet schemas.

## Step 2: emotion reaction test (`tools/react2.py`)

- **Why:** a cloned voice is only useful for duplex data if it follows the emotion direction. Some references give a flat clone whatever the direction says. That was the "monotone Akhil" complaint.
- **Method:**
  - Each reference clip is cloned twice with Drama 3 (local server, `127.0.0.1:8023`).
  - Both renders say the same sentence: *"Wait, are you serious? They actually gave us the whole day off tomorrow?"*
  - **calm** direction: `[Calm, flat, quiet, slow, low energy, natural Indian English accent]`
  - **hot** direction: `[Excited, loud, fast, high energy, big rises and falls in pitch, natural Indian English accent]`

**Measurements** (`tools/f0.py`, `feat()` in `react2.py`):

1. **Pitch (F0):**
   - audio resampled to 16 kHz;
   - 40 ms frames every 10 ms;
   - autocorrelation search over 70–400 Hz;
   - a frame is voiced if its peak is at least 0.45 of the frame energy;
   - the value used is the median F0 over voiced frames.
2. **Loudness:**
   - RMS in 20 ms frames;
   - only frames above 10% of the loudest frame are kept, so silence is skipped;
   - the mean of those frames, in dB.
3. **Length** of each render. This was recorded but is not part of the score.

**Score:**

```
pitch_up_st = 12 * log2(F0_hot / F0_calm)      # semitones
louder_db   = dB_hot - dB_calm
react       = pitch_up_st + 0.5 * louder_db
```

**Reference points from the old pool** (435 voices, `tools/react.py`):
- median about 7.3;
- bottom 10% below 3.5;
- Akhil (sies_M717) scored 11.7, so his flat lines came from energy-3 directions, not from the voice. That was fixed separately in the energy map.

## Step 3: select (64 kept)

| Source | Scored | Median react | react ≥ 5 | Kept after gender filter |
|---|---|---|---|---|
| IndicVoices-R | 90 | 6.5 | 61 | 54 (28 M, 26 F) |
| Rasa | 12 | 11.1 | 10 | 5 (4 M, 1 F) |
| Online | 6 | 7.5 | 5 | 5 (2 M, 3 F) |
| **Total** | 108 | | 76 | **64** (34 M, 30 F), react 5.0–16.4 |

**Rules:**
- **react ≥ 5:** clearly follows the direction. The threshold sits above the old pool's weak tail.
- **Gender from calm-render F0:**
  - under 155 Hz: male;
  - over 175 Hz: female;
  - between the two: dropped as unclear. This is why only 5 of the 10 reacting Rasa voices remain.

**Registry fields:** each kept voice became a row with `voice_id`, `dataset`, `gender`, `audio_path`, `ref_text` and `react`. The `voice_id` has the prefix `v2_`.

## Step 4: listening check

- `tools/render.py` rendered about 22 voices in four forms each: reference, English, Hindi and Hinglish.
- It also rendered the same talk with old voices and with new voices.
- These went on the rubric artifact ("Duplex data rubric", tab *New samples*).
- The user listened and found the new voices better. That decision is the reason renders use the new voices only.

## Limits and next steps

- **One render per direction:** TTS output varies from run to run, so each score is noisy.
- **Crude pitch tracker:** it can jump an octave, and laughter or creaky voice can confuse it.
- **What the test does not measure:**
  - naturalness;
  - recording noise or echo;
  - how closely the clone resembles the reference speaker;
  - accent;
  - Hindi delivery, because the test sentence is English.
- **`accent` field is wrong for some voices:** it says `hindi` for all 64, including the online English voices. It needs fixing before accent-based voice matching.
- **Only 64 voices:** big renders need 300–500 so voices don't repeat across talks. The plan is to run the same test on more IndicVoices-R and Rasa speakers and to add:
  - 3 renders per direction, in English and in Hindi;
  - an ASR check (word error rate of the clone against the text) to catch garbled clones;
  - an SNR/echo check on each reference;
  - speaker similarity between the clone and the reference.

## Scripts in `tools/`

| File | Purpose |
|---|---|
| `f0.py` | pitch tracker and old-pool F0 survey |
| `react.py` | reaction test on the old 435 voices |
| `turns.py` | pitch range per turn in a rendered talk (used for the Akhil check) |
| `look.py`, `look2.py` | read Rasa and IndicVoices-R parquet schemas and sample rows |
| `react2.py` | reaction test on the 108 new candidates |
| `render.py` | comparison samples (ref / en / hi / hing) for the listening page |

The scripts use paths as they were mounted in the docker container: `/d/...` is the session scratch folder. Change the paths before running them again.

## v3: widening to 1,312 voices (31 Dec)

1. **Clean clip per speaker** (`tools/pool.py`). The IndicVoices-R metadata parquet (`DATA2/parquet_files/extra/indicvoices-r_final.parquet`, 664,699 clips) gives a speaker id, gender, age group, state, district, SNR, CER and UTMOS for every clip. We kept clips that are 4–12 s long, with CER at most 0.05, SNR at least 30 dB and a transcript of 50–170 characters. For each speaker we took the clip with the highest UTMOS + NISQA/2. That left 10,029 speakers in 22 languages.
2. **Candidates:** 1,901 of them, the best by that score, split evenly by gender within each language. Hindi belt first: every Hindi speaker (382), Urdu 250, Maithili 200, Dogri 100. Then for regional Indian accents: Punjabi, Marathi and Bengali 150 each; Tamil, Telugu, Kannada and Malayalam 80 each; Odia 60; Assamese and Nepali 40 each; Konkani 30; Gujarati 29.
3. **Reaction test** (`tools/react3.py`). Same sentence, directions and score as v2. It ran on the local Drama 3 at about 150 voices a minute, with 0 errors. The median score was 6.4.
4. **Kept 1,248.** Rules:
   - react ≥ 5;
   - the calm-render F0 must not contradict the metadata gender (male above 200 Hz or female below 150 Hz is dropped);
   - both renders must be 2–9 s long, which catches garbled or run-on clones.
5. **Registry v3** = 64 (v2) + 1,248 = **1,312** voices, with 820 male and 492 female:
   - ages: 18–30: 541, 30–45: 403, 45–60: 196, 60+: 109;
   - 18 states;
   - `accent` = the speaker's language, which gives regional flavour when they speak English or Hindi.
6. **Samples:** one voice per language and gender, 31 in all, in the same reference / English / Hindi / Hinglish format. They are in the rubric page's voice comparison, in the group "IndicVoices-R wide pool, 31 Dec".

**Files:**
- `voices/voice_registry_v3.jsonl`
- `voices/voice_list_v3.tsv`, a spreadsheet view
- fsx `voices_v2/{voice_registry_v3.jsonl, voice_list_v3.tsv, react3.jsonl}`

**Still to do:** female voices are fewer (37%), because more female clones failed the F0 check. If the balance matters, test more female candidates. No Hindi-delivery or ASR check has been run yet.
