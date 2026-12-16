# Frustration vs anger: acoustics and build-up in real calls (literature research, 2026-12-08)

**Scope.** This note asks how frustration (irritation, annoyance, impatience) differs acoustically from hot anger, and how a caller's voice moves from anxious or worried to frustrated to angry in real customer-service and helpline calls. It ends with revised **frustrated**, **angry** and **upset** rows in our format: F0 mean / F0 range / loudness / rate / voice quality, all relative to the same speaker's neutral turn.

**The problem we are fixing.** Our frustration still sounds like anger, and the build-ups sound too dramatic. The descent after the peak is fine and is not changed here.

## Ground rules

- Every claim comes from a source I read in this session, either the **full text** or the **abstract**. The reference list gives the access level for each.
- **Derived** means I converted a published value into our units. The arithmetic is shown.
- **Interpolated** means I chose the number. No source measured it.
- **Inference** marks my own reasoning.
- **Not verified: Banse & Scherer 1996.** The only PDF I found is a scanned image with no text layer, so I could not read its tables. Our current rows cite it for "cold anger shows smaller rises than hot anger". I could not check those values. The only Banse & Scherer findings used below are the ones reported second-hand in Scherer 2003 and Laukka et al. 2011, both read in full.
- **Corpus caveat.** Most measured real-speech evidence comes from callers talking to *machines*: Laukka 2011, Ang 2002, Burkhardt 2006/2009, Schmitt 2009. Burkhardt et al. 2006 note that callers to machines "tend to over-pronounce, speak slow and loud or even in a robot-like manner". The human–human call-centre studies (Vidrascu & Devillers 2005; Devillers & Vidrascu 2006) give label frequencies but no irritation acoustics.

---

## Q1. Which features separate frustration/irritation from hot anger?

### 1a. Measured: authentic irritation vs the same speaker's neutral (Laukka et al. 2011, full text)

**Corpus.** Swedish voice-controlled telephone services, real callers, 8 kHz. Speakers whose utterances listeners rated as clearly irritated were compared with their own neutral utterances (within-speaker t-tests, Table 4, N = 24–26 speakers). The irritated utterances got a mean irritation rating of 4.85/7 and an emotion-intensity rating of 4.95/7, so these are clear, moderate cases.

| Measure | Irritated | Neutral | Sig. | Our units (derived) |
|---|---|---|---|---|
| F0 mean (log10 Hz) | 2.29 | 2.22 | *** | +0.07 log10 = **+2.8 st** (0.07 × 12/log10 2 = 0.07 × 39.86). The table rounds to 2 decimals, so the true value is about 2.4–3.2 st. |
| F0 Q1 (≈ min) | 2.18 | 2.12 | ** | +2.4 st |
| F0 Q5 (≈ max) | 2.37 | 2.31 | *** | +2.4 st |
| F0 SD | 0.074 | 0.079 | ns | **no range increase**. The bottom and top of the range both shift up by about the same amount. |
| Intensity mean (dB) | 71.77 | 67.46 | *** | **+4.3 dB** |
| Intensity Q5 (dB) | 82.73 | 78.01 | *** | +4.7 dB |
| Proportion of frames with rising intensity (IntFracRise) | 0.171 | 0.210 | * | fewer rising-intensity frames |
| Mean syllable duration (s) | 0.451 | 0.412 | * | 0.412/0.451 = 0.914, so the rate is **about −9% (slower)** |
| Jitter, shimmer, H1−H2, H1−A3 | — | — | ns | no within-speaker voice-source difference |

Further findings from the same paper:

- **Slower, not faster.** The authors say that "in contrast to most previous studies irritated speech had slower speech rate than neutral speech". Their footnote attributes this partly to hyper-articulation, because many utterances first labelled "emphatic" were judged irritated by listeners.
- **Contour.** In the regression on listener ratings (Table 7), "low F0FracRise was predictive of high irritation". That is, irritated utterances had fewer rising-F0 frames. High IntQ5 (peak loudness) was the strongest single predictor.
- **Voice quality.** Perceived irritation correlated with lower H1−A3. The authors read this as "an association between perceived irritation and creaky voice quality".
- **Effect sizes.** Effects were "much smaller than in comparable studies that have used posed expressions".
- **Rarity.** Clear exemplars were rare: 2.2% of 61,078 utterances were first classified as negative.
- **Anger-family overlap.** For comparison, the paper's Table 1 summarises posed **anger** from Juslin & Laukka 2003 as: F0 mean +, F0 variability +, intensity +, intensity variability +, F1 mean +, high-frequency energy +, speech rate +.

**Takeaway.** Authentic irritation shares anger's *direction* on F0 level and loudness. It differs on three things:

1. **Tempo:** slower, where anger is faster.
2. **F0 range:** not widened, where anger has more F0 variability.
3. **Voice quality:** creak, where anger has more high-frequency energy and a tense voice (see 1c).

### 1b. Measured: annoyance/frustration in human–computer dialogue (Ang et al. 2002, full text)

**Corpus.** DARPA Communicator travel-booking calls, 21,899 utterances. Speakers were real but not making real travel plans.

- **Strongest cue.** "Longer durations and slower speaking rates were associated with frustration." Temporal features were the most-queried feature type (about 28% of decision-tree usage).
- **Pitch.** Pitch features made up about 26% of usage. They included maximum F0, maximum speaker-normalised F0 rise and distance from the speaker's baseline, and "all were associated with frustration when their values were high".
- **Energy.** Speaker-normalised energy made up 11% of usage.
- **Speaking style.** Of the hand-labelled speaking-style features, "only raised voice is a helpful predictor". Hyperarticulation and pausing were not. The authors conclude that hyperarticulation and emotion "often occur independently".
- **Repeats.** Frustration was more frequent after system errors (repeat/correction feature).

### 1c. Voice quality: tense voice is the anger cue; voice quality carries mild states (Gobl & Ní Chasaide 2003, full text)

- **Method.** Synthetic stimuli with seven voice qualities were rated by 12 Irish-English listeners.
- **Tense voice and anger.** "The association of tense voice with anger is strongly supported". The tense stimulus also scored very high for *stressed*, *hostile*, *formal*, *confident* and *interested*.
- **Mild vs strong states.** "These qualities are considerably more effective in signalling milder affective states than the strong emotions." Anger was the exception. The authors suggest that "voice quality may be critical in the differentiation of subtle variations in affective states, whereas large pitch excursions" are needed for strong emotions.
- **Harsh vs tense.** Listeners did not distinguish harsh from tense, because the stimuli differed only in aperiodicity.

*Inference.* If frustration gets a **tense** voice it moves toward anger. Our current frustrated row says "slightly tense". Frustration is better marked by **creak, sighs and lax or breathy release** (Laukka's creak finding), with tension kept for anger.

### 1d. Loudness: small steps are audible (Yanushevskaya, Gobl & Ní Chasaide 2013, full text)

- The study raised the loudness of a modal-voice stimulus by **2 dB**, keeping everything else the same.
- The authors say this alone produced "quite a dramatic" rise in high-activation ratings, including *indignant*. They again found tense voice "clearly linked to high activation states".
- *Inference.* A +2 dB step is perceptually large. Loudness is therefore a risky way to separate frustrated from angry, and frustration should stay at the low end.

### 1e. Hot vs cold anger in actor portrayals (via Scherer 2003, full text)

- **Different variants.** Scherer: "the important vocal differences between the expression as hot anger (explosive rage) and cold, subdued or controlled, anger may explain some of the lack of replication" in anger acoustics. Researchers usually do not say which variant they recorded.
- **Confusions stay in the family.** Reporting Banse & Scherer 1996, Scherer says "hot anger is confused consistently only with cold anger and contempt", and most confusions fall within emotion families.
- **Cold anger is weakly predicted by global acoustics.** In Scherer's Table 3 (modified from Banse & Scherer 1996, Table 8), listener ratings were regressed on acoustic parameters. The multiple R was **0.63 for hot anger** and **0.16 for cold anger**.
  - These values come from my own text extraction of the table. The 14 R values line up with the 14 emotion columns, but check them against the printed table before quoting.
  - *Inference.* The global parameters in that table (mean F0, F0 SD, energy, voiced duration, spectral balance) explain listeners' cold-anger judgments poorly. Listeners must be using other cues, such as voice quality, contour or local timing.
- **Theoretical predictions.** Scherer's Table 6 (adapted from Scherer 1986) gives separate predicted profiles for irritation/cold anger and rage/hot anger. Double symbols mark stronger predicted changes. My extracted text of that table was misaligned, so I do not report its cell values.

### 1f. Acted anger magnitudes, for scale (Pell et al. 2009, full text)

**Corpus.** Lay actors producing pseudo-utterances, 4 speakers per language. Only perceptually valid tokens were analysed. F0 is normalised to each speaker's "resting frequency" R: a value v means F0 = R × (1 + v).

| Language | Anger f0Mean | Neutral f0Mean | Derived F0 shift | Anger rate (syll/s) | Neutral rate | Derived rate change |
|---|---|---|---|---|---|---|
| English | 0.72 | 0.24 | 1.72/1.24 = 1.387, so **+5.7 st** | 3.91 | 4.75 | **−18%** |
| Hindi | 1.25 | 0.24 | 2.25/1.24 = 1.815, so **+10.3 st** | 6.39 | 5.15 | **+24%** |

- **F0 range.** In units of R, the range for anger vs neutral was 1.39 vs 0.59 in English (×2.4) and 1.86 vs 0.67 in Hindi (×2.8).
- *Inference.* Acted full-blown anger is far larger than authentic irritation (+2.8 st, no range increase). Even the *direction* of rate change for anger varies with language and speaker. Rate alone is therefore not a reliable anger marker. A *slower* rate is the more consistent sign of irritation in real data (Laukka 2011; Ang 2002).

### 1g. Real anger detection: cues and limits

- **Burkhardt et al. 2009** (German IVR, full text): "in contrast to pitch and energy related features, duration measures do not play an important role for this data while cepstral information does."
- **Burkhardt et al. 2006** (full text): in real data, "differences between anger and non-anger are often very tiny".
- **Liscombe, Riccardi & Hakkani-Tür 2005** (AT&T How May I Help You, full text): filled pauses such as "oh", and non-speech noises such as **sighs**, correlated with negative user state.
- **Schewski et al. 2025** (PLoS One systematic review of non-acted studies, full text read up to the first 100k characters): anger was "associated with elevated fundamental frequency (F0), increased speech volume, and faster speech rate", but this rests on only two studies. None of the 39 included studies examined frustration.

### Q1 summary: separating features

| Feature | Frustration / irritation (real speech) | Hot anger | Source strength |
|---|---|---|---|
| F0 mean | up, moderately (+2.8 st, measured for *clear* irritation) | up, more (acted +5.7 st English) | measured: Laukka; Pell |
| F0 range / variability | **not widened** (F0 SD ns; Q1 and Q5 both +2.4 st) | widened | measured: Laukka; Pell; Juslin & Laukka summary in Laukka Table 1 |
| Loudness | up (+4.3 dB in machine-directed calls) | up | measured: Laukka. Small steps are very audible (Yanushevskaya 2013). |
| Tempo | **slower** (Laukka −9%; Ang "slower speaking rates") | faster in most posed studies, but language-dependent (Pell) | measured |
| Contour | fewer rising-F0 frames (Laukka); high F0 maxima and rises also predicted frustration (Ang) | not measured here | measured, but mixed |
| Voice quality | **creak** (Laukka); sighs and filled pauses (Liscombe) | **tense voice** (Gobl), more high-frequency energy (posed anger summary) | measured / perceptual |
| Hyperarticulation, emphasis, repetition | co-occurs with irritation (Laukka footnote); increases as irritation grows (Batliner, see Q2) | — | mixed: Ang found hyperarticulation independent of emotion |

---

## Q2. How intense is anger in real calls, and how fast does it build?

### Intensity: mostly mild, mostly controlled

**Shares of annoyed vs angry turns in real speech:**

| Source | Corpus | What they found | Derived share |
|---|---|---|---|
| Ang et al. 2002 (full text) | Communicator, human–computer | Of 49,553 labels: NEUTRAL 83.84%, **ANNOYED 7.62%**, **FRUSTRATED 0.72%** (the authors' FRUSTRATED class targets "only extreme cases of anger") | 0.72/(7.62+0.72) = **≈9% of negative labels are the strong class** |
| Schmitt, Heinroth & Liscombe 2009 (full text) | 1,911 real calls to an internet-support IVR | 90.2% non-angry, **3.4% annoyed**, **0.7% angry**, 5.1% garbage. "429 calls (i.e. 22.4%) contained annoyed or angry utterances." | 0.7/(3.4+0.7) = **≈17% of negative turns are angry** |
| Burkhardt et al. 2009 (full text) | 26,970 turns, German telecom IVR | Labels on a 1–5 scale (1 not angry, 2 not sure, 3 slightly angry, 4 clear anger, 5 clear rage). About 10% garbage, "almost 20%" unsure, **7% angry** (this class includes "slightly angry") | — |
| Laukka et al. 2011 (full text) | Swedish IVR | 96.1% neutral, 1.7% emphatic, 2.2% negative (mostly irritation and resignation). Clear exemplars "were rare". | — |

**Human–human call centres:**

- **Vidrascu & Devillers 2005** (full text): in a French stock-exchange customer-service corpus, "emotions were mainly shaded and moderate due to the politeness rules and social conventions". Their fine-grained labels include Annoyance, Impatience, ColdAnger and HotAnger as separate classes.
- **Devillers & Vidrascu 2006** (full text):
  - About 11% of utterances were non-neutral in the financial corpus, against 30% in a medical-emergency corpus.
  - In the financial corpus "the interlocutors attempt to control the expression of their internal attitude".
  - In the medical corpus the top caller classes were neutral 67.6%, anxiety 17.7%, stress 6.5%, relief 2.7% and hurt 1.1%. Anger was not in the top five.

**Regulation of strong anger:**

- **Scherer 2003** (full text): regulation by display rules is "particularly salient in the case of very intense emotions, such as hot anger".
- **Batliner et al. 2003** (full text):
  - In transactional situations, display rules lead to "a camouflage of emotions".
  - They cite Scherer & Ceschi's lost-luggage field study, which observed no "single, pure, unmixed emotion".
  - A call-centre system should therefore look not for "full-blown anger, but all forms of slight or medium irritation ... that may become real (hot) anger".

**Answer.** In real service calls, negative affect is mostly *annoyance or irritation*. Clear anger is a minority of negative turns: about 9–17% in the two corpora with comparable labels. Rage is rarely reported. Anger that does occur is usually controlled. Hot anger is the regulated exception.

### Build-up: gradual, cumulative, failure-driven

- **Batliner et al. 2003** (full text; German Wizard-of-Oz study with a scripted, malfunctioning appointment system):
  - The dialogue ran in six phases of about 20 turns each.
  - There is "usually no sharp contrast between these states in the user but a slow transition from, for instance, slightly troubled to angry".
  - Repetitions, strong emphasis and hyper-articulation were least frequent in the cooperative phase and increased "when the speakers are getting irritated and more and more angry". Most then "go down a little again towards the end", which the authors read as speakers being "so frustrated" that they stop adapting.
  - Repetition in response to a misunderstanding became 4–5 times more likely at the fifth occurrence than at the first or second.
- **Burkhardt et al. 2006** (full text; real voice-portal calls): a regression predicting current-turn anger (R² = .106) found:
  - **last-turn anger** β = .23
  - number of angry turns so far β = .15
  - last turn a recognition failure (no-match) β = .12
  - *Inference.* Anger is persistent and builds up from recent failures. Most of the variance remains unexplained.
- **Ang et al. 2002:** "users are rarely frustrated during the first five utterances". Frustration rises after system errors.
- **Laukka et al. 2011:** "irritated utterances often appeared in the beginning of the speech episodes, where the obstruction was novel"; resignation came at the end, "where the speakers had realized that they would not be understood".
- **Liscombe et al. 2005:** adding features from the previous two turns raised classification accuracy from 77.0% to 79.0%. This supports turn-to-turn continuity of state.
- **Lefter et al. 2022** (Frontiers in Computer Science, full text read up to the first 100k characters): in acted and role-played escalation corpora, pitch and intensity increase with escalation level, and the high class is confused most with the medium class. The paper does not analyse change over turns and has no call-centre data.
- **Gap.** I found **no** study with measured turn-by-turn acoustic trajectories in human–human customer-service calls. Danieli, Riccardi & Alam 2015 ("Emotion unfolding and affective scenes", ICMI workshop) model emotion unfolding in real call-centre conversations, but I read only the abstract and it gives no trajectories.

**Implications for our arc** (*inference* from the above):

1. **anxious → frustrated after one unwelcome fact is plausible**, if the frustration is mild. Laukka found irritation at the *start* of an obstruction. The step should land near the irritation profile (slower, creaky, F0 level slightly up), not near anger.
2. **frustrated → angry after one more cut-in is fast.** Batliner, Ang and Burkhardt all tie anger to *accumulated* failures and repetitions. Options, preferred first:
   - (a) Keep one angry turn but make it **controlled anger**, sitting one clear step above frustration (rows below).
   - (b) Add a second frustrated turn before the peak, with the caller repeating their own point. Repetition is the measured marker of rising irritation.
3. **angry → frustrated → frustrated** matches the measured persistence of anger (last-turn anger predicts current anger). The flat-then-drop pattern Batliner saw at dialogue end supports the move into confused and disappointed.

---

## Q3. Proposed rows

All values are relative to the same speaker's neutral turn. "Interp." means interpolated, not measured.

| Row | F0 mean | F0 range | Loudness | Rate | Voice quality / delivery | Evidence and status |
|---|---|---|---|---|---|---|
| **upset** (bridge into frustrated) | +1.5..+2.5 st *(unchanged)* | 0..+5% *(unchanged)* | **−1..+1 dB** (was 0..+1) | **0..−5%** (was 0..+5%) | Slight creak at phrase ends; one audible exhale or sigh allowed; **not** tense | Directions follow authentic irritation (Laukka 2011: slower, creak). Values interp. between anxious (+2..+3 st, −2..−4 dB) and the new frustrated row. |
| **frustrated** | **+1..+2 st** (was "up, secondary") | **0..+5%** (was +5..+10%) | +1..+2 dB *(unchanged)* | **−5..−10% (slower)** (was +5..+10%) | Deliberate, measured delivery. Stress on 1–2 key words. Creaky or lax phrase endings. Sighs and fillers ("oh", "see…") allowed. Mostly falling ends, few rises. **No pressed or tense phonation.** | Rate direction measured (Laukka −9%; Ang "slower speaking rates"). No range widening measured (Laukka: F0 SD ns, Q1 and Q5 both +2.4 st). Creak measured (Laukka H1−A3). Sighs and fillers measured (Liscombe 2005). Magnitudes interp., set **below** Laukka's measured +2.8 st / +4.3 dB because those were clear irritation in machine-directed calls, where callers speak "slow and loud" (Burkhardt 2006). |
| **angry** (real-call peak, controlled) | **+2.5..+4 st** (was "up, secondary") | +15..+20% *(unchanged)* | **+3..+4 dB** (was +2..+4) | **0..+10%** (was +10..+20%) | **Tense or pressed voice** with brighter, more high-frequency energy. Firm, clipped syllables with emphatic stress on several words. Falling, final-sounding phrase ends. No shouting, no screaming, no breaks in the voice. | Tense voice measured perceptually (Gobl 2003). Directions for F0 variability and high-frequency energy come from the posed-anger summary (Laukka 2011, Table 1). F0 mean interp. between authentic irritation (+2.8 st) and acted English anger (+5.7 st), at the low end because real anger is mostly controlled (Q2). Rate interp.: acted anger rate changes in opposite directions by language (Pell −18% / +24%), and Burkhardt 2009 found duration features unimportant for real anger, so rate is not used as the main anger cue. Range kept from the current row; no read source gives a % value. |

**Why these keep frustrated and angry apart** (*inference*):

1. **Tempo sign flips.** Frustrated is slower than neutral and angry is neutral to slightly faster. Before, both were faster.
2. **F0 range.** Frustrated range is flat (0..+5%) and angry range is widened (+15..+20%). Before, the gap was only 5–10 points.
3. **Phonation.** Frustrated is creaky or lax, with sighs. Angry is tense or pressed. Before, both were "tense".
4. **F0 level and loudness.** The gaps are at least 0.5 st and about 1–2 dB. These are deliberately *not* the main separators, because authentic irritation already raises both (Laukka).

**Frustrated is now closer to neutral** on the dimensions listeners read as activation (range, tempo, tension). That fits the evidence that real irritation is subtle: human 3-way recall was 56.7%, with 35.9% of irritated utterances heard as neutral (Laukka 2011).

---

## Q4. How much change do listeners need? Indian English and Hindi

**Irritation vs neutral, and irritation vs anger:**

- **Laukka 2011.** Human recall of irritated utterances was **56.7%**. Errors went mostly to neutral (35.9%), rarely to resignation (7.4%). Listener agreement on the rating scales was high (intraclass R = .87–.93).
  - *Inference.* Real irritation sits close to neutral, and its main confusion is with neutral, not with anger.
- **Ang 2002.** Agreement among individual labellers was only about 71% (kappa .47), even with annoyed and frustrated grouped together.
- **Schmitt 2009.** "A distinction between non-angry and somewhat annoyed callers is rather difficult even for humans."
- **Burkhardt 2009.** Labellers were unsure about anger in almost 20% of turns.
- **Banse & Scherer 1996, as reported in Laukka 2011 and Scherer 2003.** Listeners "could discriminate between different members of the same emotion family (e.g., irritation and rage)". Hot anger was still confused consistently with cold anger, and with contempt.
- **Juslin & Laukka 2001** (abstract only). Strong-intensity portrayals were decoded more accurately than weak ones, and portrayals of the same emotion at different intensities had different cue patterns. F0 and high-frequency energy predicted intensity ratings. Laukka 2011 adds (full text) that in that study "differences in acoustic measures were actually larger between different intensities of the same emotion category than between different emotion categories".
  - *Inference.* Weak anger and strong anger can differ acoustically as much as anger and another emotion do. Frustrated vs angry is therefore mainly an *intensity and voice-quality* contrast, so it is fragile.
- **Loudness steps.** A +2 dB step on modal voice produced a "dramatic" rise in high-activation ratings (Yanushevskaya 2013). Large loudness differences are not needed to change perceived activation.
- **Pitch.** I could not verify a pitch just-noticeable-difference figure for speech in this session. A search result attributed 1.5–2 st to 't Hart 1981, but I could not open the paper. The 0.5 st F0 gap between the frustrated and angry rows is a judgment call, and the tempo, range and phonation contrasts are meant to carry the distinction.
- **Categorical boundary.** See also our sibling note `bridge_emotions_survey_2026-12-08.md` (Laukka 2005: a categorical boundary on vocal-emotion continua). I did not re-read that source in this session.

**Indian English and Hindi:**

- **Pell et al. 2009** (full text) is the only measured Hindi source found. It is acted, uses lay actors (4 Hindi speakers) and pseudo-utterances.
  - Hindi anger had the **fastest** speaking rate (+24% vs neutral, derived) and F0 mean about **+10.3 st** (derived).
  - English speakers' anger was **slower** than neutral (−18%).
  - Hindi listeners recognised anger at 74%. Hindi disgust was often heard as anger (57% of disgust errors), and neutral as sadness (78% of neutral errors).
  - *Inference.* Hindi-speaking actors' prototypical anger may be fast and high-pitched. That is another reason to keep our *frustrated* row slow and narrow-range, so it is not read as anger.
- **No study found** of irritation vs anger, or of real call-centre emotion, in Indian English or Hindi.
  - Kumar et al. 2022 (arXiv 2204.02814, "Aggression in Hindi and English speech") appeared in search results. I did not read it, so it is not cited for any claim.
  - Batliner 2003 says display rules apply "at least in transactional situations in western societies, but most likely in every society and culture". This is not Indian-specific evidence.

---

## Q5. TTS wording for Fish Audio S3

**What Fish's docs say** (read 2026-12-08, https://docs.fish.audio/developer-guide/core-features/emotions):

- **Tag descriptions:**
  - `[angry]`: "Frustrated, aggressive", used for "Complaints, warnings".
  - `[frustrated]`: "Annoyed, exasperated", used for "Technical issues, delays".
  - `[upset]`: "Disturbed, distressed".
- **Intensity scale** for the anger family: frustrated (mild), angry (moderate), furious (intense).
- **Free text.** "Bracket cues can use natural language descriptions and are not limited to a fixed set of tags".
- **Modifiers** such as `[slightly sad]` and `[extremely angry]`.
- **Combining.** Up to three combined cues; one primary emotion per sentence; no conflicting emotions.
- **S3.** "S3 Pro and Drama 3 accept the same [bracket] cues, plus paired scoped tags that change only the words they wrap".
- **What the docs do not say:** how any of these descriptions actually change the audio. I make no claim about Fish's behaviour beyond the text above.

**Observation from the docs** (*inference*). Fish describes `[angry]` with the word "Frustrated" and adds "aggressive". A bare `[angry]` tag may therefore pull toward aggression. A bare `[frustrated]` tag sits next to angry on Fish's own scale.

**Descriptive words used in the literature:**

| Target | Labels the literature uses | Suggested Fish cue (to A/B test, not verified) |
|---|---|---|
| frustrated / irritated (controlled) | irritation, annoyance, impatience (Devillers/Vidrascu label set); "somewhat frustrated" (AT&T HMIHY label set, Liscombe 2005); "slightly angry" (Burkhardt 2009 scale); "exasperated" (Fish's own gloss of `[frustrated]`) | `[irritated, controlled]`, `[slightly frustrated]`, `[impatient, tired]`, `[exasperated sigh]` |
| angry, real-call peak | "cold, subdued or controlled anger" (Scherer 2003); ColdAnger (Devillers/Vidrascu); "clear anger" (Burkhardt 2009) | `[angry, controlled]`, `[cold anger, firm]`, `[slightly angry]` |
| avoid for this dataset | "hot anger (explosive rage)" (Scherer 2003); "clear rage" (Burkhardt 2009); Fish `[shouting]`, `[screaming]`, `[furious]`, `[extremely angry]` | — |

**Practical suggestions:**

- Pair the emotion cue with delivery words that match the rows: "slow", "measured", "sighing" for frustrated; "firm", "clipped", "tense" for angry.
- Do not combine `[frustrated]` and `[angry]` in one sentence. The docs advise against mixing emotions.
- Run a small listening test, synthesising the same sentence with each cue, before fixing the vocabulary.

---

## Confusability notes

1. **Frustrated vs neutral** is the main real-world confusion (Laukka: 35.9% of irritated utterances heard as neutral). Lowering frustration's intensity will make some frustrated turns sound neutral. Lexical content (complaint wording, repetition of one's own point) should carry part of the label. Liscombe 2005 and Burkhardt 2006 both found lexical and dialogue features help.
2. **Frustrated vs angry** is a within-family, intensity-driven contrast (Banse & Scherer via Scherer 2003; Juslin & Laukka 2001). The rows rely on tempo direction, F0 range and phonation (creaky vs tense) rather than on F0 level or loudness alone.
3. **Upset vs frustrated** now differs mainly in loudness (upset −1..+1 dB vs frustrated +1..+2 dB) and in the frustrated row's stronger slowing and stress. Their F0 ranges overlap, so expect some confusion. Upset is a bridge, so this is acceptable.
4. **Angry vs anxious.** Both raise F0. Angry is louder and tense, anxious is quieter with uneven rate. These rows are unchanged.
5. **Loudness overlap with authentic irritation.** Laukka measured +4.3 dB for clear irritation, which is above our new frustrated cap and equal to our angry cap. Our loudness values are a design choice for separation, not a reproduction of measured magnitudes.

---

## References

Access level: **FT** = full text read; **Abs** = abstract only; **NR** = not readable or not read (listed only to show it was checked).

- Ang, J., Dhillon, R., Krupski, A., Shriberg, E., & Stolcke, A. (2002). *Prosody-based automatic detection of annoyance and frustration in human-computer dialog.* ICSLP 2002, 2037–2040. https://people.cs.pitt.edu/~litman/courses/cs3710/AngEtAl.pdf (course-hosted copy). **FT**
- Banse, R., & Scherer, K. R. (1996). *Acoustic profiles in vocal emotion expression.* JPSP 70(3), 614–636. https://archive-ouverte.unige.ch/unige:102055. **NR**: scanned PDF without a text layer. Used only via Scherer 2003 and Laukka 2011.
- Batliner, A., Fischer, K., Huber, R., Spilker, J., & Nöth, E. (2003). *How to find trouble in communication.* Speech Communication 40, 117–143. https://perso.lisn.upsaclay.fr/waller/cours/fr/articles/old_2007/devillers2.pdf. **FT**
- Burkhardt, F., Ajmera, J., Englert, R., Stegmann, J., & Burleson, W. (2006). *Detecting anger in automated voice portal dialogs.* Interspeech 2006, 1053–1056. https://www.isca-archive.org/interspeech_2006/burkhardt06_interspeech.pdf. **FT**
- Burkhardt, F., Polzehl, T., Stegmann, J., Metze, F., & Huber, R. (2009). *Detecting real life anger.* ICASSP 2009, 4761–4764. https://isl.iar.kit.edu/english/5552.php (PDF). **FT**
- Busso, C., et al. (2025). *The MSP-Podcast Corpus.* arXiv:2509.09791. https://arxiv.org/html/2509.09791v1. **FT, partial.** Read for background only: it lists frustration and annoyance as secondary labels and gives no frustration-vs-anger acoustics.
- Danieli, M., Riccardi, G., & Alam, F. (2015). *Emotion unfolding and affective scenes: A case study in spoken conversations.* ERM4CT @ ICMI 2015. https://elmi.hbku.edu.qa/en/publications/emotion-unfolding-and-affective-scenes-a-case-study-in-spoken-con/. **Abs**
- Devillers, L., & Vidrascu, L. (2006). *Real-life emotions detection with lexical and paralinguistic cues on human-human call center dialogs.* Interspeech 2006, 801–804. https://www.isca-archive.org/interspeech_2006/devillers06_interspeech.pdf. **FT**
- Fish Audio. *Emotions* (developer guide). https://docs.fish.audio/developer-guide/core-features/emotions. **Read 2026-12-08**
- Gobl, C., & Ní Chasaide, A. (2003). *The role of voice quality in communicating emotion, mood and attitude.* Speech Communication 40, 189–212. https://perso.lisn.upsaclay.fr/waller/cours/fr/articles/old_2007/devillers1.pdf. **FT**
- Juslin, P. N., & Laukka, P. (2001). *Impact of intended emotion intensity on cue utilization and decoding accuracy in vocal expression of emotion.* Emotion 1, 381–412. https://read.qxmd.com/read/12901399/. **Abs**
- Laukka, P., Neiberg, D., Forsell, M., Karlsson, I., & Elenius, K. (2011). *Expression of affect in spontaneous speech: Acoustic correlates and automatic detection of irritation and resignation.* Computer Speech & Language 25(1), 84–104. https://www.cs.columbia.edu/~julia/papers/laukkaetal11.pdf. **FT**
- Lefter, I., Baird, A., Stappen, L., & Schuller, B. W. (2022). *A cross-corpus speech-based analysis of escalating negative interactions.* Frontiers in Computer Science 4. https://www.frontiersin.org/articles/10.3389/fcomp.2022.749804/full. **FT, partial**
- Liscombe, J., Riccardi, G., & Hakkani-Tür, D. (2005). *Using context to improve emotion detection in spoken dialog systems.* Interspeech 2005. https://www.cs.columbia.edu/nlp/papers/2005/liscombe_al_05a.pdf. **FT**
- Pell, M. D., Paulmann, S., Dara, C., Alasseri, A., & Kotz, S. A. (2009). *Factors in the recognition of vocally expressed emotions: A comparison of four languages.* Journal of Phonetics 37, 417–435. https://www.mcgill.ca/pell_lab/files/pell_lab/pell_paulmann_dara_alasseri__kotz_2009_0.pdf. **FT**
- Scherer, K. R. (2003). *Vocal communication of emotion: A review of research paradigms.* Speech Communication 40, 227–256. https://access.archive-ouverte.unige.ch/access/metadata/5ede77a6-8579-42b7-b6d5-b286d66a3ae0/download. **FT.** Table values were taken from my own text extraction and should be checked against the printed table.
- Schewski, L., Magimai Doss, M., Beldi, G., & Keller, S. (2025). *Measuring negative emotions and stress through acoustic correlates in speech: A systematic review.* PLoS One 20(7): e0328833. https://pmc.ncbi.nlm.nih.gov/articles/PMC12289014/. **FT, partial**
- Schmitt, A., Heinroth, T., & Liscombe, J. (2009). *On NoMatchs, NoInputs and BargeIns: Do non-acoustic features support anger detection?* SIGDIAL 2009, 128–131. https://aclanthology.org/W09-3918.pdf. **FT**
- Vidrascu, L., & Devillers, L. (2005). *Detection of real-life emotions in call centers.* Interspeech 2005. https://www.isca-archive.org/interspeech_2005/vidrascu05_interspeech.pdf. **FT**
- Yanushevskaya, I., Gobl, C., & Ní Chasaide, A. (2013). *Voice quality in affect cueing: does loudness matter?* Frontiers in Psychology 4:335. https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2013.00335/full. **FT, partial** (first 100k characters)

**Checked but not usable this session:**

- Goudbeek & Scherer 2010, JASA: not obtained.
- Lee & Narayanan 2005, IEEE TSAP: only a search snippet was seen.
- 't Hart 1981, JASA: PDF did not load.
- Scherer & Ceschi 2000: abstract not obtained.
- Kumar et al. 2022, arXiv: not read.
- IEMOCAP per-class arousal and dominance values: no source found.
