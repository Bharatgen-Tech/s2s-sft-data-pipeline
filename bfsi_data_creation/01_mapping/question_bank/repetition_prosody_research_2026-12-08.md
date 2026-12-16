# How repeated words and sounds differ prosodically from first mentions: literature notes and an assembly rule

Date: 2026-12-08. Scope: short literature pass (about 25 min) for the BFSI S2S dataset (Indian English insurance calls, text voiced by TTS, assembled; backchannel clips can be scaled in duration and gain; Fish Audio S3 tags `<soft>`, `<slow>`, `<fast>`, `<emphasis>`, `<stress>`, `<forceful>` available).

Ground rules followed: every number below is copied from a source I read, and the access level is stated for each one. Lines marked **[INFERENCE]** are my own reasoning, not findings. Unit conversions show their arithmetic.

**Important caveat:** none of the sources is on Indian English. They cover American English, British English and German, mostly from lab tasks or CA corpora. No source I could read measures repeated backchannel tokens ("okay okay") or the variation across successive backchannels from one listener. So the recommendations for (a) and (b) are partly interpolated.

---

## Source table

| # | Source | URL | Access used |
|---|---|---|---|
| S1 | Lam, T. Q. & Watson, D. G. (2010). Repetition is easy: Why repeated referents have reduced prominence. *Memory & Cognition* 38(8), 1137-1146 | https://pmc.ncbi.nlm.nih.gov/articles/PMC3057424 | Full text (PMC author manuscript), tables read |
| S2 | Curl, T. S., Local, J. & Walker, G. (2006). Repetition and the prosody-pragmatics interface. *Journal of Pragmatics* 38(10), 1721-1751 | https://eprints.whiterose.ac.uk/88506/1/CurlLocalWalker-2007-postprint.pdf | Full text (accepted manuscript) |
| S3 | Walker, T. & Benjamin, T. (2017). Phonetic and sequential differences of other-repetitions in repair initiation. *Research on Language and Social Interaction* 50(4), 330-347 | https://eprints.whiterose.ac.uk/111929/3/ROLSI_2017_repetitions.pdf | Full text (accepted manuscript) |
| S4 | Curl, T. S. (2005). Practices in other-initiated repair resolution: The phonetic differentiation of 'repetitions'. *Discourse Processes* 39(1), 1-44 | https://mail.emcawiki.net/Curl2005 | Abstract only (EMCA wiki) |
| S5 | Benus, S., Gravano, A. & Hirschberg, J. (2007). The prosody of backchannels in American English. *Proc. ICPhS XVI*, 1065-1068 | https://www.cs.columbia.edu/nlp/papers/2007/benus_al_07b.pdf | Full text |
| S6 | Böttcher, M. & Rossi, M. (2025). The speaker's "okay" vs. the listener's "okay": exploring lexical, phonetic, and multimodal variation of backchannels and fluencemes in conversation. *Frontiers in Communication* 10:1655049 | https://public-pages-files-2025.frontiersin.org/journals/communication/articles/10.3389/fcomm.2025.1655049/pdf | Full text (open access) |
| S7 | Selting, M. (1994). Emphatic speech style - with special focus on the prosodic signalling of heightened emotive involvement in conversation. *Journal of Pragmatics* 22(3/4), 375-408 | https://publishup.uni-potsdam.de/files/2835/emphatic.pdf | Full text (repository PDF, text extracted) |
| S8 | Bard, E. G., Anderson, A. H., Sotillo, C., Aylett, M., Doherty-Sneddon, G. & Newlands, A. (2000). Controlling the intelligibility of referring expressions in dialogue. *Journal of Memory and Language* 42(1), 1-22 | https://researchportal.hw.ac.uk/en/publications/controlling-the-intelligibility-of-referring-expressions-in-dialo/ | Abstract only |
| S9 | Fowler, C. A. (1988). Differential shortening of repeated content words produced in various communicative contexts. *Language and Speech* 31(4), 307-319 | https://scilit.com/publications/669914a5f4116de01128bd9757d2c574 | Abstract content via search-engine summary only; the page did not load for me |
| S10 | Fowler, C. A. & Housum, J. (1987). Talkers' signaling of "new" and "old" words in speech and listeners' perception and use of the distinction. *Journal of Memory and Language* 26 (some sources give 25), 489-504 | https://bibbase.org/network/publication/fowler-housum-talkerssignalingofnewandoldwordsinspeechandlistenersperceptionanduseofthedistinction-1987 | **Secondary only** (as described in S1 and S2); paper not read |
| S11 | Baker, R. E. & Bradlow, A. R. (2009). Variability in word duration as a function of probability, speech style, and prosody. *Language and Speech* 52(4), 391-413 | https://foneticslab.blogspot.com/2010/04/20100414.html | **Secondary only** (lab blog summary) |
| S12 | Aylett, M. & Turk, A. (2004). The smooth signal redundancy hypothesis... *Language and Speech* 47(1), 31-56 | https://www.pure.ed.ac.uk/ws/files/8880329/TURK_2010_Does_prosodic_constituency_signal_relative_predictability.pdf | **Secondary only** (as cited); the abstract was not retrieved |
| S13 | Stivers, T. (2004). "No no no" and other types of multiple sayings in social interaction. *Human Communication Research* 30(2), 260-293 | https://mail.emcawiki.net/Stivers2004 | Abstract only |
| S14 | Couper-Kuhlen, E. (1996). The prosody of repetition: On quoting and mimicry. In Couper-Kuhlen & Selting (eds.), *Prosody in Conversation*, 366-405 | https://mail.emcawiki.net/Couper-Kuhlen1996 | Abstract only |
| S15 | Gravano, A., Hirschberg, J. & Beňuš, Š. (2012). Affirmative cue words in task-oriented dialogue. *Computational Linguistics* | https://ri.conicet.gov.ar/handle/11336/216234 | Abstract content via search summary only |

Not found or not read: Local (2004), Szczepek Reed on prosodic orientation, "Persson 2014", Ward, Stolcke/Jurafsky backchannel prosody, and any phonetic study of within-utterance reduplicated response tokens ("yeah yeah", "okay okay").

---

## Q1. Second mentions and given information: how much shorter and quieter?

### Measured (S1, Lam & Watson 2010, full text; American English lab picture-description task, Noun 2 means)

| Experiment / condition | Duration new -> repeated (ms) | Ratio (arithmetic) | Intensity new -> repeated (dB) | Difference | Mean F0 new -> repeated (Hz) |
|---|---|---|---|---|---|
| 1a (repeats rare, 6.25% of trials) | 393 -> 376 | 376/393 = 0.957 | 78.7 -> 78.6 | -0.1 dB (n.s.) | 167 -> 165 (n.s.) |
| 1b (equal likelihood) | 356 -> 339 | 339/356 = 0.952 | 77.6 -> 77.0 | -0.6 dB (p<0.01) | 156 -> 155 (n.s.) |
| 2, expected | 446 -> 421 | 421/446 = 0.944 | 58.4 -> 58.2 | -0.2 dB | 170 -> 173 |
| 2, unexpected | 458 -> 428 | 428/458 = 0.934 | 59.2 -> 58.7 | -0.5 dB | 177 -> 168 (sig. only in the unexpected condition) |

- The authors conclude that duration is driven mainly by repetition and intensity mainly by predictability. Repetition still has a small independent effect on intensity (Exp. 2: beta = 0.48 dB).
- Absolute dB levels differ between Exp. 1 and Exp. 2, so only the within-experiment differences are meaningful.
- Summary: in this lab task a repeated word is about **4-7% shorter**, about **0.1-0.6 dB quieter**, and shows **no reliable F0 change** unless it was unexpected.

### Qualitative or secondary only (no numbers retrieved)
- **Fowler & Housum 1987 (S10, secondary):** S1 and S2 both report that previously mentioned words in recorded speech are shorter and less intelligible. I could not get the effect size.
- **Fowler 1988 (S9, abstract via search summary):**
  - No shortening was found for words produced in lists.
  - Shortening was found in meaningful prose.
  - Shortening was larger when words were produced communicatively than when the same discourse was read aloud.
- **Bard et al. 2000 (S8, abstract):**
  - Repeated mentions in Map Task dialogue became less intelligible, even when the listener was new or could not see the landmark.
  - The authors attribute this mainly to the speaker's own priming (speaker knowledge), not to modelling of the listener.
- **Baker & Bradlow 2009 (S11, blog summary):** first mentions were significantly longer than second mentions. No numbers were available to me.
- **Aylett & Turk 2004 (S12, secondary):** this is the theoretical frame. Redundant (predictable or given) material gets less prosodic prominence and shorter duration.
- **S2 introduction:** reports that this lab literature finds repetitions shorter and phonologically reduced. Curl (2002) found that naturally occurring repetitions in talk-in-interaction do **not** reliably follow that pattern.

**[INFERENCE]** Given-information reduction is real but small in duration (single-digit percent in the only study with numbers I could read). It is near zero in intensity and has no consistent F0 change. Its main audible form is loss of accent or prominence, not a level drop.

---

## Q2. Backchannels: variation across successive tokens, and doubled tokens

### What the sources show
- **S5 (Benus, Gravano & Hirschberg 2007, full text; Columbia Games Corpus, 13 speakers, 9 h 8 min, single affirmative words only):**
  - Backchannels (N = 763) have higher pitch, higher intensity and greater pitch slope than the same words used as agreements or other functions.
  - Medians (z-scored per speaker): mean.int-z is -0.133 for backchannels vs -0.626 for agreements. pitch.slope is 39.6 vs -60.1.
  - Backchannels are similar in duration to agreements.
  - Among backchannel types, "okay" has lower intensity and mm-hm has higher pitch.
  - Backchannels mostly end in a high (H-H%) or continuation-rise (L-H%) boundary. L-L% is rare.
  - Backchannel length correlates weakly with the preceding interlocutor phrase length (r = 0.12) and with latency (r = 0.1).
  - The study does not analyse successive tokens or doubled tokens.
- **S6 (Böttcher & Rossi 2025, full text; German DUEL corpus).** Table 4, backchannel tokens pooled across speakers:
  - "okay": 0.39 s, sd 0.11. CV = 0.11/0.39 = 0.28. F0 sd = 3.74 ST.
  - "mhm": 0.32 s, sd 0.06. CV = 0.06/0.32 = 0.19. F0 sd = 6.76 ST.
  - "ja": 0.32 s, sd 0.12. CV = 0.12/0.32 = 0.375. F0 sd = 5.28 ST.
  - Within one dyad, backchannel "okay" was 0.38 s with sd 0.09, so CV = 0.09/0.38 = 0.24.
  - These SDs include between-speaker variance (F0 also mixes genders), so they are **upper bounds** on one listener's variation.
  - S6 also cites Malisz et al. (2012, secondary): attentive listeners produce louder backchannels with more intonation variability than distracted listeners.
  - Of the combined forms (n = 72), 20 are combinations of several monosyllabic items. S6 gives no phonetic comparison of first and second tokens.
- **S13 (Stivers 2004, abstract only):**
  - Multiple sayings ("No no no", "Alright alright alright") are systematic in position and function.
  - They address an ongoing course of action and convey that the other speaker has persisted unnecessarily and should stop.
  - A search-engine summary of a later Stivers & Sidnell chapter (not read) says prosody is what makes such a re-saying heard as **one unit**. I did not verify this.
- **S2 (Curl, Local & Walker 2006, full text): "doubles", the closest measured analogue to a doubled token.** These are same-speaker verbatim clausal self-repetitions that close a sequence ("never mind never mind", "they probably are they probably are", "completely completely"). British English, naturally occurring talk.
  - The second part keeps the same syllable count, stress and foot pattern, and accent location. It is a separate intonation phrase, and both parts are falling.
  - **Duration:** the second part is on average **75% of the first (range 55-92%)**. The main-accent syllable in the second part is **62% of the first (range 42-71%)**. Worked example: "are" is 303 -> 126 ms, and 126/303 = 0.42.
  - **Pitch:** the highest pitch in the second part is lower by 1.7 to 6.1 ST (Table 1: -2.3, -2.9, -1.8, -1.7, -1.8, -6.1). Pitch range is compressed by **4 ST on average (2 to 10.6 ST)**.
  - **Loudness:** "loudness integrated, with no noticeable increases or decreases in overall loudness from the first part to the second". The authors treat the absence of a loudness step as a hallmark of a double. This is an auditory judgement; no dB values are given.
  - **Contrast case:** non-closing repetitions such as "that's right that's right" kept the same pitch. Both "right" tokens peak at 105 Hz, with falls of 3.4 and 3.9 ST. In another case the peaks were 206 and 205 Hz. These are not lowered. So the "fading second token" belongs to closing or appraisal doubles, not to every doubled token.

**[INFERENCE]**
- A doubled backchannel such as "okay okay" or "haan haan", said as a relaxed acknowledgement, is closest to S2's doubles. The second token should be shorter and lower in pitch. **It should not be clearly quieter.** "Fading" in these data is mostly pitch lowering plus compression, not a gain drop.
- A Stivers-type "no no no" or "okay okay okay" that means "stop, I've got it" is a different practice. Its prosody (one unit) was not measured in anything I read.

---

## Q3. Emphatic or upgraded repetition

- **S4 (Curl 2005, abstract only):** repetitions in other-initiated repair resolution have two distinct phonetic patterns.
  - When the trouble-source turn was **fitted** to the sequence, the repeat is produced **louder, with expanded pitch range, longer duration**, and changed articulatory settings.
  - When it was **disjunct**, the repeat is **quieter, with non-expanded pitch range and shorter duration**.
  - So a "repeat for the listener who didn't get it" is upgraded, not reduced. No numbers in the abstract.
- **S3 (Walker & Benjamin 2017, full text):** prefacing other-repetitions (minimal repeats that signal a serious understanding problem) are produced quietly with falling pitch.
  - The following talk is louder than the repetition by about 10 dB (Fragment 8), 13 dB (Fragment 2) and 16 dB (Fragment 10, where the repeat was whispered).
  - The authors gloss 10 dB as roughly a doubling of perceived loudness.
  - Framing repetitions instead have a "long and flat" pattern.
  - They examined duration and speech rate of prefacing repetitions but found no patterns.
- **S7 (Selting 1994, full text):**
  - Emphatic style is a cluster of locally marked cues: dense accentuation (an accent on nearly every syllable), lengthened syllables, very high local pitch peaks, extra loudness, and a marked rhythm.
  - Only cues that are **marked relative to surrounding talk** signal heightened involvement.
  - Her extract (2), "FURCH:TER:LICH" (*terrible*), is a repetition of an item from two lines earlier. It is re-said with an accent on each syllable, two lengthened syllables, a very high pitch peak and extra loudness. She calls it "a salient escalation".
  - She cites Coleman (1914) listing repetition itself among devices of emphasis.
  - No dB, ms or Hz values are given.
- **S14 (Couper-Kuhlen 1996, abstract only):** repeating another speaker's words or melody can be affiliative matching or disaffiliative mimicry. The abstract gives no acoustic values.
- **S2 contrast:** S2 notes that disjunctive step-ups in loudness mark new sequences. A loud repeat therefore signals "this is a new action", not a closing second.

**[INFERENCE]**
- An angry caller saying "Five years. Five years." fits Selting's escalation pattern: the second saying is upgraded, with more accents, slower tempo, a higher peak and more loudness.
- Curl's "fitted" upgrade points the same way.
- Direction is well supported. Magnitude is **not measured** in any source I read, apart from S3's 10-16 dB, which is a different contrast (quiet repeat vs following talk).

---

## Q4. Recommended rule

Legend: **M** = measured in a source above, **I** = interpolated or my inference.

Gain conversion used: amplitude factor = 10^(dB/20).
- -1 dB -> 10^(-0.05) = 0.891
- -2 dB -> 10^(-0.1) = 0.794
- +2 dB -> 10^(0.1) = 1.259
- +4 dB -> 10^(0.2) = 1.585

### (a) Repeated backchannel tokens across a call (same listener, separate clips)
- **Duration:** scale each clip by a factor drawn from **0.80-1.20** (I).
  - Basis: pooled CVs of 0.19-0.38 in S6 (M) are upper bounds that include speaker differences. The one within-dyad value is CV 0.24 (M).
  - ±20% sits inside these, and no two consecutive tokens should get the same factor (I).
- **Gain:** jitter of **±2 dB** around the listener's base level, i.e. amplitude factors 0.794-1.259 (I).
  - No source gave within-speaker intensity SD for backchannels.
  - S6 cites attentive listeners as louder and more variable (secondary), so keep attentive listeners at the upper half of the range.
- **Pitch/contour:** cannot be scaled at assembly. When regenerating, vary the form (rising mm-hm vs level "okay"), because S5 shows backchannels are mostly rising or level-high (M).
- Avoid L-L%-sounding (low-falling) clips for pure continuers (M, S5).
- Tags: none by default. `<soft>` only for deliberately low-engagement listeners (I).

### (b) A doubled token within one utterance ("okay okay", "haan haan", "yes yes")
- **Second-token duration ratio:** **0.75 (range 0.55-0.92)** of the first token (M, S2 doubles, measured on whole parts). If you scale only the stressed syllable, use about 0.6 (M: 62%, range 42-71%).
- **Gain offset:** **0 dB to -1.5 dB** (amplitude factor 1.0 down to 10^(-0.075) = 0.841) (I).
  - S2 explicitly reports *no* noticeable loudness drop (M). So "more fading" should be very slight on gain.
  - The perceived fade in S2 comes from about 2-3 ST lower peak and about 4 ST range compression (M), which gain scaling cannot reproduce.
  - If the TTS can render the second token separately, generate it as a lower, flatter falling token, or wrap it in `<soft>` (I).
- **Exception:** a Stivers-type "no no no" or "okay okay okay" meaning "stop, I already know" (S13). Do not apply fading. Keep it as one compact unit with no gaps (I, from the S13 function plus an unverified secondary note on prosodic unity).
- **Exception:** non-closing confirmations such as "that's right that's right". Keep equal pitch and loudness (M, S2 Fragments 11 and 12).

### (c) Given-information repeats inside a turn (agent repeating a figure or name)
- **Default:** no emphasis tag on the second mention; let the TTS de-accent it.
  - Measured reduction is small: duration ratio **0.93-0.96** and intensity **-0.1 to -0.6 dB** (M, S1).
  - In the text, this means: do not put `<emphasis>` or `<stress>` on a repeated figure unless it is contrastive (I).
- **Exception, read-back for confirmation:** an agent reading back a policy number or amount so the caller can check it is closer to S4's "fitted" repair repeat or careful speech.
  - Keep the read-back at full clarity: optionally `<slow>`, no `<soft>` (I).
  - S9 shows reduction depends on the communicative context (M, abstract via search summary).
  - S8 shows reduction is speaker-driven and can hurt intelligibility for the listener (M, abstract).

### (d) Emphatic repeats (complaints, escalation: "Five years. Five years.")
- **Direction:** the second saying is upgraded: louder, slower or lengthened, more densely accented, higher peak (M for direction: S7, S4).
- **Text tags:** use `<emphasis>` or `<stress>` on the repeated words; add `<slow>` for lengthening. Use `<forceful>` only if the caller is angry rather than merely insistent (I).
- **Magnitudes for assembled clips:** +2 to +4 dB (amplitude factor 1.259-1.585) and duration 1.1-1.3x relative to the first saying (**I, not measured**; no source gave numbers for this contrast).
  - The only measured dB contrast I found is the 10-16 dB step from a *quiet* repeat to following talk (S3). That is a different contrast and should not be read as the emphatic upgrade size.
- Keep the first saying unmarked, so the upgrade is relative, as Selting requires (I, from S7).

---

## Open gaps
- No measured within-speaker successive-backchannel variance (duration, dB, F0) for English. Sources to check: Ward's backchannel and non-lexical sound work; Heldner, Hjalmarsson & Edlund; Switchboard dialogue-act prosody (Jurafsky, Shriberg et al.).
- No phonetic study of doubled response tokens ("yeah yeah", "okay okay") was found. The S13 full text and the Stivers & Sidnell chapter may contain prosodic description.
- I did not obtain the effect sizes in Fowler & Housum 1987, Baker & Bradlow 2009 or Aylett & Turk 2004. All three are paywalled.
- No Indian English data was found on any of these points.
