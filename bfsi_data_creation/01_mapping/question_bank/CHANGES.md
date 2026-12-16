# Question bank and clause changes

Earlier versions are kept in `_archive/` (question bank) and `../policies/_archive/` (clause spec and policies.json),
named by date. Every answer hint is reused by every dialogue for that question and policy, so each change here
changes all of those dialogues. Check a hint against the clause text (and the PDF page) before changing it;
`prompt_gen/audit_hints.py` lists the hints its clause text does not support (`review/hint_audit.md`).

## 4 Dec 2026

| Where | Change | Why |
|---|---|---|
| S02-Q3 / HDFC-OS | `yes` / A1 -> `limit` / B3; hint now: room rent and all associated expenses are paid in proportion above the Schedule limit | Was marked "yes" to "I just pay the difference, right?"; the clause says no (proportionate deduction). Found in the gpt-oss dialogue review. Archive: `S02_2026-12-04a_before_Q3-HDFC-fix.json` |
| S02-Q3 / NIA-MED | `not_stated` / B4 -> `limit` / B1; hint: room rent capped at 1% of the sum insured per day up to Rs 10,000; the clause does not say whether other expenses are cut | The clause gives the room-rent cap, so "not stated" was too strong; the pilot note "no proportionate clause found" still holds for the other expenses. The clause comes from a garbled table on p5: **check against the PDF** |
| S02-Q7 / HDFC-OS | `not_stated` / B4 -> `yes` / A1; hint: room rent at actuals unless the Schedule sets a limit; no separate per-illness cap in the clause | The clause answers it ("At Actuals unless otherwise specified in the Policy Schedule"). The pilot table had "Not stated"; changed after the hint audit |
| S02-Q8 / NIVA-RA2 | hint reworded (still `yes` / A1): only if the customer opted for co-payment, an optional benefit | The hint was right, but the extracted clause text had lost the "Optional Benefit:" heading that 4.14-4.21 sit under (policy wording p12). Fixed in the clause instead: `policies/extract_spec_S02.json` now takes that heading as the first part of the co-payment section, and `policies.json` was rebuilt with `tools/extract_clauses.py`. Archive: `S02_2026-12-04b_before_hint-audit-fixes.json` |
| policies: NIVA-RA2 `sum_insured` | Clause now also quotes the section 4 preamble (p5: a Sum Insured is the maximum we will pay, shown in the Policy Schedule) and 4.2.1 (p6: we pay treatment expenses during hospitalisation) | The S02 beat "hospital stay is covered up to the sum insured" had no quoted clause behind it for ReAssure; the judge rejected that dialogue four times and sent it to `_review/`. Archive: `../policies/_archive/*_2026-12-04b_before_RA2-sum-insured.json` |
| generate_prompts.py | Each record now has its own random stream (seed + scenario + pattern + policy + plan + slot) | With one shared stream, a change to one hint reshuffled every later record (names, picks, IDs). Now only records that use the changed input change. One-off cost: all 20 IDs changed when this was introduced; the previous set is in `../_archive/2026-12-04_before_per-record-seed/` |
| source/build_data.py, S04 side beat | "renewing without a break matters" -> "renewing on time keeps the time already served; renewing does not shorten the period" | The model read the old wording as "renewing reduces the waiting period" (only prior cover does) |

Note: ReAssure 2.0 section 4.21 (room type, used for `room_rent_and_sub_limits`) sits under the same "Optional
Benefit" heading; its clause text does not show that yet.

## 4 Dec 2026 (evening): 10k set covers all 9 scenarios

| What | Change | Why |
|---|---|---|
| policies: new specs `extract_spec_S01_S05.json`, `extract_spec_S06_S10.json`, `extract_spec_S08_S11.json` | Clauses for S01 (accident definition, exclusions), S05 (claim procedure, documents and deadlines), S06 (coverage), S08 (grace period, lapse), S10 (nominee), S11 (free look and refund). Five policies added: MC-PHS (ManipalCigna ProHealth Select), REL-PA, BAJ-GPA, NIVA-SSB, ABHI-PAC (personal accident). Clause labels shortened to the printed reference (the longer description is kept as `clause_detail`). Previous policies.json: `../policies/_archive/policies_2026-12-04c_before_7_scenarios.json` | Only S02 and S04 had clause text, so the generator skipped the other scenarios |
| S08, health policies | `lapse_and_revival` = the renewal / break-in-policy clause (health wordings have no revival) | Proposed 2 Dec, **not yet confirmed** |
| S10, MC-PHS and REL-PA | Not built | REL-PA has no nomination clause; MC-PHS mentions the nominee only as payee, not how to name or change one |
| S12 | Quotes exclusions + claim documents (accident) or pre-existing disease + waiting period (health) | Was the first two sections of each policy (sum insured, room rent), which say nothing about claims |
| Beats (scenario_generation/generate_scenarios.py, FACT_PATTERNS) | S08 "policy still active in grace" -> can be renewed without a break, plus what the clause says about cover in grace; S06 "which claim to file first" -> what each policy pays; S06 "neither covers outpatient" -> a limit from the clauses; follow-ups without a question bank: answer only from the clauses, else say so | These beats stated rules the clauses do not have, or contradict |
| Scripts | S06 names both policies, both policy endings, quotes both coverage clauses (it quoted none). S10 scene gives the nominee on record. S11 scene gives the days since purchase (4 to 12, inside every free-look period). Agent gender female or male per script. Turns "Calms a little; gives the policy number ending" now give the digits | Review of the 7 new scenarios before the pilot |
| Allocation | Each pattern split evenly over scenarios, then policies | S06 (40 policy pairs) took a third of all scripts |

## 4 Dec 2026 (night): 110k set, every script unique

- `scenario_generation/generate_scenarios.py`: default 110,000 scripts to `Generated_Scenarios_110k/`. Uniqueness is now
  strict: no two scripts share plan, policy, follow-up question, sum insured, persona, customer gender, opening style,
  assistant gender, customer name and city (the random policy ending no longer counts); the generator stops with an
  error instead of writing a repeat. Previous file: `_archive/generate_scenarios_2026-12-04e_before_100k.py`.
- Earlier the same day (not logged above): inline emotion tags in every beat (north-star format), P1 follow-up answered
  only from the quoted clauses, S01 adds `claim_procedure`, S12 beat no longer invents a claim procedure, short clause
  labels, plain characters (no curly quotes or non-breaking hyphens) in dialogue text, male assistant age 30-45.
- `prompt_gen/generate_dialogues.py`: `--shard I/N`, one report per shard, scripts read per batch. New
  `prompt_gen/run_dialogues_110k.sbatch` (several nodes, 4 model copies each) and `prompt_gen/progress.py`.
  Previous file: `_archive/generate_dialogues_2026-12-04_before_shards.py`.
- S01 fix after the GPU test (4 Dec 2026, night): the P2 beat "reads an exclusion that applies to this fall" made the
  model say a plain fall at home is excluded (judge missed several). Now: one exclusion read as a condition (e.g. a
  fall under the influence of liquor or drugs, if listed), never saying this fall is excluded. S01's first answer
  quotes only the definition and exclusions; the claim procedure is quoted at the "report the injury" beat. S01
  test pass rate 181/200 -> 194/200. Other scenarios' scripts unchanged (byte-identical). Previous file:
  `_archive/generate_scenarios_2026-12-04f_before_S01-exclusion-fix.py`.
- Layout (Priti): scripts go to `scenarios_100k/10k`, `20k`, ... `110k` (one run, `--part-size 10000`, uniqueness over
  all parts); dialogues per part with `PART=10k sbatch prompt_gen/run_dialogues_100k.sbatch` -> `dialogues_100k/<part>/`
  (one node, 4 model copies); `prompt_gen/progress.py` sums all parts. Replaces `run_dialogues_110k.sbatch`.

## 5 Dec 2026: long first answers in S02 and S06

10k folder (job 24429): 9,033 passed, 317 review, 654 failed (90.3%). 448 failures were turn 5 over 60 words: S02 (232;
asked for the sum insured, the model also listed room rent, ICU and other limits) and S06 (216; one turn answers for two
policies). Agreed with Priti:
- S02 first answer: "the only figure to give is the sum insured (or the room-rent limit, for B1); no other limits".
- S06 two-policy answer: "at most about seventy words, one or two short sentences per policy"; this turn may use up to
  80 words (`max_words` in the metadata turn; `generate_dialogues.py` checks it). Prompt rule 6: "unless its beat
  allows more".
- Scripts rebuilt with the same seed: same 110,000 IDs; only S02 and S06 scripts change. 10k failures and reviews are
  redone with `--retry-failed`.
Previous files: `_archive/generate_scenarios_2026-12-05_before_long-turn-fix.py`,
`_archive/generate_dialogues_2026-12-05_before_long-turn-fix.py`.

## 5 Dec 2026 (afternoon): judge findings from the 10k folder, and two looser checks

Decided by Priti after reviewing the 10k failures: figures not in the clause and stage directions are real errors;
turns a few words long and a repeated tag are not; the judge's fact errors, missed beats and wrong follow-up answers
need fixing at the source.
- Checks (`generate_dialogues.py`): up to 5 words over a turn's limit is a warning, not a failure (`OVER_OK`). A
  planned tag written again later in the same turn is removed (`drop_repeated_tags`), with the usual
  "converted" warning; a missing or different tag still fails.
- S11 (about 90 of 1,428 to review): every free-look clause is followed by a cancellation notice period (7 or 15 days);
  the model called the 7 days the free-look period. The first answer now states both figures, read from the clause
  (`freelook_focus`), and says the notice is a different rule.
- S08-P3 and four other plans: the beat "Acknowledges that this changes things" now says to add no new fact, option or
  promise (the model invented a revival option).
- P1 follow-up answers (S05-P1 and others): "without drawing a conclusion from what the clauses leave out" (the model
  said "it does not say, so you may include the paid bills").
- Scripts rebuilt with the same seed; same 110,000 IDs.
Previous files: `_archive/generate_scenarios_2026-12-05b_before_judge-fixes.py`,
`_archive/generate_dialogues_2026-12-05b_before_tolerance.py`.

## 7 Dec 2026: turn-taking, anger, ID check, lookup, customer mistakes (scripts rebuilt)

Priti's review of the 10k dialogues: turns dragged (no backchannels or interruptions), no anger, an unrealistic ID
exchange, no lookup pause, customers not always correcting the assistant. Goal stated: realistic audio, not only policy
truthfulness; behaviours follow emotion and act in every scenario, never one scenario.
- Mapping (`source/build_data.py`, `emotions_spec.json`): new `angry` tag above frustrated (frustrated revised to cold
  irritation); P8 anger plan in all nine scenarios; P4 and some P3/P5 plans reach anger; act effects updated; the
  assistant asks for "the last four digits of {id_name}" (policy number / health card number / customer ID, per call).
  S10-P4's second mistake is now a wrong-topic answer (was a second "asks for the number again").
- Scripts (`generate_scenarios.py`): per turn, planned backchannels both ways (about one per ten words of an answer),
  cut-ins by emotion (angry 0.9 ... calm 0.2; none in the wrap-up or on the ID turn), the lookup ("Give me a minute,
  sir/ma'am" - "Sure." - 2-4 s; 1 in 8 waits longer and draws "Hello? Are you still there?"), hesitations, wrong ID
  digits (~6%) and a wrong point in the summary (25-40%) that the assistant corrects, word targets (answers 20, first
  answer 28, customer 12) with limits about 1.6x. Scene time of day now fits the place; S12 topic wording fixed.
- Dialogues (`generate_dialogues.py`, `judge.py`): marks `{bc}` `{cut}` `{pause}`, repaired where safe, split into
  utterances (`turn`, `continuation`, `backchannel`, `interjection`) with signed `pause_ms` (negative = overlap);
  per-turn word limits; per-turn ID digit check; the judge skips planned customer mistakes and cut turn endings;
  `--backend file` for dialogues written outside the model; `PER_NODE` in the sbatch for one-pair tests.
- Pilot (54 dialogues, gpt-oss-120b): 46 passed, 4 review, 4 failed. Ten hand-written reference dialogues:
  `dialogues_claude_test/` (all pass the checks).
- S06 (fixed last): the two-policy answer named the first section of the accident policy's coverage clause (the
  death benefit: NIVA-SSB 3.1, ABHI-PAC Accidental Death Cover, REL-PA section 3); it now names the hospitalisation
  section (3.2, Accidental In-patient Hospitalization Cover, section 8). 794 of 1,061 S06 scripts per part changed
  (BAJ-GPA has one clause); no other scenario changed.
Previous sets and files: `_archive/scenarios_100k_2026-12-07_before_behaviours`,
`_archive/scenarios_100k_2026-12-07c_before_cut-time-S10_fixes`,
`_archive/scenarios_100k_2026-12-07d_before_S06_section_fix`, `_archive/dialogues_100k_2026-12-05_from_old_scripts`,
`_archive/generate_scenarios_2026-12-07_before_behaviours.py`, `_archive/generate_dialogues_2026-12-07_before_behaviours.py`,
`_archive/judge_2026-12-07_before_behaviours.py`, `_archive/build_data_2026-12-07b_before_S10_C1.py`.
- Understanding check and section names (Priti, same day, after reading the hand-written dialogues):
  - The assistant no longer quizzes the customer ("Just to check, what makes something an accident under this
    policy?"). It asks "Is that clear?" / "Does that answer your question?" and the customer confirms by summing up
    ("Yes. So just to confirm, ..."). Changed in all 52 plans (`source/build_data.py`, CHECK beat and the reply).
  - The assistant names a section or clause number only right after a customer turn that is frustrated or angry or
    challenges the answer (pushes back, "is that true", "definitely"); otherwise it just says what the policy says.
    Tightened the same day: only a customer turn that pushes back, says the assistant got it wrong, or is angry counts
    (a merely frustrated or worried turn does not); the following answer or "holds to the clause" turn may then name the
    section. About 10% of calls. Plan beats "Reads the ..." now read "Explains the ..." / "Says that ...". Rule 4 and the
    assistant's description in `generate_dialogues.py` match.
  - Scene fixes: the topic is in plain words ("the nominee on the policy and how to change it", not "nominee section,
    change process"); the S10 nominee fits the caller's age (senior: spouse, son or daughter; young or relative: spouse
    or parent; 0 seniors with a parent as nominee in the 110k set); the S05 relative persona reads "a relative of the
    insured person" who "has the details of the family's policy"; the assistant is "ready to look up", not "read", the
    clauses.
  - `generate_dialogues.py`: the "more than three sentences" warning no longer counts the lookup words.
  - The 10 hand-written dialogues were changed the same way.
  Previous: `_archive/scenarios_100k_2026-12-07e_before_CHECK_wording`, `_archive/build_data_2026-12-07e_before_CHECK_wording.py`,
  `_archive/generate_scenarios_2026-12-07f_before_section_naming.py`, `_archive/generate_dialogues_2026-12-07f_before_section_naming.py`,
  `_archive/_claude_written_2026-12-07_before_CHECK_fix`, `_archive/_claude_written_2026-12-07_before_section_fix`,
  `_archive/scenarios_100k_2026-12-07g_before_cite_tightening`, `_archive/scenarios_100k_2026-12-07h_before_topic_nominee`,
  `_archive/generate_scenarios_2026-12-07g_before_cite_tightening.py`, `_archive/generate_scenarios_2026-12-07h_before_topic_nominee.py`.

## 7 Dec 2026: Claude route for the dialogues (prepared, not run)

Priti preferred the ten hand-written dialogues to the gpt-oss output; Claude API use is not approved yet. Added
`prompt_gen/claude_batch.py` (export -> run -> import, Message Batches API) and `prompt_gen/examples/` (the ten
hand-written dialogues, used as style examples). `generate_dialogues.py` is unchanged apart from the sentence-count fix;
the Claude answers go through it with `--backend file`. README_run.md section "Alternative: dialogues from Claude".
Previous README: `_archive/README_run_2026-12-07b_before_claude_route.md`.

## 7 Dec 2026 (late): emotion paths back to the transition dashboard; fewer backchannels
Priti: too much backchanneling, and anger dropped to calm in the next turn; "follow the emotion transition dashboard".
- `source/build_data.py` PATHS restored to `BFSI Dialogue Mapping_narrowed.html`. Earlier that day, adding "angry" had
  raised P3/P4/P5 one level (relieved -> angry after one fact, angry openings in S11/S12-P5). Now "angry" is used only in P8.
  Where a dashboard plan broke the dashboard's own act table, the act table wins: A7 (apology alone) holds, so P4 stays
  frustrated until the correct answer (dashboard plan had frustrated -> neutral on the apology). P5 holds the lower step
  for one more turn before settling. P8 ends disappointed.
- `check_paths()` in build_data.py fails the build if any change breaks the rules: hold acts keep the emotion; helpful
  acts lower by at most one step (A2: two); B and C acts raise by at most one step (plus the dashboard's own
  neutral/relieved -> anxious). Steps: neutral zone 0; worried, confused, disappointed, frustrated 1; anxious, angry 2.
- Backchannels (mapping doc, conversation behaviour): the customer only during agent answers of 25+ target words, once or
  twice (was every answer, ~one per ten words: 7.9 per dialogue, now about 1.6); the assistant only in S05, S06 and S11
  while the customer explains the problem (now about 0.2 per dialogue).
- Audit: `_scratch_emotion_audit.py <scenarios dir>`.

## 7 Dec 2026 (later): emotion-led interruptions; dashboard and doc updated
Priti: "keep it emotion led and update the dashboard/doc too".
- `generate_scenarios.py`: the customer cuts in where the pattern plans it (P3, P4, P8) and at most once more, only when
  angry (90%) or frustrated (75%); calm sentence-finishing (was 20%) and worried/confused/disappointed extras are off.
  Cut-ins per dialogue 0.89 -> about 0.5 (P1/P2/P5/P7 none, P3/P4 one, P8 two).
- Dashboard: `source/build_data.py` now renders `source/BFSI Dialogue Mapping.html` from `standalone_template.html`
  (new Turn-taking tab, act table fixed: A7 holds, C2 gives confused, angry only from frustrated; 3 new decisions);
  copied over `../BFSI Dialogue Mapping_narrowed.html` (original in `_archive/`).
- Doc `insurance-bot-data/rag/BFSI Speech Dialogue Mapping ... (draft).md`: progression rules 7-8, ladders with angry,
  patterns P3-P8 example paths, conversation behaviour table (original in `_archive/`).

## 7 Dec 2026 (latest): 15-word stretches; backchannel frequency by emotion
Priti: 19-28 words without a customer sound is too long ("both, milder", about 15 words); backchannels were cut too far.
- Agent targets: answers 15 (was 20), greeting 14, ID request 12, check 10, close 15; max_words = max(1.4 x target, target + 8).
- Backchannel count by the customer's emotion while listening: 15-word answers one with chance worried 0.8, confused 0.6,
  calm 0.55, frustrated 0.4, disappointed 0.25; long answers (over 20 words) worried 3, calm/confused 2, frustrated/
  disappointed 1; the 55-word two-policy answer 3; angry none. About 3.9 per call (1-7).
- Checks: generate_dialogues.py errors on more than 18 agent words without a customer sound (MAX_STRETCH); the split
  pipeline sends a turn back over 16. Dashboard and doc updated.

## 8 Dec 2026: plateaus and slow descent; softer anger; backchannels after complete sentences
Priti: backchannels came mid-phrase with too many "sure, sure"; anger too loud and high; frustration dropped straight to calm.
- source/build_data.py: smooth() inserts the missing steps in every plan and check_paths() fails the build otherwise (no
  jumps; two customer turns before coming down, angry excepted; no frustrated/angry openings; heated arc anxious ->
  frustrated -> angry -> frustrated x2 -> confused -> neutral/disappointed, for P8 and S03/S11/S12-P5). Plans 15-25 turns.
- emotions_spec: angry now +2..+4 dB, rate +10..20%, range +15..20% (the old frustrated); frustrated +1..+2 dB, +5..10%.
  Softer voice tags ("angry, firm, clipped", "irritated, tense").
- Backchannels only after a complete sentence (checked: complete_thought()); repeated words only for nervous callers;
  lookup replies varied; interruption openers without repeats. gpt-oss pipeline: shorter fixed lines, same placement rule.

## 8 Dec 2026 (c): Fish Audio S3 emotion tags
- Dialogue tags are now Fish S3 named tags, one word each. One main tag per emotion (neutral and reassuring use [calm]; angry is [angry], never [furious] or [shouting]). Where the customer's emotion changes, the first turn in the new emotion opens with a bridge tag (e.g. angry to frustrated [upset]; frustrated to disappointed [resigned]; worried to relieved [hopeful]); later turns keep the main tag. Code: `generate_scenarios.py` TAG_WORDS, BRIDGE, FISH_TAGS.
- Bridge acoustic rows (upset, doubtful/uncertain, resigned, hopeful, relaxed, surprised) added to emotions_spec from the survey `question_bank/bridge_emotions_survey_2026-12-08.md`; most values interpolated, labelled as such.
- Dashboard: new "TTS tags" tab (process reusable for another TTS, main tags, bridge per emotion change with 110k counts). Mapping doc: new section "TTS emotion tags (Fish Audio S3)".
- 110k rebuilt (old set in `_archive/scenarios_100k_2026-12-08c_before_fish_tags`): 110,000 unique, 0 tags outside the Fish set, 0 time/place clashes, 0 cuts before digits.
- Hand-written 10 retagged (old in `_archive/dialogues_claude_test_2026-12-08c_before_fish_tags`), 10/10 pass; spoken emotion names removed in S04, S11, S12. gpt-oss 10 rerun (old in `_archive/dialogues_gptoss_split10_2026-12-08c_before_fish_tags`).
- Later 8 Dec: gpt-oss echoed the one-word tags in its words ("I'm upset", "I understand your frustration"). New check `named_feelings()` in generate_dialogues.py (error) and split_turns.py (retry), prompt says never name a feeling. Hand-written: three more lines reworded. gpt-oss rerun (job 24977): 9 pass, 1 for review (S06 fact), 0 feeling names. Old run in `_archive/dialogues_gptoss_split10_2026-12-08d_feeling_names_spoken`.
- Agent backchannel tag "calm, attentive" (S05, S06, S11) replaced by [calm] in the generator and in the 33 metadata files of the 110k (originals in `_archive/metadata_2026-12-08d_before_attentive_fix`); 0 backchannel tags outside the Fish set.
- Later 8 Dec: disappointed deepened to measured resignation (Laukka 2011): -2 to -2.5 st, range -20 to -25%, -3 to -4 dB, rate -20 to -25%. Backchannel timing: the speaker now resumes 150-300 ms after the backchannel ends (was -80 to +100 ms, i.e. talking over it). [surprised] dropped as a bridge (highest pitch, heard as happy; Pell 2009); its five changes open with [uncertain] (Priti's choice). 110k rebuilt (previous sets in `_archive/scenarios_100k_2026-12-08d_*` and `_2026-12-08e_*`), both 10-dialogue sets regenerated. Old trial folders (run1, run2, pilots) moved to `_archive/old_trials_2026-12-04_to_07/`; README.md added.
- Later 8 Dec (Priti): moves into relief open with Fish [sighing] and a written exhale "Haah," then [relieved] ([hopeful] dropped: no acoustic study); relief may sit marginally above neutral but is never surprise-like. Backchannels never overlap speech: only in the gap after a complete phrase, starting exactly where it ends (0 ms), and the speaker waits for it to end (150-300 ms); no repeated forms ("okay, okay" removed); no "Okay" from the customer during the lookup silence; the 15-word stretch rule is retired. 110k rebuilt (about 3.95 backchannels per call, 0 repeated forms, 0 lookup "Okay"); hand-written 10 regenerated, 10/10 pass, 36 backchannels all at phrase ends with no overlap. No GPU runs without Priti's OK: `dialogues_gptoss_split10/` is from the previous scripts until someone reruns it.

## 8 Dec 2026 (i): escalation research applied (Priti: "Apply all")
- Heated arc (P8; heated P5 of S03, S11, S12) rebuilt from complaint_escalation_language_research_2026-12-08.md: repair question -> polite insistence ("But" + same fact) -> one controlled angry turn (fact a third time + rhetorical question) -> specific acknowledgement -> venting plateau -> second acknowledgement -> "So what can I do now?" -> what can be done -> confused -> disappointed/neutral. 23 turns (was 21). Senior request only in P8's angry turn; agent promises no process.
- Customer judgement words rejected in code (absurd, unacceptable, ridiculous, I demand, ...): generate_dialogues.heated_words, split_turns.turn_problems.
- Acoustics (frustration_vs_anger_research_2026-12-08.md): frustrated -5..-10% rate, +1..+2 st, range 0..+5%, +1..+2 dB, creaky, never tense; angry 0..+10% rate, +2.5..+4 st, range +15..+20%, +3..+4 dB, tense; upset bridge -1..+1 dB, 0..-5% rate, not tense.
- Fish cues: frustrated [irritated, controlled], angry [angry, controlled]; frustrated->angry bridge [irritated, controlled].
- No extra cut-ins on insistence, venting, practical or cooling-down turns (NO_CUT).
- Backchannels anchored to the end of the phrase: 150-350 ms (mode 200) each side, measured from voiced frames (VAD-trim at assembly); about one per 25-50 words of agent explanation, uneven.
- Backchannel clips get duration_scale 0.80-1.20 and gain_db -2..+2; a word the listener already used in the call is 0.80-1.00x and -2..0 dB (repetition_prosody_research_2026-12-08.md).
- Old 110k set: _archive/scenarios_100k_2026-12-08i_before_escalation_research. Code backups: _archive/before_2026-12-08i_escalation/.

## 8 Dec 2026 (k): frustration descent and backchannel timing (Priti)
- Frustration comes down only via anxious, then worried, each held two turns, in every pattern incl. P4 (ALLOWED frustrated = {angry, anxious}; smooth() inserts the steps; worried -> disappointed also needs the two-turn plateau). Heated calls 29 turns, P4 25, P6 23-27, S11-P3 31. Not from our research: Priti's design; loudness falls at each step, pitch rises slightly at anxious.
- Backchannels: no ms gap. pause_ms is null around a backchannel; it starts immediately after the previous phrase's offset (not at it) and the speaker goes on immediately after it. Duration/gain variation kept.
- Not rebuilt yet (Priti: wait). scenarios_100k/ is the 08j build (escalation arc, old descent via confused).
- (k, later) Backchannel rate = research rate only: expected count per agent turn = words / U(25, 50), fraction as a chance; emotion only caps (BC_LONG); the 7 Dec "a sound every ~15 words" rule retired. About 2.7 per call (S04 x100; was about 3.5).
- (k, later) Gain cap: backchannels from disappointed, worried, anxious or confused listeners never above 0 dB (first use -1..0, repeats -2..0).
- (k, later) Plan text "keeps sir" -> "keeps sir or ma'am". One heated call rebuilt as a test: one_heated_test_2026-12-08/ (v1 in _archive/one_heated_test_2026-12-08_v1).
- (k, later) Length (Priti: escalations about 20-25 turns, 35 is too long): anxious and worried are one-turn steps on the way down (passing steps). Escalations 25 turns. Non-escalation calls over 20 turns drop the CHECK/summary exchange. The ID retry (wrong digit) is used only if the call stays within 25 (escalation) or 21 (other). 400-script test: other calls 15-21 (mean 17.1) except S11-P3 at 25; escalations 25.
- (k, later) Logic check on 400 scripts (logic_check_10_2026-12-08/, checker _scratch_logic_check.py): fixed "sir" in example lines for female listeners (generate_scenarios.fix_address), waiting-period-only example lines made neutral, agent naming disappointment/confusion correctly, unanswered clarifying question in the P8 tail.
- (k, later) S11-P3 ends disappointed (23 turns). Hard-coded day figures in plan texts (free-look thirty days, grace thirty days, injury report thirty days, claim filing thirty days, nominee change fifteen days - the last in no policy) replaced by "as printed in the quoted clauses"; policies differ (free look 15 or 30, grace 15 or 30).
- (k, later) Heated test call regenerated at 25 turns: one_heated_test_2026-12-08/ (29-turn version in _archive/one_heated_test_2026-12-08_v2_29turns).

## 9 Dec 2026: varied acknowledgements (Priti: "I understand" every time sounds robotic)
- generate_scenarios.vary_ack: per call, each example acknowledgement in an agent beat is swapped for a different wording of the same meaning (ACK_WORDS: frustration, concern, worry, disappointment, confusion, understandable); no wording twice in a call, "I understand" at most once. 200-call test: 0 repeats, up to 5 acknowledgements per call.
- Checks: generate_dialogues.repeated_ack (whole-call check) and split_turns.turn_problems (per turn) reject a second "I understand" or a repeated acknowledgement phrase.
- Heated test call updated (one_heated_test_2026-12-08/; previous in _archive/one_heated_test_2026-12-08_v3_before_ack_variety).

## 9 Dec 2026 (b): gpt-oss test on node 9 fixes
- Customer cut-in beat (escalations): the examples "Thirty-six months?", "Deducted?", "You cannot say?" were copied word for word by gpt-oss into calls about other clauses (S01, S02, heated S04: the assistant said forty-eight months). Beat now: "echoes back, as a question, the exact figure or key words the assistant has just said in this call (never a figure or word the assistant did not say)". The tag example in the dialogue prompt is now "[upset] Really? [irritated, controlled] Nobody told me that when I bought it." Scripts rebuilt (09b); old set in _archive/scenarios_100k_2026-12-09b_before_echo_fix.
- Judge (prompt_gen/judge.py): words in quotes in a beat are examples, not required wording; other wording that does the same job is "followed". It had sent calls to review for not using the exact example acknowledgement, which the scripts ask to vary.
- api backend: an empty answer (gpt-oss thinking used up max_tokens) counts as a failed attempt; <think> text (Qwen3) is stripped. gpt-oss over the api needs --max-tokens 6000 (judge at medium effort thinks about 4,300 tokens).

## 9 Dec 2026 (d): fixes from the first 200 S01 dialogues of the 10k run (79% passed; P4 26 of 27 and P8 10 of 17 in review)
- P4 turn 9 (assistant corrects its mistake): now "only repeats the customer's real question back to check it, as a question; does not answer it yet". It used to say "restates the question" while the cut-in note said "answers what he just said", so gpt-oss answered at turn 9 and turn 10 no longer fitted. Turn 10: "confirms that is the question, briefly". The cut-in note now says "responds to what he just said" (all patterns).
- Assistant turn after the customer's clarifying question (smooth(), anxious -> worried step): was "Explains it once more ... adding no new fact", which never answered the question (judge: follow-up answered wrongly, 18 of 59). Now "Answers that clarifying question directly from the quoted clause: first what it means for the customer's own case ...".
- Calls over 20 turns that drop the summary exchange: the customer turn before "Is there anything else?" now ends "says it plainly, with no new question" (a question there was left unanswered).
- "I understand" note in agent beats: "was already said earlier in this call, so do not use it" or "this is the only turn in the call where "I understand" may be said" (was "do not say "I understand" again" next to an "I understand" example).
- Judge: "missed" only when a turn fails its main move; a missing listed detail is "partial". Acknowledgement wording is never a reason for partial or missed. Customer turns are judged on main move and feeling.
- 10k run stopped after 2 batches (200 saved: 162 passed, 38 review). Scripts rebuilt (09d); file names unchanged, so the run continues with --retry-failed. Previous set: _archive/scenarios_100k_2026-12-09c_before_p4_fix; a stopped part-build: _archive/scenarios_100k_2026-12-09c_partial_stopped.

## 9 Dec 2026 (f): S01 bad news must fit the caller; check wording; P8 echo (Priti: "Is that clear, ma'am" is unexpected)
- S01-P2/P8 read the liquor/drugs exclusion (in every S01 excerpt), but no scene gave the caller a reason to be affected, so the disappointment made no sense (872 of 10,005 scripts with S06 suspected too; S06's bad news is a limit that reduces any hospital bill, so it fits). Now: scene topic "a fall at home late one evening, after a family function where he/she had had a drink or two"; the first question mentions it; the bad-news beat reads that exclusion and says what it means for this fall (not paid if under the influence), never that a home fall is not an accident. The old plan text "intoxication or a pre-existing condition" is gone (pre-existing condition is not in the S01 exclusion clauses).
- Check turn: split_turns.py chose the line in code, including "Is that clear, sir/ma'am?"; now service phrasings only ("Does that answer your question?", "Does that help?", ...). Plan text likewise. The customer turn before it ("Takes in the explanation") is now a short "Okay, I see" with no question (S01-P2 calls asked a question there that the check ignored).
- P8 / heated P5 turn 6: two short parts: the assistant's own words or figure as a two-to-five word question, then the customer's own fact as a separate sentence (was one clumsy sentence). Test: 6 of 8 previously failed P8 calls pass.
- Judge (code): a "missed" beat whose note is only about acknowledgement wording becomes a warning.
- 10k run stopped (350 passed, 12 review saved). Scripts rebuilt in place (09f); previous set _archive/scenarios_100k_2026-12-09d_before_s01_scene_fix; the separate P8 build _archive/scenarios_100k_2026-12-09e_p8fix_separate.

## 9 Dec 2026 (g): logic as its own step (Priti: planned mistakes must make sense; the assistant "corrected" a right summary)
- Planned summary mistake made concrete at generation time (split_turns.planned_beat): code takes the last policy figure the assistant actually said (not a figure the customer gave about themselves), picks a plausible slip (thirty -> forty-five days, seven -> ten days, forty-eight -> thirty-six months, five lakh -> ten lakh), and tells the customer to say exactly that; the correction turn gets the exact fix ("it is thirty days, not forty-five"). Turn checks require the wrong figure in the summary and the right one in the correction. If the assistant said no figure, the planned mistake is dropped: plain summary, plain confirmation, no "my mistake".
- Judge: new "illogical" list (turns that do not follow from what was actually said: correcting something right, reacting to news never given, ignoring a question, ...); each is an error. Planned mistakes are excused, the turns around them are not.
- Split mode: "sorry" tacked on after another phrase, or a second unplanned "sorry", fails the turn; the assistant's "sir"/"ma'am" to the customer is checked against the customer's gender.
- Planned summary mistake rate 25% for every customer (was 40% for unsure customers): 18% of 10k scripts (was 26%). Scripts rebuilt (09g); previous set _archive/scenarios_100k_2026-12-09f_before_summary_rate.
- Test on node 9 (19 calls): 16 passed; every planned mistake was a real figure slip with a matching correction; the judge sent back one call that corrected a right summary.
- S01 dialogues to redo (P2, P8, and calls with a planned summary mistake) moved to _archive/dialogues_10k_2026-12-09_superseded_by_logic_fix (167 passed, 18 review).
