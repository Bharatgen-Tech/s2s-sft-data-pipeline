# Backchannel timing and representation for TTS-assembled two-speaker calls

Date: 2026-12-08
Scope: Indian English insurance-call dataset. Each dialogue is a list of utterances (agent phrases, customer backchannels such as "mm-hmm", "okay", "hmm"). Each utterance is voiced separately by TTS (Fish Audio S3, maybe others) and then assembled into two-speaker audio.

Conventions in this report:
- **[FT]**: I read the full text. **[ABS]**: I read only the abstract or landing page. **[SEC]**: the claim comes from a secondary source that cites the paper. The secondary source is named and I did not read the original.
- **INFERENCE** marks my own reasoning or arithmetic. Everything else is attributed to a source.
- Numbers are copied as the sources report them. Where a source says "about", so do I.

---

## TL;DR

1. **Real listeners mostly backchannel in or right at the speaker's pause, but not always.** In a Dutch face-to-face corpus, 56% of 2,425 backchannels were placed in a pause of the speaker, and that pause averaged 706 ms (SD 162 ms). Of the remaining backchannels, which overlapped speech, 330 (14% of the total) were placed on the last word of the turn (Truong, Poppe & Heylen 2010). In an American English task corpus, 202 of 755 backchannels (27%) overlapped the other speaker and 553 (73%) did not (Gravano & Hirschberg 2011, INFERENCE from their counts). In Austrian German, backchannel onsets measured from the end of the preceding utterance had a median of about 140 ms, with most values between -0.5 s and +0.8 s (Paierl et al. 2025).
2. **Perception thresholds.** A gap or overlap shorter than about 120 ms is not perceived as a gap or an overlap (Heldner 2011, [SEC] via Levinson & Torreira 2015). The detection threshold for silence between speakers is close to 200 ms (Walker & Trimboli 1982, [SEC] via Heldner & Edlund 2010). The most frequent speaker-change interval is a slight gap of about 200 ms (Heldner & Edlund 2010).
3. **The speaker usually leaves a pause and resumes after the backchannel.** In the Columbia Games Corpus, 449 of the speaker's continuations after a backchannel did not overlap it and 59 did, so about 12% overlapped (INFERENCE from Gravano & Hirschberg 2011 counts). Since the pause around an in-pause backchannel averages about 0.7 s (Truong et al. 2010), "gap before + backchannel + gap after" should add up to roughly 0.5-0.9 s (INFERENCE).
4. **Recent synthesis pipelines store relative anchors, not absolute times.** The timing is decided at assembly, from measured speech boundaries. Behavior-SD (2025) places a backchannel at an LLM-detected pause point with a delay drawn from N(0.2 s, 0.02 s). The 2026 "Harness" paper attaches each event to an earlier event's end or to a named word, measures word times with a forced aligner, and trims each clip to its spoken span. Cornell et al. (2024) trim leading and trailing TTS silence with Silero VAD.
5. **Why "0 ms after phrase end" can sound like overlap.** The most likely causes are file-end vs. speech-end mismatch, low-energy final syllables, and sub-threshold gaps. All of these are INFERENCE and need to be measured on Fish S3 output (section 3). In natural speech, some overlap on the final word is normal (point 1), so (b) is also simply what real listeners do sometimes.
6. **Recommendation.**
   - Store `anchor = {utterance_id, point: "end" | word_index}` and a gap range. Do not store a gap in ms per utterance.
   - At assembly, measure the end of the anchor phrase as the last voiced frame (VAD or forced alignment) of the trimmed TTS clip.
   - Default backchannel onset: sample 150-350 ms after the last voiced frame (mode about 200 ms). Never go below 120 ms.
   - Speaker resumes 150-350 ms after the backchannel's last voiced frame.
   - Optionally constrain the total agent pause to about 0.5-0.9 s.
   - Frequency of about 4 per 2-3 min call (about 1.3-2 per min) is at the low end of reported rates, but plausible for a task-oriented call (section 4).

---

## 1. Where and when listeners backchannel in natural conversation

### 1.1 Timing relative to the end of the speaker's phrase

| Source | Data | Finding (verbatim numbers) | Status |
|---|---|---|---|
| Truong, Poppe & Heylen 2010 | IFADV corpus, Dutch, 20 face-to-face dialogues, 5 h, 34 speakers. 2,425 vocal backchannels ("ja" 1,498, "hum hum" 161, "oke" 89, ...) | "Of the total of 2425 BCs, 1368 (56%) were placed in a pause. This pause had an average duration of 706ms (standard deviation of 162ms). The remaining BCs overlapped with speech from the interlocutor; 330 (14%) of these overlapping BCs were placed on the last word of the transcribed turn." The authors conclude that people "often backchannel during pauses and often place BCs in anticipation of a turn-ending". | [FT] |
| Gravano & Hirschberg 2011 | Columbia Games Corpus, American English task dialogues, about 9 h. IPU = words bounded by >50 ms silence | Turn-taking labels: BC (backchannel, no simultaneous speech) = 553; BC_O (backchannel with overlap) = 202. Continuation after a backchannel: X2 (no overlap with the backchannel) = 449; X2_O (overlaps it) = 59. **INFERENCE:** 202/755 = 27% of backchannels overlapped, and 59/508 = 12% of resumptions overlapped the backchannel. | [FT] |
| Paierl, Kelterer & Schuppler 2025 | GRASS, Austrian German, 70 min from 12 conversations. 468 pre-backchannel utterances in the balanced set | time_gap = "the temporal distance between the end of the preHRT and the onset of the hearer response token". The distribution "is right-skewed, with most values falling within the range of -0.5 to 0.8 s and a median around 0.14 s". "Negative values indicate overlap". Backchannel tokens "typically occur timed with PCOMP points" (potential completion points). The gap is shorter after incomplete or continuing utterances and longest after hrt and change. | [FT] (via page fetch) |
| Levinson & Torreira 2015 | Switchboard, 348 conversations (~38 h). IPUs split at silences of 180 ms or more | Between-speaker overlaps were 30.1% of floor transfers. Between-overlaps had "an estimated modal duration of 96 ms, a median of 205 ms, a mean of 275 ms". "the majority of overlap cases (73%) involved a backchannel". "overlapping backchannels often occurred after a TRP or a period of silence". "in half of the between-overlaps, it was not the backchannel that incurred the overlap". | [FT] (via page fetch) |
| Heldner & Edlund 2010 | Spoken Dutch Corpus, HCRC Map Task, Spontal (Swedish). Backchannels are not separated: "backchannel speech ... is not treated differently from other speech" | Mode of the between-speaker interval distribution was "offset from zero by about 200ms" in all three corpora. Overlaps were "about 40% of all between-speaker intervals". "no-gap-no-overlaps" (±10 ms) were "less than 1%". 55-59% of intervals were "either not noticeable gaps, or overlaps". 70-82% were shorter than 500 ms. | [FT] |
| Behavior-SD (Lee, Kim & Kim 2025), assembly priors | Derived from CANDOR statistics (Reece et al. 2023) | "backchannels follow after a brief delay sampled from N(0.2 s, 0.02 s)". Ordinary turns get a gap from N(0.4 s, 0.2 s). Interruptions overlap by N(0.45 s, 0.05 s). | [FT] |

**Synthesis (INFERENCE).** Across these sources, the typical backchannel starts in a short silence of about 100-250 ms after the speaker's last word. A substantial minority overlaps the end of the speaker's speech: 27% in Columbia Games, and 14% on the last word in IFADV. A small tail comes much later. The median in Paierl et al. (~140 ms) and the Behavior-SD prior (200 ms) agree on the order of magnitude. No source I read gives a separate backchannel-onset histogram for English telephone speech (Switchboard). The Levinson & Torreira overlap durations cover all between-speaker overlaps, 73% of which involved a backchannel.

### 1.2 Cues that invite backchannels

- **Low-pitch region (Ward & Tsukahara 2000).** The rule is reprinted verbatim in Truong et al. 2010 [FT]: "Upon detection of P1 a region of pitch less than the 26th-percentile pitch level P2 continuing for at least 110ms, P3 coming after at least 700ms of speech, P4 providing you have not output backchannel feedback within the preceding 800ms, P5 after 700ms wait, you should produce backchannel feedback." The abstract page [ABS] states the central claim that low pitch late in an utterance cues back-channel feedback in English and Japanese. The original paper is a scanned PDF and I could not text-extract it. Note: under this rule, the backchannel comes about 700 ms after the cue, not after the end of speech, so it can land in a pause or on continuing speech.
- **Pitch-and-pause rule (Truong et al. 2010)** [FT]: "P1 a pause of pauselength (400ms), P2 preceded by at least 1000ms of speech, P3 where the last lengthpitchslope (100ms), P4 contain a rising pitch of at least ... (30Hz) or a falling pitch of at least ... (-30Hz). P5 provided that no BC has been output within the preceding 1400ms." The authors found pause length to be one of the most important features.
- **Backchannel-inviting cues (Gravano & Hirschberg 2011)** [FT]. These are six cues: final intonation, intensity level, pitch level, IPU duration, voice quality, and final POS bigram. The likelihood of a backchannel rises with the number of cues, and a quadratic fit works better than a linear one.
  - Final intonation: more than half of the IPUs before a backchannel end in H-H% and about a quarter in L-H%. "Together, these two contours account for more than 81% of all IPUs before BC", compared with 36.2% before smooth switches (S) and 20.6% before holds (H).
  - Final POS bigram: "as many as 72.5% of all IPUs preceding backchannels end in either 'DT NN', 'JJ NN', or 'NN NN'". These are complete noun phrases (e.g. "the lion").
  - Note that this corpus is American English task dialogue, where speakers describe objects, so phrase-final rises may reflect check-type phrasing.
- **Pitch matching (Heldner, Edlund & Hirschberg 2010)** [FT, Columbia preprint]. Backchannels were significantly closer in pitch to the preceding utterance (mean 0.7 semitones) than smooth switches plus pause interruptions (1.8 ST). Utterances after a backchannel were lower than the backchannel (mean -1.7 ST). INFERENCE: if the customer's "mm-hmm" from TTS is far off in pitch from the agent's phrase end, it may sound less natural. This cannot be fixed by timing.
- **Backchannel relevance spaces (Heldner, Hjalmarsson & Edlund 2013).** I could not obtain the full text or abstract; I have only bibliographic records. Later work describes BRSs as places where a backchannel is relevant, analogous to but more common than transition-relevance places ([SEC] search snippet). No numbers are taken from it.
- **Not every opportunity is used.** Blomsma et al. 2024 [FT] cite Kawahara et al. 2016 and Poppe et al. 2011: "not all BOPs are used by addressees to provide a backchannel".

### 1.3 Does the speaker pause and wait, or keep talking?

Both happen, but pauses are the majority case.
- In IFADV, 56% of backchannels fall in a speaker pause averaging 706 ms (SD 162 ms) (Truong et al. 2010 [FT]). This is the best direct number I found for the length of the speaker's pause at a backchannel point.
- In Columbia Games, only 59 of 508 speaker continuations after a backchannel overlapped it (INFERENCE ≈ 12%, from Gravano & Hirschberg 2011 counts [FT]).
- In Switchboard, "in half of the between-overlaps, it was not the backchannel that incurred the overlap" (Levinson & Torreira 2015 [FT]). That is, often the main speaker restarted over the backchannel.

INFERENCE for this dataset: the agent should normally leave a short pause at a backchannel point and resume after the customer's token. Total agent silence at that point of about 0.5-0.9 s is consistent with Truong et al.'s 706 ± 162 ms.

### 1.4 Indian English / Hindi

I found no study that measures backchannel timing in Indian English. Closest items:
- Bali 2009, "F0 cues for the discourse functions of 'hã' in Hindi" (Interspeech) [FT]. Studies the functions and F0 contours of the Hindi particle hã in spontaneous phone calls. Gives no timing data.
- Human-1 (Singh et al. 2026, arXiv 2604.23295) [FT]. On real two-channel Hindi conversations, the ground-truth turn-taking statistics are IPU 35.30, pause 10.49, gap 8.51 and overlap 3.03 s/min. They state Hindi conversations "feature frequent backchannels", citing Hayashi 1988 and Stubbe 1998 for cultural differences. Their IndicFDB human backchannel frequency is 0.079 (unit not defined in what I read). No backchannel onset distribution is given.

INFERENCE: lacking Indian data, the English/Dutch/German numbers above are the best available. Treat them as priors, not as Indian English ground truth.

---

## 2. How dialogue-synthesis and full-duplex dataset papers place backchannels

| Work | Text representation of the backchannel | How timing is decided | Status |
|---|---|---|---|
| **Behavior-SD** (Lee, Kim & Kim, NAACL 2025) | GPT-4o-mini splits each utterance "at natural pause points, such as after commas, conjunctions, or at the end of phrases" to find backchannel opportunity points (BOPs). 0-30% (level 1) or 30-60% (level 2) of BOPs are sampled. Placeholders "speaker1 (backchannel): [MASK1]" are inserted there and filled by GPT-4o. Each utterance is synthesized independently with CosyVoice. | At assembly: "backchannels follow after a brief delay sampled from N(0.2 s, 0.02 s)". Ordinary turns get a gap from N(0.4 s, 0.2 s). Interrupts overlap by N(0.45 s, 0.05 s). The distributions are "derived from statistics in a real-world spoken dialogue corpus (Reece et al., 2023)". The backchannel is a relative anchor (after a segment) with a sampled offset; no absolute times are stored. The paper does not say whether the delay is measured from file end or speech end. For their model, they encode gaps and overlaps as 40 ms tokens with `<BC_S>`/`<BC_E>` markers. | [FT] |
| **Harness for naturalistic full-duplex conversations** (Sun et al., arXiv 2609.28806, Sept 2026) | Events have `id, voice, act (turn / continue / backchannel / barge_in / aside), cue, text`. A cue references an earlier event at its start, its effective end, or a word boundary (`cue.ref_word`). Example: backchannel "mm-hmm" on "fifty". No absolute timestamps. | t_i = t_r(i) + p_r(i) + g_i + o_i: referenced event start + measured cue point + gap + small signed offset. Each event is synthesized with Qwen3-TTS and word times come from Qwen3-ForcedAligner. "Each waveform is then trimmed to its measured spoken span." "Very short clips, such as one-word backchannels, receive temporary trailing padding for alignment stability", removed before assembly. Gaps are sampled from reconstructed floor-transfer offsets (citing Stivers et al., Heldner & Edlund) unless authored. Numeric parameters are not given in what I read. | [FT] (HTML, first ~100k chars) |
| **Cornell, Darefsky, Duan & Watanabe 2024** (arXiv 2408.09215) | LLM-written transcripts, one utterance per line | Each utterance is generated with xTTS-v2. Leading and trailing silence is cut: "truncate excessive leading and trailing silence regions using Silero VAD". Clips are mixed "by randomly adding start time offsets". | [FT] |
| **Pan et al. 2025** (arXiv 2512.21706) | A "[backchannel]" marker inside the other speaker's utterance "at the exact insert point". The backchannel itself is a separate 1-3-word utterance. | Markers are used "to compute timestamps", "ensuring overlap for interruptions and backchannels". The method (alignment or fixed offset) is not specified. | [FT] (first ~100k chars) |
| **CHATS** (Mitsui et al. 2023, arXiv 2310.01088) | Backchannels are removed from the written dialogue. The model generates the listener channel (backchannels, laughter) without text. | Learned turn-taking mechanism: trailing silence or overlap onset is predicted. Data and evaluation use Silero VAD, with IPUs bounded by ≥200 ms silence. Japanese ground truth: backchannels were 19.61% of utterances and 9.15% of speech duration. | [FT] |
| **CoVoMix** (Zhang et al. 2024, arXiv 2404.06690) | Fisher transcripts sorted by start time, with `[spkchange]` between speakers. "no explicit processing for overlap labelling". | Overlaps are learned from data and reproduced at inference. No stored offsets. | [FT] (via page fetch) |
| **Moshi** (Défossez et al. 2024) | Fisher: Whisper word timestamps, text aligned to 12.5 Hz frames with PAD/EPAD tokens. Synthetic data: LLM transcripts with the instruction "Use some backchanneling. Use short turns." | A multi-stream TTS generates both channels and samples pause tokens itself. Timing is decided by the model, not stored. | [FT] (via page fetch) |
| **SpeechDialogueFactory** (Wang et al. 2025, arXiv 2503.23848) | Per-utterance "pause duration between speakers" annotation | "variable-length inter-utterance silences based on the dialogue's specified pause durations". Backchannels and overlap are not mentioned. | [FT] (via page fetch) |
| **Pan, Landreth & Singh 2026** (arXiv 2611.24086) | Two separately recorded or synthesized tracks | A neural scheduler adds or removes pauses and inserts overlap. A backchannel predictor finds opportunity points from the audio and content of a turn. | [ABS] |
| dGSLM (Nguyen et al. 2023) | Textless two-channel model | Not read directly. Described in CHATS and Behavior-SD as a dual-tower model that generates overlap and turn-taking from audio. | [SEC] |

**Synthesis (INFERENCE).** No pipeline that uses an off-the-shelf per-utterance TTS stores absolute times. The robust ones store a relative anchor (previous event's end, or a word) plus a gap or offset distribution. They then compute placement at assembly from measured audio: they trim to the spoken span with VAD (Cornell et al.; Harness) and use forced-alignment word times (Harness). This is exactly the TTS-agnostic property you need. Behavior-SD is the closest precedent for sampled backchannel delays (N(0.2, 0.02) s). The Harness paper is the closest precedent for the anchor schema.

---

## 3. Why "0 ms after phrase end" can overlap the last syllables, and what gap sounds natural

### 3.1 Possible causes in the pipeline (all INFERENCE, to be checked on real Fish S3 files)

1. **"Phrase end" measured on the wrong reference.** If the assembler takes the end from text length, a duration estimate, or a timestamp instead of the real audio, any TTS that speaks slower than estimated will still be talking at "0 ms".
2. **Weak, drawn-out final syllables.** Phrase-final syllables are often lengthened, quiet and breathy. A VAD or energy threshold, or a trim, may mark "end" before the audible tail stops, so a backchannel at 0 ms lands on the tail. The literature supports measuring the end at the last voiced frame: Heldner, Edlund & Hirschberg (2010) measure pitch over "the last 500 ms preceding (and including) the last voiced frame before the transition". Note: if the end is measured on file end and the TTS adds trailing silence, the error goes the other way (a gap, not an overlap). Cornell et al. had to remove "excessive leading and trailing silence", and the Harness trims to the "measured spoken span". So the sign of the error depends on how the end is measured. Measure it on Fish S3 output before deciding.
3. **Backchannel clip has no leading silence, plus fades or crossfades at the join.** Any crossfade or negative padding in the mixer turns a 0 ms gap into real overlap.
4. **Perception.** A gap under about 120 ms is not perceived as a gap (Heldner 2011, [SEC] via Levinson & Torreira 2015). The detection threshold for silence between speakers is near 200 ms (Walker & Trimboli 1982, [SEC] via Heldner & Edlund 2010). So 0-120 ms already sounds like latching, and a low-energy tail can make it sound like overlap.
5. **This is also what real listeners do sometimes.** 14% of IFADV backchannels were on the last word (Truong et al. 2010). 27% of Columbia Games backchannels overlapped (INFERENCE from counts). Paierl et al. report negative onsets down to about -0.5 s. If the user's statement (b) describes real calls, the literature agrees that terminal overlap is a normal minority pattern. Your design rule "never over speech" is stricter than natural behaviour. That is a defensible choice for ASR-label cleanliness, but it is a choice, not a literature finding.

### 3.2 Thresholds and minimum natural silence

- Not perceived as gap or overlap: under 120 ms (Heldner 2011 via Levinson & Torreira 2015 [SEC]). I could not retrieve the Heldner 2011 JASA paper itself.
- Detection threshold for silence between speakers: "close to 200ms" (Walker & Trimboli 1982 via Heldner & Edlund 2010 [SEC]).
- Most frequent speaker-change interval: a slight gap of about 200 ms in three corpora (Heldner & Edlund 2010 [FT]). Levinson & Torreira [FT]: "modal values for FTOs falling between 100 and 200 ms". Stivers et al. 2009 report "means between 7 and 468 ms, and modes from 0 to 200 ms" ([SEC] via Levinson & Torreira).
- Fastest vocal reaction: about 200 ms (Heldner & Edlund 2010 [FT]). Gravano & Hirschberg cite Fry 1975: at least 210 ms.
- Backchannel onset median: about 140 ms after the end of the preceding utterance (Paierl et al. 2025 [FT]).

**Minimum natural silence (INFERENCE).** No paper I read tests a "minimum silence before a backchannel" perceptually. A floor of about 120 ms, measured from the last voiced frame, avoids perceived overlap. About 200 ms is the modal, unremarkable gap. Values much above 500 ms move into the long tail: 70-82% of all speaker changes are under 500 ms (Heldner & Edlund 2010).

### 3.3 Timing perception for artificial listeners

Poppe, Truong & Heylen 2011 [ABS]: backchannels at the originally recorded moments were rated more human-like than switched types or random timing. Too few or too many backchannels per minute lowered perceived quality. Blomsma et al. 2024 [FT] cite Poppe et al. 2011 as giving "from 6 to 12 backchannels per minute" (context: their face-to-face stimuli). The full text returned HTTP 403, so the per-condition rates are unverified.

---

## 4. Recommendation

### 4.1 What to store in the text dataset (TTS-agnostic)

For each backchannel utterance (INFERENCE, modelled on the Harness and Behavior-SD designs):

```json
{
  "id": "u07",
  "speaker": "customer",
  "act": "backchannel",
  "text": "mm-hmm",
  "anchor": {"ref": "u06", "point": "end"},
  "onset_gap_ms": {"min": 150, "mode": 200, "max": 350},
  "allow_terminal_overlap": false
}
```

and for the agent's resumption:

```json
{
  "id": "u08",
  "speaker": "agent",
  "act": "continue",
  "anchor": {"ref": "u07", "point": "end"},
  "onset_gap_ms": {"min": 150, "mode": 220, "max": 350}
}
```

- Set `point: "end"` only on a phrase that is a complete clause or noun phrase. This keeps your rule that backchannels come after a complete, understood phrase, and agrees with Gravano & Hirschberg's finding that 72.5% of pre-backchannel IPUs end in complete noun phrases. `point: word_index` is reserved for an optional terminal-overlap variant.
- Store distributions (or a category such as `gap_class: "short"`), not one fixed number. The realised value is written to a separate assembly log, as in the Harness, where sampled values are recorded in the resolved event data.

### 4.2 Assembly rules (INFERENCE)

1. Trim each TTS clip to its spoken span with VAD (Silero, as in Cornell et al. 2024 and CHATS), or with a forced aligner (Harness). Keep a short safety margin so plosive and fricative tails are not cut. The margin size is a tuning choice; no source gives one.
2. Define "phrase end" as the last voiced frame or last aligned word end of the trimmed anchor clip, never the file end.
3. Start of the backchannel = that end + sampled gap. Start of the resumption = backchannel's last voiced frame + sampled gap.
4. Check: total agent silence at the backchannel point (gap + backchannel duration + gap) should be ≤ about 0.9-1.0 s. Truong et al.'s in-pause mean is 706 ± 162 ms. If it is longer, resample the gaps toward their minimum.
5. Validate after mixing: run VAD on both channels and assert no overlap when `allow_terminal_overlap=false`. Assert the gap is ≥120 ms.

### 4.3 Recommended numbers

| Parameter | Recommended | Basis |
|---|---|---|
| Backchannel onset after the agent's last voiced frame | 150-350 ms, mode about 200 ms, hard floor 120 ms | Paierl et al. median ~140 ms; Behavior-SD N(200, 20) ms; Heldner & Edlund mode ~200 ms; 120 ms perceptual threshold. Range is INFERENCE. |
| Optional terminal overlap (only if you relax "never over speech") | ≤10-15% of backchannels, overlapping only the final word, depth ≤ about 200 ms | 14% on last word (Truong et al.); Switchboard between-overlap median 205 ms, mode 96 ms (Levinson & Torreira, all overlap types). Exact rule is INFERENCE. |
| Agent resumption after the backchannel's last voiced frame | 150-350 ms; occasional (≤10%) slight overlap is natural | Same speaker-change gap evidence; 12% of resumptions overlapped backchannels in Columbia Games (INFERENCE from counts). Your current 150-300 ms is consistent. |
| Total agent pause containing the backchannel | about 500-900 ms | Truong et al. 706 ± 162 ms (INFERENCE: ±1 SD) |
| Your old "80-200 ms" rule | Raise the floor from 80 to about 120-150 ms and measure from speech end | 80 ms is below the perceptual threshold and will sound latched or overlapped |

### 4.4 Frequency sanity check

| Source | Rate |
|---|---|
| Switchboard (Stolcke et al. 2000; SWBD-DAMSL manual, Jurafsky et al. 1997) | BACKCHANNEL/ACKNOWLEDGE = 19% of all utterances (37,096 tokens) [ABS/search snippet of table]. A Jurafsky et al. paper notes annotators were told to label ambiguous cases as backchannels, which may inflate this. |
| IFADV, Dutch (Truong et al. 2010) | Mean interval between 2 backchannels by the same speaker 14.4 s (SD 22.0). INFERENCE: about 4 per minute per listener; 2,425 in 5 h is about 8 per min for both speakers combined. |
| Columbia Games, task-oriented (Gravano & Hirschberg 2011) | 553 + 202 = 755 backchannels in about 9 h. INFERENCE: about 1.4 per min. |
| CHATS Japanese dialogues (Mitsui et al. 2023) | 19.61% of utterances, 9.15% of speech time. |
| Poppe et al. 2011, via Blomsma et al. 2024 | 6-12 per minute [SEC]. |

**INFERENCE:** about 4 backchannels per 2-3 minute call is about 1.3-2 per minute. That is close to the task-oriented Columbia rate and well below free-conversation rates (IFADV about 4 per min per listener). In an insurance call, the customer listens mainly during the agent's explanations. A more defensible target is per minute of agent explanatory speech, e.g. one backchannel per roughly 10-20 s of continuous agent explanation, guided by IFADV's 14.4 s mean interval. If that pushes calls to 6-8 backchannels, it is still within the natural range. Do not make them evenly spaced: IFADV's SD of 22 s shows high variance.

---

## 5. Gaps and caveats

- No Indian English backchannel timing data was found. All numbers are from American English, Dutch, Austrian German, Swedish and Japanese.
- I could not read Ward & Tsukahara 2000 (scanned PDF; rule taken verbatim from Truong et al. 2010), Heldner 2011 JASA, Heldner, Hjalmarsson & Edlund 2013, the full text of Poppe et al. 2011, Stivers et al. 2009, or Walker & Trimboli 1982. Claims from these are marked [ABS] or [SEC].
- Fish Audio S3 trailing and leading silence behaviour was not documented in any source I read. Measure it: run VAD on about 50 clips and report the file-end minus speech-end distribution, before choosing which cause in section 3.1 applies.
- Behavior-SD does not say whether its 0.2 s delay is measured from file end or speech end.

---

## References

1. Truong, K. P., Poppe, R., & Heylen, D. (2010). A rule-based backchannel prediction model using pitch and pause information. Interspeech 2010, 3058-3061. https://www.isca-archive.org/interspeech_2010/truong10_interspeech.pdf. **Full text.**
2. Gravano, A., & Hirschberg, J. (2011). Turn-taking cues in task-oriented dialogue. Computer Speech & Language 25(3), 601-634. https://www.utdt.edu/ia/integrantes/agravano/files/gravano_hirschberg_2011.pdf. **Full text.**
3. Gravano, A., & Hirschberg, J. (2009). Turn-yielding cues in task-oriented dialogue. SIGDIAL 2009, 253-261. https://www.cs.columbia.edu/~julia/papers/gravano&hirschberg09.pdf. **Full text** (used for the IPU definition and labeling scheme). The companion Interspeech 2009 paper "Backchannel-inviting cues in task-oriented dialogue" (https://www.isca-archive.org/interspeech_2009/gravano09_interspeech.html) was not read; abstract only via search snippet.
4. Heldner, M., & Edlund, J. (2010). Pauses, gaps and overlaps in conversations. Journal of Phonetics 38, 555-568. https://staff.fnwi.uva.nl/r.fernandezrovira/teaching/cosp/cosp2016/docs/HeldnerEdlund2010.pdf. **Full text.**
5. Levinson, S. C., & Torreira, F. (2015). Timing in turn-taking and its implications for processing models of language. Frontiers in Psychology 6:731. https://pmc.ncbi.nlm.nih.gov/articles/PMC4464110. **Full text** (first ~100k characters via page fetch).
6. Paierl, M., Kelterer, A., & Schuppler, B. (2025). Distribution and timing of verbal backchannels in conversational speech: a quantitative study. Languages 10(8), 194. https://www.mdpi.com/2226-471X/10/8/194. **Full text** (first ~100k characters via page fetch).
7. Heldner, M., Edlund, J., & Hirschberg, J. (2010). Pitch similarity in the vicinity of backchannels. Interspeech 2010, 3054-3057. https://www.cs.columbia.edu/speech/PaperFiles/2010/0008anav.pdf. **Full text** (preprint).
8. Ward, N., & Tsukahara, W. (2000). Prosodic features which cue back-channel responses in English and Japanese. Journal of Pragmatics 32, 1177-1207. https://www.cs.utep.edu/nigel/abstracts/jprag00.html. **Abstract.** Rule text taken verbatim from the reprint in ref. 1.
9. Heldner, M., Hjalmarsson, A., & Edlund, J. (2013). Backchannel relevance spaces. In Nordic Prosody XI, 137-146. Peter Lang. **Bibliographic record only; not read.**
10. Poppe, R., Truong, K. P., & Heylen, D. (2011). Backchannels: quantity, type and timing matters. IVA 2011, LNCS 6895, 228-239. https://research.utwente.nl/en/publications/backchannels-quantity-type-and-timing-matters/. **Abstract.**
11. Blomsma, P., Vaitonyté, J., Skantze, G., & Swerts, M. (2024). Backchannel behavior is idiosyncratic. Language and Cognition 16(4), 1158-1181. https://www.cambridge.org/core/journals/language-and-cognition/article/backchannel-behavior-is-idiosyncratic/F75D0AEEAF258399166A58E3DDCC7D7E. **Full text** (first ~100k characters).
12. Heldner, M. (2011). Detection thresholds for gaps, overlaps and no-gap-no-overlaps (JASA; volume/pages not verified). **Not read** (search did not find it); the 120 ms claim is cited via ref. 5.
13. Walker, M. B., & Trimboli, C. (1982). (Title/venue not verified.) **Not read**; the ~200 ms detection-threshold claim is cited via ref. 4.
14. Stivers, T., Enfield, N. J., et al. (2009). Universals and cultural variation in turn-taking in conversation (title as given in ref. 19's bibliography). **Not read in this pass**; numbers via ref. 5.
15. Lee, S., Kim, K., & Kim, G. (2025). Behavior-SD: Behaviorally aware spoken dialogue generation with large language models. NAACL 2025, 9574-9593. https://aclanthology.org/2025.naacl-long.484. **Full text.**
16. Sun, M., Kothapally, V., Yu, M., Huang, C., Zhang, H., Zhang, Y., & Yves, S. (2026). A harness for synthesizing diverse naturalistic full-duplex conversations. arXiv 2609.28806. https://arxiv.org/html/2609.28806v1. **Full text** (first ~100k characters).
17. Cornell, S., Darefsky, J., Duan, Z., & Watanabe, S. (2024). Generating data with text-to-speech and large-language models for conversational speech recognition. arXiv 2408.09215. https://arxiv.org/abs/2408.09215. **Full text.**
18. Pan, S., et al. (2025). Enabling conversational behavior reasoning capabilities in full-duplex speech. arXiv 2512.21706. https://arxiv.org/html/2512.21706. **Full text** (first ~100k characters).
19. Mitsui et al. (2023; rinna). Towards human-like spoken dialogue generation between AI agents from written dialogue (CHATS). arXiv 2310.01088. https://arxiv.org/pdf/2310.01088. **Full text.**
20. CoVoMix authors (Microsoft / SJTU) (2024). CoVoMix: Advancing zero-shot speech generation for human-like multi-talker conversations. arXiv 2404.06690. https://arxiv.org/html/2404.06690v3. **Full text** (via page fetch).
21. Défossez, A., et al. (2024). Moshi: a speech-text foundation model for real-time dialogue. arXiv 2410.00037. https://arxiv.org/html/2410.00037v2. **Full text** (relevant sections via page fetch).
22. Wang et al. (2025). SpeechDialogueFactory (first-author initials not verified). arXiv 2503.23848 / Interspeech 2025. https://arxiv.org/html/2503.23848v1. **Full text** (via page fetch).
23. Pan, Y., Landreth, C., & Singh, K. (2026). Constructing dynamic conversations with neural back-channel generation and voice-line scheduling. arXiv 2611.24086. https://arxiv.org/abs/2611.24086. **Abstract.**
24. Stolcke, A., et al. (2000). Dialogue act modeling for automatic tagging and recognition of conversational speech. Computational Linguistics 26(3). https://arxiv.org/pdf/cs/0006023v1. Jurafsky, D., Shriberg, E., & Biasca, D. (1997). SWBD-DAMSL coders manual. https://web.stanford.edu/~jurafsky/ws97/manual.august1.html. **Search snippets of the tables only** (19%, 37,096).
25. Bali, K. (2009). F0 cues for the discourse functions of "hã" in Hindi. Interspeech 2009. https://www.isca-archive.org/interspeech_2009/bali09_interspeech.pdf. **Full text.**
26. Singh, B., Dhir, M., Banga, S., & Sharma, P. (2026). Human-1: Full-duplex spoken dialogue modeling for Hindi from real-world two-channel conversations. arXiv 2604.23295. https://arxiv.org/pdf/2604.23295. **Full text.**
27. Nguyen, T. A., et al. (2023). Generative spoken dialogue language modeling (dGSLM). TACL 11. **Not read**; described via refs. 15 and 19.
