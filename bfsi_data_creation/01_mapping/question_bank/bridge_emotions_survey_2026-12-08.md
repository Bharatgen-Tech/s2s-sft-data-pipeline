# Bridge emotions: vocal-acoustics literature survey (2026-12-08)

Scope: acoustic rows (relative to the speaker's own neutral) for six Fish Audio "bridge" tags, which open a turn when the customer moves between two of our main emotions: **upset, doubtful/uncertain, resigned, hopeful, relaxed, surprised**. The rows use the same format as the main table: F0 mean / F0 range / loudness / rate / voice quality.

## Ground rules used in this note

- Every literature claim below comes from a paper whose **full text** or **abstract** I read in this session. The access level is given in the reference list.
- **Direction-only** means the paper reports higher/lower but gives no number I could use.
- **Derived** means I converted a published table value into our units (semitones, dB, %). The conversion is shown so it can be checked.
- **Interpolated, not measured** means I chose the value myself so the row sits between its two neighbour emotions. Most numbers in the proposed rows are of this kind.
- Our main-emotion rows were built from Banse & Scherer 1996, Scherer 2003 and Juslin & Laukka 2003. I could not get readable text for those papers in this session: the Banse & Scherer PDF is a scanned image, and the other two are paywalled. They are therefore **not** cited for any new claim here.
- Swerts & Krahmer 2005 (JML) was also not accessible: the PDF returned 403 and no abstract is indexed. I used the closely related Krahmer & Swerts 2005 (*Language and Speech*) abstract instead.

## Cross-cutting findings (read first)

1. **Authentic call-centre-type expressions are weaker than acted ones.** Laukka et al. 2011 (Swedish telephone voice-service calls, 8 kHz) found acoustic correlates "similar to previous findings obtained with posed expressions, though the effect sizes were smaller". Human 3-way recall (irritation / resignation / neutral) was only 57.7% (chance 33%). Values derived from acted corpora below (Pell et al. 2009) should therefore be scaled down heavily.
2. **Speaker-relative values are measured within each speaker.** Laukka et al. 2011 compared each speaker's affective and neutral utterances. Pell et al. 2009 normalised F0 to each speaker's "resting frequency". This matches our neutral-relative convention.
3. **Midpoints may not be heard as midpoints.** Laukka 2005 built synthetic continua between two vocal emotions in equal physical steps. Listeners heard "2 distinct sections separated by a sudden category boundary", and discrimination was better across the boundary than within it. A bridge row placed exactly halfway between two emotions may therefore be heard as one neighbour or the other. Bridge tags probably need a **distinctive cue of their own** (a sigh, a hesitation filler, a rising terminal, an onset pitch spike) as well as intermediate numbers. Against this, Cowen et al. 2019 found that for nonverbal vocal bursts "the emotion categories ... are bridged by smooth gradients with continuously varying meaning". The evidence is mixed: speech prosody is categorical in Laukka 2005, while vocal bursts are graded in Cowen 2019.
4. **Indian-relevant data point.** Pell et al. 2009 includes **Hindi** speakers and listeners. Hindi neutral expressions "were frequently confused for sadness (78% of all errors to neutral stimuli)". This is a direct warning for the resigned / disappointed / neutral boundary with Indian speakers.
5. **Positive states are harder to carry in prosody alone.** Kamiloglu et al. 2020 (review of 108 studies) report mean recognition of 60% for positive emotions in speech prosody, against 71.7% for nonverbal vocalisations. Hopeful and relaxed may therefore need lexical or nonverbal support (breath, laugh, sigh) to be heard.

---

## 1. upset

**Between:** anxious / worried / confused → frustrated, and angry → frustrated (on the way down).

**Literature**

- No acoustic study of "upset" as a labelled category was found. The row is assembled from irritation (nearest measured authentic state) plus our anxious and worried rows.
- *Irritation, authentic telephone speech* (Laukka et al. 2011, Table 4, full text). These are derived values and assume F0M is in log10 Hz (consistent with the table's means of about 2.2):
  - F0 mean higher: 2.29 vs 2.22, about **+2.8 st**.
  - F0 max (Q5) higher. F0 SD: **no significant difference**.
  - Mean intensity higher: 71.8 vs 67.5 dB, about **+4.3 dB**. Max intensity +4.7 dB.
  - Syllable duration *longer*: 0.451 vs 0.412 s, so rate is about **−9%**. The authors attribute this to hyper-articulation, because many "emphatic" utterances were relabelled as irritated.
  - Voice quality: perceived irritation correlated negatively with H1−A3, which the authors read as "an association between perceived irritation and creaky voice quality".
- Goudbeek & Scherer 2010 (abstract; GEMEP corpus, 12 emotions): "although arousal dominates for many vocal parameters ... spectral balance and spectral noise ... are specifically related to valence and potency/control". This is direction only. It supports separating upset from anxious mainly by voice quality and spectral balance rather than by F0 alone.

**Proposed row**

| F0 mean | F0 range | loudness | rate | voice quality |
|---|---|---|---|---|
| +1.5..+2.5 st | 0..+5% | 0..+1 dB | 0..+5% (may slow on stressed words) | tense, slightly creaky/pressed |

- F0 mean: interpolated. It sits between worried/anxious (+1..+3 st) and frustrated (F0 "up, secondary"), and stays below Laukka's measured +2.8 st for irritation.
- F0 range, loudness and rate: interpolated between worried/anxious (−10% range, −1..−4 dB, −5% or fluctuating rate) and frustrated (+5..+10% range, +1..+2 dB, +5..+10% rate).
- Voice quality: direction from Laukka 2011 (creak with irritation).

**Confidence: Low.** No study of "upset" exists. Only the irritation side of the blend is measured, and the anxiety side has no new source.

**Evidence:** "Irritation raises F0 (~+2.8 st) and intensity (~+4 dB) and is perceived with creakier voice in authentic call speech (Laukka et al. 2011); upset placed between worried and frustrated (interpolated)."

**Confusability:** irritation vs neutral recall was ~58% for humans in Laukka et al. 2011. No direct upset vs frustrated data.

---

## 2. doubtful / uncertain

**Between:** frustrated → confused, confused → neutral, neutral → confused.

**Literature**

- Krahmer & Swerts 2005 (abstract, *Language and Speech*): "when adult speakers were uncertain they were more likely to produce **fillers, delays, high intonation**, eyebrow movements, and 'funny faces'". This is direction only and is the same research line as the Swerts & Krahmer 2005 JML paper we already use.
- Brennan & Williams 1995 (abstract, via search summary): filled pauses and longer latencies (5 s vs 1 s) lowered listeners' feeling-of-another's-knowing for answers. Listeners read these as metacognitive uncertainty cues. Direction only.
- Jiang & Pell 2017, *The sound of confidence and doubt* (abstract and full text not accessible; **secondary**, as quoted in Ji, Hu & Jiang 2022, full text read): "the confident expressions were highest in the variation of fundamental frequency (f0), mean amplitude, and amplitude range, but were lower than the unconfident ones in the mean f0". The paper also notes that a speaker "could simply lengthen the production of certain constituents to mark their lack of confidence". Direction only. Put together:
  - Doubt has **higher mean F0**, **less F0 variation**, **lower loudness** and **lengthening** relative to confidence.
  - Caveat: this comparison is against *confident* speech, not against neutral.

**Proposed row**

| F0 mean | F0 range | loudness | rate | voice quality |
|---|---|---|---|---|
| +0.5..+1 st, rising terminal | −5..0% | −0.5..0 dB | −5% (lengthened words, short pre-utterance delay) | modal; hesitation filler ("um/uh") at onset |

- F0 mean: direction from Jiang & Pell 2017 (secondary); the value is interpolated between neutral (0) and confused (0..+1 st).
- Rising terminal: Krahmer & Swerts 2005.
- F0 range and loudness: direction from Jiang & Pell 2017 (secondary); values interpolated.
- Rate: direction from Jiang & Pell 2017 (lengthening) and Krahmer & Swerts 2005 / Brennan & Williams 1995 (delays); the value is interpolated between neutral (0%) and confused (−10%).

**Confidence: Medium.** Three independent sources agree on direction (high/rising pitch, fillers, delays/lengthening). All magnitudes are interpolated.

**Evidence:** "Uncertainty brings fillers, delays and high/rising intonation (Krahmer & Swerts 2005; Brennan & Williams 1995); doubt has higher mean F0, less F0 variation and lower amplitude than confidence (Jiang & Pell 2017, via Ji et al. 2022)."

**Confusability:** acoustically this is very close to our **confused** row (the same cue family). The difference should come mainly from degree and from lexical content. No paper tests doubtful vs confused directly.

---

## 3. resigned

**Between:** frustrated / confused → disappointed, and disappointed → neutral.

**Literature**

- Laukka et al. 2011 (full text, Table 5; authentic telephone speech, resigned vs same-speaker neutral, N = 15–17 speakers). Derived values, assuming F0M is in log10 Hz:
  - F0 mean lower: 2.20 vs 2.26, about **−2.4 st**. F0 max (Q5) lower.
  - F0 SD smaller: 0.045 vs 0.057, about **−21%**.
  - Mean intensity lower: 60.8 vs 64.9 dB, about **−4.1 dB**. Max intensity −4.7 dB. Intensity SD smaller.
  - Syllable duration longer: 0.462 vs 0.343 s, so rate is about **−26%**.
  - Not significant: shimmer (0.148 vs 0.100), H1−H2, jitter, F0 fall fraction. Voice-quality differences are therefore **not** supported by this paper.
  - Authors' summary: "resignation was associated with lowered pitch ... and intensity ... the variability of pitch and intensity ... was smaller ... and resigned utterances also had lower speech rate".
- Note for our table: these measured resignation values are *larger* than our current **disappointed** row (down / −20% / −2 dB / −10..−15%), even though that row cites the same paper. Either disappointed should be deepened, or resigned (milder, as a bridge) and disappointed will be very hard to tell apart.

**Proposed row**

| F0 mean | F0 range | loudness | rate | voice quality |
|---|---|---|---|---|
| −0.5..−1 st | −10..−15% | −1..−2 dB | −5..−10% | lax, slightly breathy; sigh/exhale onset |

- Direction of all four numeric columns: measured in Laukka et al. 2011.
- Values: interpolated between neutral (0) and disappointed, and scaled to well below Laukka's measured magnitudes so that resigned sits between neighbours.
- Voice quality: interpolated. Laukka 2011 found no significant voice-source effect.

**Confidence: Medium.** Direction is measured in authentic service-call speech, which is the closest match to our domain. Magnitudes are interpolated.

**Evidence:** "Resignation lowers F0 (~−2.4 st), F0 variability (~−21%) and intensity (~−4 dB) and slows speech (~−26% rate) in authentic service calls (Laukka et al. 2011); bridge values scaled down (interpolated)."

**Confusability:**
- Laukka et al. 2011: listener "resignation" and "neutral" ratings were negatively correlated (r = −.50), but human 3-class recall was only 57.7%.
- Pell et al. 2009: **Hindi** neutral was confused with sadness in 78% of neutral errors. Resigned / disappointed / neutral is a high-risk boundary for Indian speakers.

---

## 4. hopeful

**Between:** worried → relieved.

**Literature**

- **No acoustic study of hope in speech was found.** Searches on "hope" with "vocal expression", "prosody" and "acoustic" returned nothing usable. Kamiloglu et al. 2020 (108 studies of positive emotions) does not include hope as a category.
- Nearest evidence (Kamiloglu et al. 2020, full text; direction only, relative to *other positive emotions*, not neutral):
  - Pitch "was high for epistemological emotions (amusement, interest, relief), moderate for savouring emotions (contentment and pleasure)".
  - Relief and interest were produced "at a faster rate than ... savouring emotions".
  - Hope is anticipatory and so arguably closest to interest/relief in this scheme. That placement is my inference, not the paper's.

**Proposed row**

| F0 mean | F0 range | loudness | rate | voice quality |
|---|---|---|---|---|
| +1..+1.5 st | −5..+5% (slight lift on key word) | −0.5..0 dB | −5..0% | tension easing (less tense than worried), slight smile possible |

- Every column is interpolated, not measured. The values sit between worried (+1..+2 st / −10% / −1..−2 dB / −5% / tense) and relieved (+1 st / falling / 0 dB / 0% / exhale).

**Confidence: Low.** There is no direct literature, and positive states are poorly recognised from prosody alone (Kamiloglu et al. 2020: 60% in speech prosody).

**Evidence:** "No acoustic study of hope found; interest/relief (epistemological positive emotions) are higher-pitched and faster than contentment (Kamiloglu et al. 2020); hopeful values interpolated between worried and relieved."

**Confusability:** hopeful is likely to collapse into relieved or curious. Kamiloglu et al. 2020 place relief and interest in the same high-pitch / loud / fast cluster.

---

## 5. relaxed

**Between:** worried → neutral, and worried / confused → satisfied.

**Literature**

- Kamiloglu et al. 2020 (full text; direction only, relative to other positive emotions):
  - "savouring positive emotions (contentment and pleasure) were lower in pitch, loudness, and speech rate".
  - "HNR was higher for pleasure and interest, moderate for relief and pride".
  - Shimmer "was higher for pleasure".
  - Pitch and loudness of high-arousal joy/amusement "were higher than low arousal emotions like pleasure and contentment".
- Goudbeek & Scherer 2010 (abstract): arousal "dominates for many vocal parameters". Relaxed is mainly a drop in arousal from worried, so most of its row follows from reversing worried's arousal cues. Direction only.

**Proposed row**

| F0 mean | F0 range | loudness | rate | voice quality |
|---|---|---|---|---|
| 0..+0.5 st | −5..0% | −0.5..0 dB | −5..0% | modal-to-lax, tension released, smoother (higher HNR) |

- F0 mean, range and rate: direction from Kamiloglu 2020 (contentment); values interpolated between worried and neutral/satisfied (0..−0.5 st, 0..−5%).
- Loudness: interpolated. Kamiloglu gives lower loudness for contentment, but satisfied is 0..+1 dB, so the value is kept near 0.
- Voice quality: direction from Kamiloglu 2020 (HNR). "Tension released" is interpolated as the absence of worried's tense voice.

**Confidence: Medium.** Direction is supported for contentment/pleasure and by the arousal argument. "Relaxed" itself is not a studied label, and all values are interpolated.

**Evidence:** "Low-arousal savouring states (contentment, pleasure) are lower in pitch, loudness and rate than other positive emotions, with smoother voice (Kamiloglu et al. 2020); arousal drives most vocal parameters (Goudbeek & Scherer 2010)."

**Confusability:** relaxed vs satisfied vs calm will be nearly identical acoustically. Kamiloglu 2020 notes low prosodic recognition for positive states in general.

---

## 6. surprised (NOT USED: dropped as a bridge on 8 Dec 2026 by Priti; replaced by [uncertain]. Kept here for the record.)

**Between:** relieved → worried, and curious / neutral → disappointed or confused.

**Literature**

- Pell et al. 2009 (full text; acted "pleasant surprise" on pseudo-utterances in English, German, **Hindi** and Arabic; F0 normalised to each speaker's resting frequency).
  - English: "surprise was expressed with a very high f0Mean, which surpassed fear, then anger, and then happiness" and "the widest f0Range".
  - Hindi: speakers "expressed fear and surprise by elevating their f0Mean". For f0Range, "surprise, anger, and happiness exhibited the widest f0Range".
- Derived from Pell et al. 2009 Table 4 (f0 = (observed − rest)/rest):

  | Language | F0 mean vs neutral | F0 range vs neutral | Speaking rate vs neutral | Happiness F0 mean, same speakers |
  |---|---|---|---|---|
  | Hindi | 2.44/1.24, about **+11.7 st** | 1.84 vs 0.67, about **×2.7** | 5.43 vs 5.15 syll/s, about **+5%** | +7.8 st |
  | English | about **+14.1 st** | ×4.8 | about **−7%** | not derived |

  These are acted, exaggerated portrayals.
- Kamiloglu et al. 2020 (full text, Table 3): positive surprise shows F0 mean ">" and F0 range ">" vs neutral, drawing on Pell et al. 2009's four language samples. Direction only.
- Sauter et al. 2010 (abstract only) analysed nonverbal surprise vocalisations, but the abstract gives no per-emotion acoustics. It is not used for numbers.
- Loudness: no measure found. Pell et al. 2009 measured only F0 and rate.

**Proposed row**

| F0 mean | F0 range | loudness | rate | voice quality |
|---|---|---|---|---|
| +3..+5 st on the onset word/phrase, then back toward target | +40..+60% | +1..+2 dB | 0..+5% | brief inhale/onset glottal attack, wide pitch excursion |

- F0 mean: direction measured in Pell 2009 (highest of all emotions). The value is interpolated: scaled down from the acted Hindi +11.7 st and kept above our happy row (+2..+4 st), since surprise exceeded happiness in Hindi.
- F0 range: direction measured in Pell 2009; value interpolated.
- Loudness: interpolated, not measured. No source found.
- Rate: Hindi direction from Pell 2009 (+5%). English went the other way (−7%), so treat rate as ~0.
- Voice quality: interpolated.
- **Note:** surprise cannot sit numerically "between" relieved and worried, or between curious and disappointed. The literature puts it at the top of the F0 scale. Use it as a short **onset spike** (first word or phrase) that then resolves into the destination emotion, not as a whole-turn midpoint.

**Confidence: Medium.** Direction (very high F0, wide range) is consistent across four languages including Hindi. Magnitudes come from acted data and are scaled down by me.

**Evidence:** "Surprise is produced with the highest F0 mean and widest F0 range of all emotions, including by Hindi speakers (Pell et al. 2009; Kamiloglu et al. 2020); onset-only magnitude scaled down from acted data (interpolated)."

**Confusability (strongest finding in this survey):** Pell et al. 2009 report that:
- English surprise "was frequently confused for happiness (77% of all error responses to surprise expressions)".
- In German, "happiness and surprise were also confusable in both directions".
- In Hindi, surprise "was recognized significantly worse than all other emotions (58%)".

Expect surprised to be heard as happy unless lexical content signals surprise.

---

## Summary table

| tag | F0 mean | F0 range | loudness | rate | quality | conf. |
|---|---|---|---|---|---|---|
| upset | +1.5..+2.5 st* | 0..+5%* | 0..+1 dB* | 0..+5%* | tense, slightly creaky | Low |
| doubtful | +0.5..+1 st*, rising terminal | −5..0%* | −0.5..0 dB* | −5%* + onset delay/filler | modal, filler onset | Medium |
| resigned | −0.5..−1 st* | −10..−15%* | −1..−2 dB* | −5..−10%* | lax/breathy, sigh onset* | Medium |
| hopeful | +1..+1.5 st* | −5..+5%* | −0.5..0 dB* | −5..0%* | tension easing* | Low |
| relaxed | 0..+0.5 st* | −5..0%* | −0.5..0 dB* | −5..0%* | lax, tension released, smoother | Medium |
| surprised | +3..+5 st* (onset only) | +40..+60%* | +1..+2 dB* | 0..+5%* | onset attack/inhale* | Medium |

\* interpolated, not measured. Directions are sourced as described in each section.

## References

Access level is given in brackets.

1. Laukka, P., Neiberg, D., Forsell, M., Karlsson, I., & Elenius, K. (2011). Expression of affect in spontaneous speech: Acoustic correlates and automatic detection of irritation and resignation. *Computer Speech & Language*, 25(1), 84–104. https://doi.org/10.1016/j.csl.2010.03.004 — PDF: https://www.cs.columbia.edu/~julia/papers/laukkaetal11.pdf [full text read; Tables 4, 5]
2. Kamiloğlu, R. G., Fischer, A. H., & Sauter, D. A. (2020). Good vibrations: A review of vocal expressions of positive emotions. *Psychonomic Bulletin & Review*, 27(2), 237–265. https://doi.org/10.3758/s13423-019-01701-x — PMC: https://pmc.ncbi.nlm.nih.gov/articles/PMC7093353 [full text read]
3. Pell, M. D., Paulmann, S., Dara, C., Alasseri, A., & Kotz, S. A. (2009). Factors in the recognition of vocally expressed emotions: A comparison of four languages. *Journal of Phonetics*, 37(4), 417–435. https://doi.org/10.1016/j.wocn.2009.07.005 — PDF: https://www.mcgill.ca/pell_lab/files/pell_lab/pell_paulmann_dara_alasseri__kotz_2009_0.pdf [full text read; Table 4]
4. Goudbeek, M., & Scherer, K. R. (2010). Beyond arousal: Valence and potency/control cues in the vocal expression of emotion. *JASA*, 128(3), 1322–1336. https://doi.org/10.1121/1.3466853 [abstract read]
5. Krahmer, E., & Swerts, M. (2005). How children and adults produce and perceive uncertainty in audiovisual speech. *Language and Speech*, 48(1), 29–53. https://doi.org/10.1177/00238309050480010201 — https://pubmed.ncbi.nlm.nih.gov/16161471/ [abstract read]
6. Brennan, S. E., & Williams, M. (1995). The feeling of another's knowing: Prosody and filled pauses as cues to listeners about the metacognitive states of speakers. *Journal of Memory and Language*, 34(3), 383–398. https://doi.org/10.1006/jmla.1995.1017 [abstract content via search summary only]
7. Jiang, X., & Pell, M. D. (2017). The sound of confidence and doubt. *Speech Communication*, 88, 106–126. https://doi.org/10.1016/j.specom.2017.01.011 [NOT read; cited only via #8]
8. Ji, Y., Hu, Y., & Jiang, X. (2022). Segmental and suprasegmental encoding of speaker confidence in Wuxi dialect vowels. *Frontiers in Psychology*, 13, 1028106. https://www.frontiersin.org/articles/10.3389/fpsyg.2022.1028106/full [full text partly read; source of the Jiang & Pell 2017 quotes]
9. Laukka, P. (2005). Categorical perception of vocal emotion expressions. *Emotion*, 5(3), 277–295. https://doi.org/10.1037/1528-3542.5.3.277 — https://pubmed.ncbi.nlm.nih.gov/16187864/ [abstract read]
10. Cowen, A. S., Elfenbein, H. A., Laukka, P., & Keltner, D. (2019). Mapping 24 emotions conveyed by brief human vocalization. *American Psychologist*, 74(6), 698–712. https://doi.org/10.1037/amp0000399 — https://pubmed.ncbi.nlm.nih.gov/30570267/ [abstract read]
11. Sauter, D. A., Eisner, F., Calder, A. J., & Scott, S. K. (2010). Perceptual cues in nonverbal vocal expressions of emotion. *Quarterly Journal of Experimental Psychology*, 63(11), 2251–2272. https://doi.org/10.1080/17470211003721642 [abstract read; no numbers used]

**Not accessed in this session, so no new claims are drawn from them:** Banse & Scherer 1996 (the PDF is a scanned image); Scherer 2003; Juslin & Laukka 2003; Swerts & Krahmer 2005 (JML, 403); Bänziger & Scherer 2005; Laukka, Juslin & Bresin 2005.
