# Dialogue realism checklist: synthetic Indian-English two-person conversations

*For the LLM checker and the generator prompts of the duplex text pipeline. 27 Dec 2026.*

## 0. How to read this

- Each rule has a **tag**:
  - **[S]**: well sourced. A paper or a corpus study backs it directly.
  - **[S~]**: partly sourced. The general phenomenon is documented, but the India-specific detail is not.
  - **[P]**: practitioner judgement. It comes from Indian call-centre training material, native-speaker intuition, or what we heard in our own renders. Have a native speaker confirm these before you make them hard filters.
- **Detect** says how to catch the problem:
  - **Regex/stat**: a cheap deterministic check. Run these first.
  - **Judge**: a question for the LLM judge. Make it a yes/no with a quoted line as evidence, not a 1–5 score. LLM judges are poor at Likert scoring of naturalness and coherence, and they overrate interaction quality (Zhang et al. 2023; Zhou et al. 2026). Asking "quote the line that breaks rule X, or say NONE" is far more reliable.
- Rules are written per conversation type where it matters:
  - **CC**: customer care, banks, telecom, e-commerce.
  - **HL**: helpline, doctor or officer calls.
  - **EV**: everyday chat between friends, family or neighbours.

## 1. What the research says goes wrong in LLM dialogue

1. **Too cooperative, too polite, too complete.** CMU's 2026 Sim2Real study compared 31 LLM user simulators with 451 real users on τ-bench.
   - About 49% of GPT-4o's user turns had politeness markers, against about 15% of human turns.
   - Simulators front-load identifiers (names, order numbers) in early turns, where real users give details piecemeal when asked.
   - Simulators rarely show frustration after an agent error; they "quietly pivot."
   - LLM judges overrated these conversations.

   This is the root of our "caller says everything in turn 1" and "caller already knows the cause" failures.
2. **Too few grounding acts.** LLMs produce far fewer acknowledgements, clarification requests and follow-ups than humans (Shaikh et al., NAACL 2024). SFT doesn't fix this, and preference tuning makes it worse. A follow-up study found LLMs about 3× less likely than humans to ask for clarification and 16× less likely to make follow-up requests (Shaikh et al. 2025).
3. **Verbose, written register.** Several studies independently find long, fully grammatical, complete-sentence turns that drift to the model's written style.
   - The "Is this the real life?" study (Zhou et al. 2024) found verbosity hurt naturalness, and asking for brevity in the prompt didn't fully fix it.
   - The child–adult simulation study (2026) found the same drift toward written style.
   - "Real or Robotic?" (Ivey et al. 2024) found simulated turns longer and more polite, with fewer typos. It also found simulators almost never end a conversation: they continued 87–99% of the time.
4. **Contact-centre specifics.** A diagnostic framework for synthetic contact-centre calls (2025) found that no generation method matched real calls on:
   - turn-level sentiment;
   - language complexity;
   - emphasis;
   - question type;
   - the shape of the solution.

   Disfluency and ASR-style noise were the hardest to reproduce by prompting alone.
5. **Phone-call structure (conversation analysis).** Calls open in four sequences (Schegloff 1968, 1979, 1986):
   - summons–answer;
   - identification–recognition;
   - greetings;
   - "how are you" exchanges before the reason for the call.

   Closings are negotiated: a pre-closing ("okay then…") opens the chance for more talk before the final goodbyes (Schegloff & Sacks 1973), and closings are often longer than openings. Real talk also has repair: self-corrections, "sorry?", re-asks. It has preference organisation too: a refusal or "no" comes with delay, hedges and a reason, while a "yes" comes fast and plain. LLM dialogue typically skips the recognition work, makes refusals as fluent as acceptances, and closes in one turn.
6. **Judging.** LLM judges are good at coherence and relevance and weak at specificity, diversity and spotting incoherence (Zhang et al. 2023; Mendonça et al. 2024). The standard dimensions are:
   - understandability;
   - naturalness;
   - coherence;
   - engagingness;
   - groundedness.

   Our checker should keep those, but implement them as targeted, evidence-quoting checks (the table below). Pure LLM scoring also misses distributional problems: the same opening in 30% of rows, or every caller being polite. Catch those with corpus-level statistics, not per-row judging.

## 2. Indian conventions: what is known and what is judgement

- **Address forms.** British vs Indian English address-form studies (Larina & Suryanarayan 2013; Larina et al. 2019) show that Indian speakers address unfamiliar people with titles, honorifics and kinship terms ("madam", "sir", "aunty-ji", "bhaiya"). British speakers in the same situations use no address term or a first name. Kinship terms extend to non-kin by age: a neighbour's mother is "aunty", a shop owner or driver is "bhaiya", an older female peer is "didi". `-ji` attaches to names, titles and kin terms for respect ("Sharma-ji", "uncle-ji", "haan ji").
  - **[P]** In English-medium customer care, callers say "sir"/"ma'am"/"madam" to the agent, or nothing. Agents say "sir"/"ma'am" heavily, often every second turn. "Arre" and "yaar" are intimate or self-directed interjections. A caller would never greet an unknown agent with "Arre, hi Megha". "Arre" can slip out as frustration aimed at the situation ("arre, it's showing failed again"), but not as an address to the agent. Using the agent's first name back is uncommon in Indian calls, though it happens with a younger agent or a repeat call.
- **Discourse particles.** "yaar" is a solidarity marker between peers (Lange 2009, ICE-India spoken data). "na" is a tag or softener, and in Indian online English it is preferred over "yaar" ("you'll send it, na?"). Hindi "hã/haan" on the phone has several functions, only one of which is agreement. Others include "I'm listening", "go on" and starting a new topic (Bali et al., Interspeech 2009). So "haan", "haan ji", "achha", "hmm", "okay" and "ji" as backchannels are realistic. Their density should vary by speaker and relationship **[S~]**.
- **Call-centre script norms** (Indian BPO training material; Mirchandani 2012 on how scripted Indian call work is) **[S~/P]**:
  - Open with "Thank you for calling X, this is/my name is Y, how may I help/assist you?". On domestic Indian lines a common variant is "Good morning sir/ma'am, welcome to X, I am Y speaking, how may I help you?"
  - Explain before verifying: "for security purposes", "may I know your registered mobile number". Agents say "may I know…" much more often than "can I have…".
  - Ask before a hold, give a time and a reason: "May I place your call on hold for two minutes while I check?". The domestic, older variant is "Please be on hold". Return with "Thank you for being on hold / for your patience".
  - Apologise once, specifically: "Sorry for the inconvenience caused".
  - Warm transfer with a reference or "complaint/ticket/SR number".
  - Close with "Is there anything else I can help you with?" → "Thank you for calling X, have a nice day". Many lines also ask for a feedback rating, via a "you will get an SMS/IVR" line.
  - "Kindly" is standard in Indian service talk ("kindly share", "kindly hold"). It sounds normal coming from an Indian agent, so don't filter it out. Just don't use it in every turn.
- **Code-switching.** English-medium calls in metro customer care are mostly English with occasional Hindi or regional fillers ("haan", "achha", "theek hai", "bas", "matlab"). Friends and family switch much more, and the switching depends on region and city. Hinglish suits the north and west. In Chennai, Hyderabad or Bengaluru, speakers use Tamil/Telugu/Kannada particles ("seri", "aama", "enna", "ra/da" between friends) or plain English, not Hindi **[S~]** (Thomas 2021; Klingler 2017; Arora). Honorific `-ji` is mainly northern. In the south, "sir/madam" plus "-garu/-avare/-anna" are the regional equivalents **[P]**.
- **Numbers.**
  - Indians use lakh and crore for rupee amounts ("one-and-a-half lakh", "2.5 crore", "lakhs of rupees") (Wikipedia: Indian numbering system).
  - Phone numbers are read digit by digit, usually in groups ("nine eight four five, double two…"), with "double" and "triple" for repeats **[S~]**.
  - Rupees are said as "rupees five hundred" in formal or agent speech and "five hundred rupees" or "five hundred" in casual speech. "Rs." is never voiced as letters.
  - Amounts often get approximated ("around two thousand something").
  - Dates are said as "fifth of March", "5th March" or "the 5th" **[P]**.
  - Times use "half past", "quarter to", or "three-thirty", plus "in the evening/night" **[P]**.
- **Turn-taking.** Indian conversation, especially among family and friends, has frequent cooperative overlap and simultaneous backchannels. Speakers repeat what the other said as confirmation ("Tuesday?" "Tuesday, haan"). Agents in customer care rarely overlap the caller, while callers interrupt agents freely **[P]**. We found no rigorous Indian overlap study, so treat the rates as tunable.

## 3. Checklist

| # | Group | Rule | Why | Detect | Tag |
|---|---|---|---|---|---|
| K1 | Knowledge | No speaker uses a name, number, address, order ID or other detail before it has been said in the dialogue. Exceptions: **outbound** calls; the agent confirming a CRM match after the number is given ("am I speaking with Mr. Rao?"); EV speakers who already know each other. | The most common "fake" tell. LLMs front-load and leak identifiers | Judge: "For each proper name or ID, quote the first line it appears in and say whether the speaker could know it yet." Regex pre-pass: names from the scenario card appearing in the other speaker's lines before the owner says them | S (Zhou 2026) |
| K2 | Knowledge | A caller doesn't know the hidden cause the scenario assigns (e.g. "the code expired a few minutes ago"). They describe symptoms; the agent discovers the cause | Real callers report what they saw, not the root cause. Generators leak the scenario card into the caller's mouth | Judge with the scenario card: "Does the caller state anything only the system or agent could know?" | P |
| K3 | Knowledge | No meta-text: scenario card fragments ("Cause:", "ause: She tried…"), stage directions describing emotions, speaker tags fused with emotion ("Deepthifrustrated:") | Pipeline and formatting bugs that make it into the training text | Regex: `^\w+(frustrated\|calm\|curious\|neutral\|worried\|warm):`, `^(Cause\|Scenario\|Goal):`, lines with no speaker | S (our data) |
| K4 | Knowledge | The premise is coherent and the request makes sense for this kind of call (no "neighbour's singles player broke his wrist, how do I get a doubles partner?" put to a helpline) | Incoherent premises are an instant tell | Judge: "Would a real person call this kind of number for this reason? Is the stated problem internally consistent?" | P |
| K5 | Knowledge | Facts are plausible for India: real-looking processes (OTP, UPI, KYC, registered mobile number, IFSC, PNR), realistic timelines (refund "5–7 working days"), no invented regulations | The fact-check axis. Errors here teach the model false world knowledge | Judge with a domain fact sheet; flag any policy number, law or fee and ask "is this plausible and not presented as specific fact?" | P |
| K6 | Knowledge | Each speaker's facts stay consistent: amounts, dates, names and counts don't change silently mid-call (2 tickets stays 2) | LLMs drift on numbers over long contexts | Stat: extract numbers per entity and check consistency; Judge for paraphrased ones | S~ |
| K7 | Knowledge | A phone call has no visual deixis ("see?", "look at this", "as you can see") unless screen-share or WhatsApp is set up in the dialogue | Callers can't see each other | Regex `\b(see\?\|look at this\|as you can see\|this one here)\b` + Judge | P |
| K8 | Knowledge | Agent actions take time and leave traces: checking means a hold or a filler ("one sec… haan, I can see…"), not instant omniscience | Real systems lag; instant answers sound scripted | Judge: "Does the agent produce account specifics with no checking step?" | P |
| K9 | Knowledge | Not every problem gets solved. Across the corpus, a share of calls end with escalation, a ticket number, "call back after 24 hours" or an unresolved refusal | LLMs resolve everything tidily; real contact-centre solution distributions differ | Stat: outcome label distribution vs target (e.g. ≥25% unresolved, escalated or partial) | S (contact-centre diagnostics 2025) |
| R1 | Roles | The agent stays in role: no personal opinions, no off-policy promises ("I'll personally refund you"), no handing over control of the call | Role drift is a known LLM failure | Judge per agent turn | S~ |
| R2 | Roles | The caller/customer doesn't talk like an agent: no "I understand your concern", no summarising the call, no steering it | Both sides sound like the same polite model | Judge: "Which speaker sounds more like customer service? Quote." Stat: stock-phrase hits per role | S (Zhou 2026) |
| R3 | Roles | Distinct voices: the two speakers differ in turn length, formality and particle use. Persona traits (age, region, mood) show and stay consistent | Stylistic uniformity is documented | Stat: per-speaker mean turn length ratio, type-token ratio and particle sets; Judge for persona consistency | S |
| R4 | Roles | Register fits the relationship. An agent never says "yaar/bro/dude". Friends don't say "kindly", "may I know" or "I apologise for the inconvenience" | Register mismatch | Regex lists per role × relation | P |
| R5 | Roles | Asymmetric politeness in CC: the agent is formal; the caller is less formal and can be curt, impatient or blunt. Caller politeness markers in ≤ ~20–30% of turns | Humans ~15% vs LLM ~49% politeness markers | Stat: politeness lexicon rate on caller turns | S (Zhou 2026) |
| R6 | Roles | Doctor/officer calls: the professional asks targeted questions (symptoms, duration, medicines; Aadhaar or FIR number), gives bounded advice, and refers onward ("come to OPD", "visit the station") rather than diagnosing everything on the phone | Over-competent professionals | Judge with a domain card | P |
| R7 | Roles | An outbound call (agent calls customer) opens differently: the agent asks for the person by name, the customer may be wary ("who is this? from where?"), and there's a time-check ("is this a good time?") | Different opening sequence | Judge conditional on the call direction label | S~ (Schegloff) |
| I1 | Indian | Callers address agents with "sir/ma'am/madam" or nothing; never "arre", "yaar", "bhai", "boss" or a nickname | Address-form norms for strangers | Regex on the caller's first 3 turns: `\b(arre\|yaar\|bhai\|boss\|dude)\b` → fail in CC/HL | S~ (Larina) + P |
| I2 | Indian | "Arre" appears only as a self-directed or frustration interjection, or between intimates (EV). Never as a greeting or vocative to a stranger | Requested by the user; matches native intuition | Judge: "Is 'arre' addressed to a stranger as a greeting?" | P |
| I3 | Indian | Agents use "sir/ma'am" often but not in every turn (target roughly 30–60% of agent turns), with the gender matched to the caller once known. "Madam" is more common than "ma'am" on domestic lines | Over-regular usage sounds robotic; zero usage sounds non-Indian | Stat: rate per agent; gender match check | P |
| I4 | Indian | Kinship terms follow age and relationship: aunty/uncle for a friend's or neighbour's parents and older neighbours; bhaiya/didi for slightly older peers, a sibling's friends or service people; beta from elders to the young. Never "uncle" to an agent | Documented address system | Judge with relation and age labels | S~ (Larina; Wikipedia honorifics) |
| I5 | Indian | "-ji" is used with names, titles and kin terms ("Sharma-ji", "aunty-ji", "haan ji") mostly in north/west personas, not as a universal suffix | Regional honorific | Stat: "-ji" by persona region | S~ |
| I6 | Indian | Friends and family use names, short forms and nicknames ("Rahul" → "Rahu", "Pinky", "Bunty", "da/ra/re" by region), teasing and mild insults; they don't say each other's full names | LLM friends are too polite | Judge: "Does it sound like the two people know each other?"; regex for full-name vocatives in EV | P |
| I7 | Indian | Code-switching matches region × relationship. CC lines are mostly English with sparse Hindi fillers. EV in the north and west can be heavy Hinglish. South Indian personas use local particles (seri, aama, enna, macha) or English, not Hindi "yaar/arre" by default | Region-wrong switching is a tell | Stat: per-row Hindi-token rate vs persona region; Judge | S~ (Thomas 2021; Klingler 2017) |
| I8 | Indian | Code-switched words are the ones people actually switch: fillers, discourse markers, kinship terms, food, family, emotion ("tension mat lo", "bas", "chalo", "matlab", "theek hai"). Not random content words | Random insertion sounds machine-made | Judge with an allowed/typical list | S~ |
| I9 | Indian | Indian-English service phrasing is allowed and expected from agents ("kindly", "may I know", "please be on hold", "inconvenience caused", "do one thing", "I will revert/get back"), each used ≤2× per call | Authentic register; overuse sounds scripted | Stat: count per phrase per call | P (BPO training) |
| I10 | Indian | Domain nouns are Indian: OTP, UPI ID, registered mobile number, Aadhaar (masked), PAN, IFSC, PNR, pin code, society/colony, landmark ("near the Hanuman temple") | American defaults (SSN, ZIP, "zip code", "state ID") sound wrong | Regex blocklist: `\b(zip code\|SSN\|social security\|apartment number\|cell phone)\b` | P |
| I11 | Indian | Addresses are given with a landmark and a locality, not a street-number-first Western format ("flat 302, Sai Krupa apartments, near D-Mart, Kothrud") | India addresses by landmark | Judge | P |
| I12 | Indian | Names, festivals, foods and places are consistent with the persona's region (a Bengali family isn't eating Onam sadya by default) | Region-inconsistent details | Judge with persona region | P |
| S1 | Spoken | Turn lengths vary: many short turns (1–5 words), occasional long turns. Median caller turn ≤ ~12 words; no run of 5+ turns of similar length | LLM verbosity is well documented | Stat: per-row turn-length distribution and CV; compare to a real-call reference | S (Ivey 2024; Zhou 2024) |
| S2 | Spoken | Natural disfluency: "um/uh/matlab/like", restarts ("I— I tried"), repetitions, trailing off. Rate varies by speaker, not one per turn | Disfluency is the hardest property to match | Stat: disfluency rate per speaker; flag both too-low and uniform rates | S (contact-centre diagnostics 2025) |
| S3 | Spoken | Ellipsis and fragments: "Two tickets." "Since when?" "Yesterday only." Not every turn is a full sentence | Spoken vs written register | Stat: % verbless turns; Judge | S |
| S4 | Spoken | Not every turn ends in a question. Agent questions are interleaved with statements, actions and acknowledgements. A caller turn ending in "?" more than ~40% of the time is suspicious | LLM "keep the conversation going" habit | Stat: question-final rate per speaker | P |
| S5 | Spoken | Grounding acts are present: acknowledgements ("okay", "achha", "got it"), confirmations by repetition ("nine-eight-four-five?" "haan"), clarification requests ("sorry, which date?") at human-like rates | LLMs under-ground (3–16× fewer) | Stat: grounding-act tagger (lexicon + Judge); target ≥1 clarification request per ~10 turns in CC | S (Shaikh 2024, 2025) |
| S6 | Spoken | Backchannels ("hmm", "haan", "achha", "ji", "right") appear mostly during the other speaker's long turns and pauses, and vary per speaker. The same token doesn't repeat at fixed intervals | Fixed patterns are audible in TTS | Stat: backchannel token entropy and spacing | P (our listening tests) |
| S7 | Spoken | No written-only forms: no bullet lists, parentheses read aloud, "e.g.", "i.e.", "etc." spoken as text, semicolons, or emoji | TTS reads them literally | Regex | S~ |
| S8 | Spoken | Stock empathy phrases are rare and varied. "I completely understand your frustration", "I'm so sorry to hear that" and "Rest assured" appear at most once per call, and in <~20% of calls across the corpus | Template empathy; training material says apologise once | Stat: phrase frequency across the corpus | S~ (TalkDrill; Exotel) |
| S9 | Spoken | No sycophancy or over-thanking: no "Great question!", and not thanking each other every turn. The caller can be curt; "thank you" ≤2× per speaker per call | Over-politeness | Stat: thank/sorry rate | S (Zhou 2026) |
| S10 | Spoken | No info dumps: a speaker gives at most ~2 new facts per turn, unless they're reading out a number or address on request | Front-loading | Judge: "Does any turn give more than two new facts unprompted?" | S (Zhou 2026) |
| S11 | Spoken | Lexical variety across the corpus: no 4-gram (other than a mandated brand greeting) in more than ~5% of rows | Repetitive template phrasing | Stat: corpus n-gram frequency | P |
| S12 | Spoken | Local Indian-English grammar appears occasionally where the persona fits ("I'm having two tickets", "yesterday itself", "he only told me", "what is your good name" for older speakers). Not stereotyped, not in every line | Authenticity without caricature | Judge: "Is the Indianness caricatured?" | S~ (ICE-India features) |
| O1 | Structure | CC opening follows the real sequence: the agent answers with company + name + offer of help. The caller states the problem, often before giving their name. The agent asks for the name or registered number once the problem is known | Indian BPO script shape and CA opening sequences | Judge: the opening matches the allowed templates; the name request isn't oddly late (after the problem is solved) or repeated | S~ (Schegloff; BPO material) |
| O2 | Structure | Verification comes before account specifics. The agent explains why ("for verification") and asks for partial data (last 4 digits, DOB, registered number), never the full card number, CVV or OTP | Realistic, and safety-correct (real agents never ask for OTP/CVV) | Regex for "OTP\|CVV\|PIN" requested by the agent → fail | P (BPO; RBI fraud advisories) |
| O3 | Structure | EV phone openings include recognition work: "Hello?" "Haan, bol." / "Hi aunty, Riya bol rahi hoon". Known callers skip self-ID; recognition by voice is often taken for granted or checked ("who's this?") | CA identification–recognition | Judge conditional on relationship | S (Schegloff 1979) |
| O4 | Structure | A HowAreYou or small talk exchange appears in EV calls (and sometimes with older callers in HL), but rarely in CC | Sequence norms by call type | Stat by type | S~ |
| O5 | Structure | Holds are realistic: permission or announcement, reason, a duration, actual elapsed time (filler or "[hold]"), a return line, and a periodic check-in on long holds. The caller's reply to a hold varies ("okay", "haan", silence, "how long?") and isn't always "Um, okay." | Our renders repeated "Um, okay." | Stat: diversity of post-hold caller responses across the corpus | P (BPO) + our data |
| O6 | Structure | Repair happens: at least some calls include a mishearing, a correction ("no no, 4-5, not 4-9"), a repeated number, or a misunderstanding cleared up | LLM dialogue lacks repair | Stat: % rows with a repair act (target ≥30% CC) | S (Shaikh; CA repair) |
| O7 | Structure | Preference organisation: refusals and bad news come with delay, hedges and a reason ("Actually sir… that offer has expired, so unfortunately…"); agreement is quick and plain | CA dispreferred-turn shape | Judge: "Is any refusal delivered bluntly or with no account?" | S |
| O8 | Structure | The topic isn't resolved instantly. The problem takes several exchanges (clarify → check → explain → option → caller reaction). The caller pushes back at least once in complaint calls | Too-fast resolution; simulators don't push back | Judge; Stat: turns between problem statement and resolution | S (Zhou 2026) |
| O9 | Structure | Closings are negotiated: pre-closing ("okay, anything else?" / "chalo then") → final thanks → bye. EV closings can drag ("okay, okay, chal, rakhti hoon… haan bye… bye"). Not a one-line "Goodbye!" | Schegloff & Sacks; simulators don't end conversations | Judge; Stat: closing turn count | S |
| O10 | Structure | CC closings include the real end matter where relevant: ticket/complaint number, timeline, "you'll get an SMS", feedback request, "Thank you for calling X". Not on every call, and not identically worded | Script realism vs repetitive closings | Stat: closing n-gram diversity | P |
| O11 | Structure | Openings and closings vary across the corpus. No single opening line in >10% of rows (except the brand greeting slot) | Repetitive openings | Stat | P |
| O12 | Structure | Escalation is realistic: supervisor or senior requested, a warm transfer or callback promised, a reference number given. The supervisor doesn't magically appear on every call | Tidy resolution | Judge | P (BPO) |
| N1 | Numbers | Rupee amounts above ₹99,999 use lakh/crore ("one point two lakh", "ek lakh twenty thousand"), never "120 thousand" or "1.2 million" | Indian numbering | Regex on spoken text: `\b(million\|billion)\b` in INR context → fail; `\d{3} thousand` above 99k | S (Wikipedia) |
| N2 | Numbers | All numbers are written as words the way they'd be spoken (TTS-ready). "Rs.", "₹", "%", "/-" and digits are normalised. "₹1,500" → "fifteen hundred rupees" or "one thousand five hundred", both common | TTS misreads symbols; the ICE-style spoken form | Regex: any digit or currency symbol in an utterance | S~ |
| N3 | Numbers | Phone, account and OTP-like numbers are read digit by digit in groups, with "double/triple" for repeats, and often confirmed back with partial repeats | Indian phone-number convention | Judge/regex on long digit sequences | S~ |
| N4 | Numbers | Dates and times sound natural ("fifth of March", "on the 5th", "day after tomorrow", "around 4 in the evening", "by Monday"), not ISO or written forms ("03/05/2026") | Written forms read aloud sound wrong | Regex for slashes and ISO dates | P |
| N5 | Numbers | Card and account numbers are masked by the agent ("ending in 4-3-2-1"). Agents never read a full number back | Real security practice | Regex length check | P |
| N6 | Numbers | Amounts and quantities are sometimes approximate in caller speech ("around two thousand", "some 3-4 days back") | Callers don't recall exact figures | Stat: hedge rate on caller numbers | P |
| E1 | Emotion | Emotion follows the events: frustration rises after a failure or refusal, eases after a solution, and doesn't flip to gratitude immediately | Sentiment trajectories don't match in synthetic data | Judge: per-turn emotion trace; flag an abrupt "Thank you so much!" right after a refusal | S (contact-centre diagnostics 2025) |
| E2 | Emotion | Frustrated callers sound frustrated: shorter turns, repetition, interruptions, mild blame ("this is the third time I'm calling"). They aren't politely articulate | Missing frustration | Judge; Stat: caller turn length drop in angry rows | S (Zhou 2026) |
| E3 | Emotion | Agents show empathy through action and a specific apology, not a stack of empathy phrases. At most one explicit empathy statement plus one apology per call | Stock empathy | Stat: empathy-lexicon count | S~ |
| E4 | Emotion | Emotion labels in metadata match the text. A "frustrated" speaker's lines show it; an "angry" speaker doesn't stay perfectly polite | Label–text mismatch | Judge with labels | P |
| E5 | Emotion | Not every call is emotional. Across the corpus most calls are neutral or businesslike, and EV includes boring, mundane chats | Over-dramatisation | Stat: label distribution | P |
| E6 | Emotion | No over-the-top cultural flavour: not every line has "arre", "yaar", "ji" or a food or festival mention. Indian markers are spread naturally | Caricature | Stat: marker density per turn ≤ threshold | P |

**Count:** 64 rules.

- **[S]:** about 22 rules.
- **[S~]:** about 20 rules.
- **[P]:** about 22 rules.

## 4. How to build the checker from this

1. **Stat/regex pass first.** Run it on every row: K3, K7, R4, R5, I1, I10, S1, S4, S7–S9, S11, N1–N5, plus corpus-level distributions (O5, O11, E5). It costs almost nothing and catches the formatting bugs and verbosity.
2. **LLM judge pass second.** Give the judge the scenario card and the dialogue. Ask one grouped prompt per category, with the instruction: "For each rule, quote the offending line or answer NONE." Use a strong open model as the judge, and a different model family from the generator, to reduce self-preference.
3. **Calibrate the judge.** Run it on 100 rows hand-labelled by a native speaker. Report per-rule precision and recall, and only make rules with ≥0.8 precision hard filters. Keep [P] rules as soft scores until a native speaker has checked them.
4. **Feed failures back to generator prompts.** Fix knowledge leaks (K1, K2) with a two-stage generation: hide the scenario's cause from the caller persona. That works better than filtering afterwards.

## 5. Gaps

- No conversation-analysis study of **Indian** call-centre openings or closings turned up. Hultgren's work covers UK and Danish centres; Mirchandani's is ethnographic. The BPO phrasing here comes from training material and native intuition.
- No quantitative study of Indian backchannel or overlap rates. Set targets from our own reference calls if any real Indian call transcripts are available.
- Region-specific particles for the south and east are from practitioner knowledge. Have a Tamil, Telugu, Kannada or Bengali speaker check them.

## 6. Sources

LLM dialogue failures and evaluation
- Zhou et al. 2026, *Mind the Sim2Real Gap in User Simulation for Agentic Tasks* (CMU): https://arxiv.org/html/2603.11245v1
- Shaikh et al. 2024, *Grounding Gaps in Language Model Generations*, NAACL: https://aclanthology.org/2024.naacl-long.348 / https://arxiv.org/abs/2311.09144
- Shaikh et al. 2025, *Navigating Rifts in Human-LLM Grounding*: https://arxiv.org/abs/2503.13975
- Zhou et al. 2024, *Is this the real life? Is this just fantasy? The Misleading Success of Simulating Social Interactions With LLMs*: https://arxiv.org/pdf/2403.05020
- Ivey et al. 2024, *Real or Robotic? Assessing Whether LLMs Accurately Simulate Qualities of Human Responses in Dialogue*: https://arxiv.org/html/2409.08330v2
- *Why Synthetic Isn't Real Yet: A Diagnostic Framework for Contact Center Dialogue Generation* (2025): https://arxiv.org/html/2508.18210v1
- *Synthetic Child-Adult Interactions Are Not Developmentally Plausible* (2026): https://arxiv.org/pdf/2610.35029
- *Simulated Customers Never Walk Away* (2026): https://arxiv.org/pdf/2606.20708
- Zhang et al. 2023, *A Comprehensive Analysis of the Effectiveness of LLMs as Automatic Dialogue Evaluators*: https://arxiv.org/pdf/2312.15407
- Mendonça et al. 2024, *On the Benchmarking of LLMs for Open-Domain Dialogue Evaluation*: https://arxiv.org/pdf/2407.03841
- *LLMs-as-Judges survey* (2024): https://arxiv.org/pdf/2412.05579
- G-Eval (Liu et al. 2023): https://arxiv.org/pdf/2303.16634.pdf
- *Audio MultiChallenge: spoken dialogue on natural human interaction* (2025): https://arxiv.org/pdf/2512.14865

Conversation analysis of phone calls
- Schegloff, *Identification and Recognition in Telephone Conversation Openings* (1979): https://conversationanalysis.org/mp-files/identification-and-recognition-in-telephone-conversation-openings.pdf
- Schegloff, *Sequencing in Conversational Openings* (1968): https://conversationanalysis.org/mp-files/opening-sequencing.pdf
- Schegloff, *The Routine as Achievement* (1986): https://conversationanalysis.org/mp-files/the-routine-as-achievement.pdf
- Schegloff & Sacks 1973, *Opening up Closings*, Semiotica 8. Discussed in the cross-cultural closings paper: https://www.cs.columbia.edu/~julia/papers/closings-spanish.pdf
- Pallotti & Varcasia 2008, phone openings across languages: https://www.immi.se/index.php/intercultural/article/download/Pallottietal-2008-2/468/2954
- Hultgren, call-centre communication style (UK/DK): https://core.ac.uk/download/46524353.pdf

Indian English, address and code-switching
- Larina & Suryanarayan 2013, *Madam or aunty ji*; Larina, Suryanarayan & Yuryeva 2019, address forms in British vs Indian English: https://libmast.utm.my/Record/doaj.art-4351e3c279aa442caaa69e9453fd6ca4
- Address forms among Indian bilinguals (Benjamins): https://benjamins.com/catalog/tar.5.06lar
- Lange 2009, *"Where's the party yaar!"*, discourse particle yaar in ICE-India: https://benjamins.com/catalog/veaw.g40.14lan
- ICAME 2023, na / neh / yaar in South Asian online English: https://reference-global.com/download/article/10.2478/icame-2023-0007.pdf
- Bali et al. 2009, Hindi discourse marker *hã* in telephone conversation, Interspeech: https://www.isca-archive.org/interspeech_2009/bali09_interspeech.pdf
- Kurchenkova et al. 2019, politeness (appeals and blessings) in Indian English: https://doaj.org/article/776383f863724b99959bd7b82c68fc90
- Thomas 2021, code-switching in Indian English talk shows: https://core.ac.uk/download/479074214.pdf
- Klingler 2017, Hindi–English code-switching in North India: https://journals.ed.ac.uk/lifespansstyles/article/download/1827/pdf_17/7347
- Arora, code-switching among Indian students (Oxford): https://ora.ox.ac.uk/objects/uuid:269d7675-4c91-4601-b926-82a600d7411c/files/m681a95279bb5143a57713abdf05c8772
- Demszky et al., *Learning to Recognize Dialect Features* (ICE-India features): https://arxiv.org/pdf/2010.12707
- Indian honorifics / -ji: https://en.wikipedia.org/wiki/Indian_honorifics
- Translating politeness Hindi–English (ji): https://arxiv.org/pdf/2112.01822

Indian call centres and numbers
- Mirchandani 2012, *Phone Clones* (Indian call-centre scripting and emotional labour). Context via: https://kar.kent.ac.uk/id/document/148531
- Calling-script ethnography (Language in Society): https://www.cambridge.org/core/product/69DDE58245738603F5860D4C5C752D64
- TalkDrill, BPO call-centre English scripts (Indian agent training): https://www.talkdrill.com/blog/scenarios/call-center/bpo-call-center-english-scripts-phrases-accent-training/
- Exotel, phrases agents should avoid: https://exotel.com/blog/agent-phrases-to-avoid-8-call-center-alternatives/
- Indian numbering system (lakh/crore): https://en.wikipedia.org/wiki/Indian_numbering_system
- Hindi/Indian phone-number reading (double digits): https://foreignnumbers.pages.dev/learn/hindi/phone-numbers
- LDC, Spoken Digits in Hindi and Indian English: https://catalog.ldc.upenn.edu/LDC2022S03
