#!/usr/bin/env python3
"""
BFSI insurance-assistant dialogue prompt generator (Indian English, speech-to-speech data).

What it does
  Builds one script per dialogue in the SpeechDialogueFactory script format (the model input; reference:
  ../inventory/broadband_outage_script.json): scene, narrative_flow (opening, initial_discussion,
  main_discussion, wrapping_up, each with dialogue_beats and topic_progression), character_behaviors
  (s1 = customer, s2 = assistant) and emotional_progression (start, middle, end).
  One dialogue beat per turn: speaker, emotion, acoustic target in words and numbers, and what happens.
  The policy clauses the assistant relies on are quoted verbatim inside the beat where it gives them.
  Per-turn TTS instructions, acoustic pass checks and B1 go to the metadata file, not to the model.
  Turn plans: 15 turns (one-twist patterns) or 17 turns (P3, P4); average about 15.

Inputs
  --mapping DIR     the mapping JSON files (scenarios, turns, plans, patterns, acts, voices,
                    numbers, emotions_spec) exported from the BFSI mapping dashboard
  --policies FILE   policies JSON (schema: policy_template.json). Without it, the script runs in
                    dry-run mode: policy text is replaced by a visible placeholder and every record
                    is marked dry_run=true. Dry-run output must not be sent for generation.
  --total N         number of scripts (default 10000)
  --mix P1=30,...   pattern mix in percent (default: the mix in patterns.json)
  --seed S          random seed (default 7); same inputs + seed give the same output

Outputs (in --out DIR, default ../Generated_Scenarios_10k)
  <scenario>/<id>.json            one dialogue script per file (model input), exactly the four keys of the reference
  metadata/<scenario>_meta.json   {"records": [...]}, one per dialogue ("file" = its script): id, plan, pattern, policy, names, clauses
                                  (excerpt, pages), follow-up question, turn plan with TTS instructions and checks
  summary.json                    counts by pattern, plan, scenario, policy, follow-up, turns per dialogue; skipped
  --question-bank   harder follow-up questions per scenario (../question_bank/<scenario>.json)
  --scenarios S02   build only these scenarios

A validator for the LLM's reply is included: python3 generate_scenarios.py --validate reply.json --record-id ID --out DIR
"""
import argparse, json, os, random, re, sys, hashlib
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "prompt_gen"))     # spoken.py is shared with the dialogue stage
from spoken import spoken_name, spoken_clause, figures, num_words

# ---------------------------------------------------------------- scenario -> policy sections
# Section keys a policy file must provide for each scenario. A policy that lacks a section is
# skipped for that scenario (logged in summary.json), except S12, which is answered as
# "not in the document" by design.
SCENARIO_SECTIONS = {
    "S01": ["accident_definition", "exclusions", "claim_procedure"],   # claim_procedure: the "how to report the injury" beat (pilot 4 Dec 2026)
    "S02": ["sum_insured", "room_rent_and_sub_limits"],
    "S03": ["maturity_benefit", "guaranteed_vs_non_guaranteed"],
    "S04": ["pre_existing_disease", "waiting_period"],
    "S05": ["claim_procedure", "claim_documents_and_deadlines"],
    "S06": ["coverage"],                      # needs two policies: one Health, one Personal accident
    "S07": ["tax_benefit"],
    "S08": ["grace_period", "lapse_and_revival"],
    "S09": ["policy_term_and_dates"],
    "S10": ["nominee"],
    "S11": ["free_look_and_refund"],
    "S12": [],                                # any excerpt; the claim guarantee is not in the document
}
S12_SECTIONS = [("exclusions", "claim_documents_and_deadlines"), ("pre_existing_disease", "waiting_period")]
# Which policy types each scenario can use (matches scenarios.json "policy" column).
SCENARIO_TYPES = {
    "S01": {"Personal accident"}, "S02": {"Health"}, "S03": {"Endowment"}, "S04": {"Health"},
    "S05": {"Personal accident"}, "S06": {"PAIR"}, "S07": {"Term", "Endowment"},
    "S08": None, "S09": {"Term"}, "S10": None, "S11": None, "S12": None,   # None = any type
}
# Scenarios where a mobile number is spoken (claim call-back, nominee change).
PHONE_SCENARIOS = {"S05", "S10"}
# Customer interrupts the agent once (conversation-behaviour table).
INTERRUPT_SCENARIOS = {"S03", "S12"}
# Agent backchannels while the customer explains a problem.
AGENT_BACKCHANNEL_SCENARIOS = {"S05", "S06", "S11"}
# Scenarios whose answers depend on the customer's sum insured.
SI_SCENARIOS = {"S02"}

# How the opening question is put. Prompt-style facets only; no facts.
OPENING_STYLES = [
    "asks directly in one sentence",
    "gives one sentence of background, then asks",
    "starts unsure how to phrase it, then asks",
    "asks, then repeats the key part in other words",
]

ACT_MEANING = {
    "GREET": "Greets the customer, names the insurance policy assistant and invites the question",
    "CLOSE": "Thanks the customer and closes the call",
    "CHECK": "Asks whether the answer is clear; the customer confirms by summing up",
    "A1": "Gives a clear answer from the policy excerpt",
    "A2": "Gives good news that is in the policy excerpt",
    "A3": "Explains the steps or next action, as written in the excerpt",
    "A4": "Asks for one needed detail, once",
    "A5": "Acknowledges the customer's concern (empathy), no new facts",
    "A6": "Restates the customer's concern to show it was understood",
    "A7": "Apologises, no new facts",
    "B1": "States a limit, exclusion or waiting period from the excerpt",
    "B2": "Says honestly that it cannot promise the outcome",
    "B3": "States a deduction or charge from the excerpt",
    "B4": "Says the document does not cover this",
    "C1": "Misunderstands the question and answers a slightly different one",
    "C2": "Asks again for a detail the customer already gave",
    "C3": "Uses a policy term without explaining it",
    "C4": "Takes a long time to look something up",
}

def load(d, name):
    with open(os.path.join(d, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- number normalisation helpers
ONES = "zero one two three four five six seven eight nine".split()

def digits_spoken(s):
    return " ".join(ONES[int(c)] for c in s if c.isdigit())

def make_mobile(rng):
    # Indian mobile numbers start 6-9. Half the numbers are forced to contain both 5 and 0,
    # since five/zero confusion is the known TTS failure we check.
    while True:
        n = str(rng.randint(6, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(9))
        if rng.random() < 0.5 or ("5" in n and "0" in n):
            return n

def mobile_forms(n):
    written = n[:5] + " " + n[5:]
    spoken = digits_spoken(n[:5]) + ", " + digits_spoken(n[5:])
    return written, spoken


# ---------------------------------------------------------------- TTS instruction per tag
def tts_instruction(e):
    parts = [f"pace: {e['pace']}", f"pitch: {e['pitch']}", f"loudness: {e['loudness']}"]
    if e.get("quality"):
        parts.append(f"voice: {e['quality']}")
    b1 = e.get("b1", "")
    if b1.startswith("Up"):
        parts.append("articulation: less precise, words may run together")
    text = f"{e['tag']} ({'; '.join(parts)})"
    if e["tag"] == "happy":
        text += ". Smiling, bright, lively voice; clearly not neutral"
    if e["tag"] == "satisfied":
        text += ". Warm, smiling, relaxed; not flat"
    return text


# ---------------------------------------------------------------- acoustic target line for the LLM prompt
# Decided 2 Dec 2026 (Priti): the turn plan shows each turn's acoustic target in words and numbers,
# as in the mapping dashboard, plus the delivery cue. Pass checks and B1 stay as metadata only.
def acoustic_line(e):
    return (f"pace {e['pace']} (rate {e['rate']}); "
            f"pitch {e['pitch']} (F0 mean {e['f0_mean']}, F0 range {e['f0_var']}); "
            f"loudness {e['loudness']} ({e['loud']}); "
            f"voice: {e['quality']}; "
            f"delivery: {e['scope']}")


# ---------------------------------------------------------------- plan text without example facts
FACT_PATTERNS = [
    # The plan descriptions carry example values from the mapping draft. They are replaced so the
    # LLM takes every policy term from the excerpt, never from the plan.
    (r"\bup to [a-z\- ]+ (lakh|crore|thousand) rupees", "up to the amount in the excerpt"),
    (r"\bof [a-z\- ]+ (lakh|crore|thousand) rupees", "as printed in the excerpt"),
    (r"\bof [a-z\- ]+ percent of [a-z ]+? per day", "as printed in the excerpt"),
    (r"\bof thirty days\b", "as printed in the excerpt"),
    (r"how to report the injury within thirty days", "how to report the injury within the deadline in the excerpt"),
    (r": sudden, external, violent and visible means", " as printed in the excerpt"),
    # S01-P2 (GPU test 4 Dec 2026): "an exclusion that applies to this fall" made the model say a plain fall at home is
    # excluded; no quoted exclusion says that. Back to the plan's sense: falls *caused by* something listed are not paid.
    (r"Reads the exclusion: falls caused by intoxication or a pre-existing condition are not covered",
     "Reads, as a condition, one exclusion from the quoted clauses under which a fall would not be paid (for example a "
     "fall while under the influence of liquor or drugs, if that clause lists it); never says this customer's fall is "
     "excluded or is not an accident"),
    (r"; only the sum assured plus declared bonuses", "; reads what the excerpt does guarantee"),
    (r": pre-existing diabetes is covered only after thirty-six months",
     ": pre-existing diabetes is covered only after the waiting period in the excerpt"),
    (r"Lists the steps: inform within seven days, claim form, hospital records, fir if needed",
     "Lists the steps, deadlines and documents given in the excerpt"),
    (r"Reads that the claim must be filed within thirty days and the fir is mandatory for road accidents",
     "Reads the claim deadline and any mandatory document from the excerpt"),
    (r"Confirms the health policy covers the bill and the accident policy adds a daily cash benefit",
     "Says which of the two policies covers this hospital bill and what the accident policy pays, per the excerpts"),
    (r"Reads that neither policy covers outpatient bills", "Reads a cost that neither policy covers, per the excerpts"),
    (r"Reads that after the grace period revival needs a health declaration",
     "Reads what happens if the premium is not paid within the grace period, per the excerpt"),
    # S08: most wordings give no cover during the grace period, so "still active" would contradict them.
    (r"Confirms the policy is still active within the grace period",
     "Confirms the policy can still be renewed without a break if the premium is paid within the grace period, and "
     "says what the excerpt says about cover during the grace period"),
    # S06: no clause says which claim to file first.
    (r"explains which claim to file first", "explains, from the excerpts, what each policy pays towards this bill"),
    (r"Reads a cost that neither policy covers, per the excerpts",
     "Reads a limit or condition from the excerpts that reduces what is paid for this bill"),
    # S10: the nominee comes from the record given in the scene, not from the clause.
    (r"Reads the nominee name", "Reads the nominee on record, as given in the scene"),
    # S12: the claim terms are whatever sections are quoted.
    (r"Reads the claim terms and exclusions", "Reads the conditions and exclusions in the quoted clauses"),
    # S12: health wordings quoted for S12 give no claim procedure or contact details (pilot 4 Dec 2026: invented).
    (r"Explains what the policy requires for a claim and how to contact the insurer",
     "Explains that a claim is decided on the policy's terms, such as the conditions just read, and suggests contacting "
     "the insurer when a claim arises; gives no procedure, document list or contact detail, since the quoted clauses do not"),
    # Scenarios without a question bank: the follow-up is answered only if the clauses answer it.
    (r"Answers the follow-up from the excerpt",
     "Answers the follow-up only from what the quoted clauses say; if they do not say, says so plainly, without guessing "
     "and without drawing a conclusion from what the clauses leave out, "
     "and suggests the customer checks with the insurer"),
    # 10k run (5 Dec 2026): with nothing to say, the model added a revival option no clause gives (S08-P3).
    (r"^Acknowledges that this changes things$",
     "Acknowledges that this changes things, in one or two short sentences; adds no new fact, figure, option or promise "
     "(no revival, appeal, exception or way round it), only what the quoted clauses already said"),
    (r"Reads that stamp duty and medical test costs are deducted from the refund",
     "Reads the deductions from the refund listed in the excerpt"),
]

# Sections quoted at the first answer, when not all of the scenario's sections (4 Dec 2026): S01's claim procedure is
# quoted at the beat about reporting the injury, so the first answer does not bring in claim deadlines.
FIRST_ANSWER_KEYS = {"S01": ["accident_definition", "exclusions"]}
LATER_KEYS_BEAT = re.compile(r"\b(report|claim)", re.I)

# 10k run (5 Dec 2026): 232 of 1,160 S02 dialogues failed with the first answer over 60 words; asked for the sum insured,
# the model also listed room rent, ICU and other limits from the figures in the clause.
FIRST_ANSWER_FOCUS = {
    ("S02", "other"): "The only figure to give is the sum insured; no room-rent, ICU or other limits, which come up later "
                      "only if the customer asks",
    ("S02", "B1"): "The only figure to give is the room-rent limit, with its cap if the clause gives one; no ICU or other "
                   "limits",
}

# S11 (10k run, 5 Dec 2026): every free-look clause is followed by a cancellation clause with its own notice period
# (7 or 15 days); the model called the 7 days the free-look period in about 90 of 1,428 dialogues. Both figures are read
# from the clause text and the difference is spelt out.
def freelook_focus(text):
    t = re.sub(r"\s+", " ", text)
    fl = (re.search(r"free look period of (\w+)(?: \(\d+\))? ?days", t, re.I)
          or re.search(r"(\w+) ?days \(Free Look Period\)", t, re.I)
          or re.search(r"(?:allowed a|A) period of (\w+) ?days from (?:the )?date of receipt", t, re.I))
    ca = (re.search(r"(?:giving|notice of) (\w+?) ?days", t, re.I) or re.search(r"(\w+?) ?days'? (?:written )?notice", t, re.I))
    if not fl:
        return None
    w = lambda x: x.lower() if not x.isdigit() else num_words(x)
    out = f"The free-look period in this clause is {w(fl.group(1))} days from receipt of the policy document"
    if ca:
        out += (f"; the {w(ca.group(1))} days' written notice is for cancelling the policy later, a different rule, and is "
                f"never called the free-look period")
    return out

def clean_what(text):
    for pat, rep in FACT_PATTERNS:
        text = re.sub(pat, rep, text)
    return text


# ---------------------------------------------------------------- policies
def load_policies(path):
    with open(path, encoding="utf-8") as f:
        P = json.load(f)
    pols = P["policies"] if isinstance(P, dict) else P
    for p in pols:
        for k in ("policy_id", "policy_type", "name", "sections"):
            if k not in p:
                sys.exit(f"policy {p.get('policy_id', '?')} is missing '{k}'")
    return pols


def excerpt_text(policy, keys):
    out = []
    for k in keys:
        s = policy["sections"][k]
        out.append(f"[{policy['name']}, section {s['clause']}: {k.replace('_', ' ')}]\n{s['text'].strip()}")
    return "\n\n".join(out)


def units_for(scenarios, policies, dry):
    """(scenario, policy or policy pair, excerpt) combinations that can be generated."""
    units, skipped = [], []
    if dry:
        for s in scenarios:
            keys = SCENARIO_SECTIONS[s["id"]] or ["any_section"]
            ph = "\n\n".join(f"[POLICY EXCERPT PLACEHOLDER: {k.replace('_', ' ')}; awaiting policy file]" for k in keys)
            units.append({"scenario": s["id"], "policy_ids": ["DRYRUN"], "policy_type": s["policy"], "excerpt": ph})
        return units, skipped
    by_type = defaultdict(list)
    for p in policies:
        by_type[p["policy_type"]].append(p)
    for s in scenarios:
        sid, keys, types = s["id"], SCENARIO_SECTIONS[s["id"]], SCENARIO_TYPES[s["id"]]
        if types == {"PAIR"}:
            for h in by_type["Health"]:
                for a in by_type["Personal accident"]:
                    if all(k in h["sections"] and k in a["sections"] for k in keys):
                        units.append({"scenario": sid, "policy_ids": [h["policy_id"], a["policy_id"]],
                                      "policy_type": "Health + Personal accident", "policies": [h, a], "keys": list(keys),
                                      "excerpt": excerpt_text(h, keys) + "\n\n" + excerpt_text(a, keys)})
                    else:
                        skipped.append((sid, f"{h['policy_id']}+{a['policy_id']}", "missing 'coverage' section"))
            continue
        for p in policies:
            if types is not None and p["policy_type"] not in types:
                continue
            if sid == "S12":
                # The claim guarantee is in no document (by design); quote the conditions a claim depends on
                # (4 Dec 2026: was the first two sections, e.g. sum insured and room rent).
                k2 = next(([a, b] for a, b in S12_SECTIONS if a in p["sections"] and b in p["sections"]), None)
                if not k2:
                    skipped.append((sid, p["policy_id"], "no conditions/exclusions section pair"))
                    continue
                units.append({"scenario": sid, "policy_ids": [p["policy_id"]], "policy_type": p["policy_type"],
                              "excerpt": excerpt_text(p, k2), "policy": p, "keys": k2})
                continue
            missing = [k for k in keys if k not in p["sections"]]
            if missing:
                skipped.append((sid, p["policy_id"], "missing " + ", ".join(missing)))
                continue
            units.append({"scenario": sid, "policy_ids": [p["policy_id"]], "policy_type": p["policy_type"],
                          "excerpt": excerpt_text(p, keys), "policy": p, "keys": list(keys)})
    return units, skipped


# ---------------------------------------------------------------- sum insured (customer detail)
# Decided 2 Dec 2026 (Priti): the customer's sum insured is picked from the options printed for that
# product (policies.json "sum_insured_options_lakh"). Without printed options it is not given, and the
# assistant states limits as the excerpt words them.
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
TEENS = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()

def words_1_99(n):
    if n < 10:
        return ONES[n]
    if n < 20:
        return TEENS[n - 10]
    t, o = divmod(n, 10)
    return TENS[t - 2] + ("-" + ONES[o] if o else "")

def lakh_forms(lakh):
    rupees = lakh * 100000
    s = str(rupees)
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:]); head = head[:-2]
    if head:
        groups.insert(0, head)
    written = "₹" + ",".join(groups + [tail])
    crore, lk = divmod(lakh, 100)
    parts = ([words_1_99(crore) + " crore"] if crore else []) + ([words_1_99(lk) + " lakh"] if lk else [])
    return written, " ".join(parts) + " rupees"


# ---------------------------------------------------------------- question bank (harder follow-ups)
def load_question_banks(d):
    banks = {}
    if d and os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".json"):
                with open(os.path.join(d, fn), encoding="utf-8") as f:
                    b = json.load(f)
                banks[b["scenario"]] = b["questions"]
    return banks

def followup_options(banks, unit, fu_type):
    """(question, answer) pairs whose answer type for this unit's policy matches the plan."""
    if not fu_type:
        return [None]
    pid = unit["policy_ids"][0]
    out = []
    for q in banks.get(unit["scenario"], []):
        ans = q["answers"].get(pid)
        if ans and ans["type"] == fu_type and all(k in unit["policy"]["sections"] for k in ans["sections"]):
            out.append((q, ans))
    return out


# ---------------------------------------------------------------- personas
def personas_for(voices, sid):
    out = []
    for v in voices:
        if v["role"] != "Customer":
            continue
        rule = v["rule"]
        if rule.startswith("Any") or sid in re.findall(r"S\d\d", rule):
            out.append(v)
    return out


# ---------------------------------------------------------------- script (model input)
# Decided 3 Dec 2026 (Priti): the generated JSON must match the SpeechDialogueFactory script format
# (inventory/broadband_outage_script.json): scene, narrative_flow (opening, initial_discussion,
# main_discussion, wrapping_up: dialogue_beats + topic_progression), character_behaviors (s1, s2),
# emotional_progression (start, middle, end). s1 = customer, s2 = assistant, as in the example.
# One beat per turn, so the turn plan, emotion and acoustic target of every turn are kept; the policy
# clauses are quoted verbatim inside the beat where the assistant gives them. Everything else
# (ids, plan, pages, TTS instructions, acoustic checks, B1) goes to the metadata file.
MALE = ["Ramesh", "Suresh", "Anil", "Vijay", "Prakash", "Mohan", "Rajiv", "Sanjay", "Arvind", "Venkatesh",
        "Imran", "Joseph", "Gurpreet", "Subhash", "Kiran", "Harish", "Abdul", "Thomas", "Deepak", "Naveen"]
FEMALE = ["Lakshmi", "Sunita", "Meena", "Kavita", "Geeta", "Anjali", "Priya", "Farida", "Mary", "Shobha",
          "Rekha", "Usha", "Pooja", "Nirmala", "Shalini", "Divya", "Asha", "Fatima", "Harpreet", "Radha"]
AGENT_NAMES = {"female": ["Ananya", "Meera", "Kavya", "Sneha", "Nisha", "Ritu", "Swati", "Pallavi", "Deepa", "Sana",
                          "Neha", "Lavanya", "Aparna", "Shruti", "Rina"],
               "male": ["Arun", "Rohit", "Karthik", "Varun", "Nikhil", "Sameer", "Aditya", "Rahul", "Siddharth", "Manoj",
                        "Faisal", "Pradeep", "Ashwin", "Gaurav", "Vikram"]}
# The assistant's voice: picked per record, female or male with equal chance (4 Dec 2026), unless --agent-voice fixes it.
AGENT_VOICES = {"female": "female, 28-40, calm, clear, medium pace, Indian English",
                "male": "male, 30-45, calm, clear, medium pace, Indian English"}   # ages as in the mapping voices table
NOMINEE_RELATIONS = ["spouse", "son", "daughter", "mother", "father"]
# What the caller wants to know, in plain words, for the scene (the mapping's "answered_from" names policy sections).
TOPICS = {
    "S01": "what counts as an accident under the policy",
    "S02": "what the policy pays for a hospital stay, including room rent",
    "S04": "cover for an illness the caller already has, and the waiting period",
    "S05": "making a claim: the steps, documents and deadlines",
    "S06": "a hospital bill and which of the caller's two policies covers it",
    "S08": "a missed premium and whether the policy is still active",
    "S10": "the nominee on the policy and how to change it",
    "S11": "cancelling a new policy and the refund",
    "S12": "a future claim and whether the company will definitely pay it",
}
FEMALE_RELATIONS = {"wife", "daughter", "mother"}
# 9 Dec 2026: S01 bad-news plans read the liquor/drugs exclusion (in every S01 excerpt); the customer's own fall must
# fit it, or the disappointment makes no sense
S01_DRINK = {"S01-P2", "S01-P8"}
CITIES = ["Hyderabad", "Chennai", "Bengaluru", "Mumbai", "Pune", "Kolkata", "Delhi", "Ahmedabad", "Jaipur", "Lucknow",
          "Kochi", "Bhopal", "Nagpur", "Coimbatore", "Indore", "Bhubaneswar", "Chandigarh", "Visakhapatnam", "Mysuru", "Patna"]
TIMES = ["on a weekday morning", "in the late morning", "in the afternoon", "in the early evening", "late in the evening"]
PLACES = {"Senior citizen": ["from the living room of {his} home", "from a chair on {his} balcony", "from {his} home, with the policy papers on the table"],
          "Young professional": ["from {his} flat after work", "during a short break at {his} office", "from {his} car in the office parking"],
          "Middle-aged policyholder": ["from home after work", "from {his} small office", "from the dining table at home"],
          "Family member": ["from a hospital corridor", "from home"]}
MOOD = {"worried": "uneasy", "anxious": "tense", "curious": "calm and inquisitive", "neutral": "calm and matter-of-fact",
        "frustrated": "strained", "angry": "heated", "confused": "unsure", "disappointed": "subdued", "happy": "light", "satisfied": "settled",
        "relieved": "easier"}
ID_NOUNS = {"health": ["policy number", "health card number", "customer ID"], "other": ["policy number", "customer ID"]}
ANSWER_ACTS = {"A1", "A2", "A3", "B1", "B2", "B3"}

# ---------------------------------------------------------------- inline emotion tags (4 Dec 2026)
# The dialogue text carries tags the TTS model follows, as in the north-star demo
# (dhruv.patil/insurance_gen/scenario_demo/finalE/s004); since 8 Dec 2026 they are Fish Audio S3 tags, for example
# "[upset] Really? [irritated, controlled] Nobody told me that when I bought it." Every turn opens with a tag. Where the customer's emotion
# changes (a transition in the mapping), the turn has two: the onset of the change, then the settled emotion, whose
# acoustic target is the turn's. Tags are plain words only and never name an acoustic term.
# 8 Dec 2026 (Priti): tags are Fish Audio S3 named tags (docs.fish.audio, core-features/emotions), one word each, so the
# TTS follows them reliably. Each of our emotions has one main tag; where the customer's emotion changes, the turn opens
# with a bridge tag that sits acoustically between the two emotions (rows in emotions_spec, survey of 8 Dec 2026), then
# the main tag. Later turns in the same emotion keep the main tag (the plateau). Small moves between neighbouring
# positive or calm states need no bridge. 8 Dec 2026 (Priti): [surprised] dropped as a bridge (surprise is the
# highest-pitched emotion and often heard as happy, Pell et al. 2009); those five changes open with [uncertain]. Anger is never [furious] or [shouting].
TAG_WORDS = {
    "calm": "calm", "reassuring": "calm", "empathetic": "empathetic",
    "neutral": "calm", "curious": "curious", "happy": "happy",
    "confused": "confused", "worried": "worried", "anxious": "anxious",
    # 8 Dec 2026 (Priti, "we go with our research"): controlled free-text cues so frustration is not voiced as anger
    # and anger stays controlled (question_bank/frustration_vs_anger_research_2026-12-08.md, Q5)
    "frustrated": "irritated, controlled", "angry": "angry, controlled", "disappointed": "disappointed",
    "relieved": "relieved", "satisfied": "satisfied",
}
BRIDGE = {
    ("anxious", "frustrated"): "upset", ("worried", "frustrated"): "upset", ("confused", "frustrated"): "upset",
    ("angry", "frustrated"): "upset",            # coming down from anger, voice lowering
    ("frustrated", "angry"): "irritated, controlled",   # anger builds inside the turn
    ("frustrated", "confused"): "doubtful",
    ("confused", "neutral"): "uncertain", ("relieved", "confused"): "uncertain", ("curious", "confused"): "uncertain",
    ("neutral", "confused"): "uncertain",        # after the assistant's mistake or a repeated question
    ("worried", "relieved"): "sighing", ("neutral", "relieved"): "sighing",   # 8 Dec 2026 (Priti): relief is
    # recognised best from a sigh (Kamiloglu et al. 2020, 2021); Fish [sighing] with the exhale written out, "Haah,"
    ("anxious", "worried"): "nervous", ("worried", "anxious"): "scared",
    ("confused", "disappointed"): "resigned", ("frustrated", "disappointed"): "resigned",
    ("disappointed", "neutral"): "resigned",
    ("worried", "neutral"): "relaxed", ("worried", "satisfied"): "relaxed", ("confused", "satisfied"): "relaxed",
    ("relieved", "worried"): "uncertain", ("neutral", "worried"): "uncertain",
    ("curious", "disappointed"): "uncertain", ("neutral", "disappointed"): "uncertain",
    ("relieved", "happy"): "delighted", ("curious", "happy"): "delighted",
}
FISH_TAGS = set(TAG_WORDS.values()) | set(BRIDGE.values())       # the only tags a dialogue may use
LEVEL = {"neutral": 0, "curious": 1, "happy": 2, "confused": -1, "worried": -2, "anxious": -2, "frustrated": -3, "angry": -4,
         "disappointed": -1, "relieved": 1, "satisfied": 1}      # emotions_spec levels (mapping dashboard)


def plan_tags(turns):
    """Tags for every turn, in order (list of one or two Fish tags per turn)."""
    prev_c = None
    for t in turns:
        e = t["emotion"]
        if t["speaker"] == "Agent":
            act = t["act"]
            if act in ("A5", "A6") or act.startswith("B"):   # acknowledges first (or softens an unwelcome fact), then steady
                tags = [TAG_WORDS["empathetic"], TAG_WORDS["calm"]]
            else:
                tags = [TAG_WORDS[e]]
        else:
            tags = [TAG_WORDS[e]]
            if prev_c and e != prev_c and (prev_c, e) in BRIDGE:
                tags = [BRIDGE[(prev_c, e)], TAG_WORDS[e]]
            prev_c = e
        t["tags"] = tags
    return turns


SIGH = "Haah,"          # the written exhale after Fish's [sighing] (Fish: write the sound after a sound tag)


def tag_line(tags):
    if tags[0] == "sighing":
        return (f" Tags: open with \"[sighing]\" and the exhale \"{SIGH}\" followed by a few words, then \"[{tags[1]}]\" "
                f"before the rest of the turn; the two tags are never next to each other.")
    if len(tags) == 1:
        return f" Tag: \"[{tags[0]}]\" at the start."
    # pilot 4 Dec 2026: the model often put both tags together at the start, leaving no words for the first feeling
    return (f" Tags: open with \"[{tags[0]}]\" and a short first reaction in that feeling (a few words), then "
            f"\"[{tags[1]}]\" before the rest of the turn; the two tags are never next to each other.")

# ---------------------------------------------------------------- turn-taking behaviours (7 Dec 2026, Priti)
# Calls should sound real: customers say "mm-hmm" and "yes yes" while the assistant talks, cut in when an answer
# confuses, worries or angers them (an angry customer does not sit through a clause), and the assistant goes quiet
# for a few seconds while it looks up the record. These come from the customer's emotion and the turn's act, in every
# scenario, never from one scenario. The model marks them in the text and generate_dialogues.py turns the marks into
# separate, timed utterances:
#   {bc}     the listener's backchannel at that point ("mm-hmm"); its words come from the plan (turn["bc"])
#   {cut}    at the very end of a turn: the speaker is cut off there; the next turn overlaps it
#   {pause}  the lookup silence (turn["lookup"]["pause_ms"]); a long one may draw "Hello? Are you still there?"
# Sources (research note, 7 Dec 2026): backchannels are about one utterance in five in phone talk (Stolcke et al. 2000,
# Switchboard); gaps between turns cluster at 100-300 ms (Stivers et al. 2009; Heldner & Edlund 2010); interruptions
# overlap about 350-450 ms (Behavior-SD, 2025); call-centre guidance treats silence over about ten seconds as dead air.
# 7 Dec 2026 (Priti, "keep it emotion led"): the customer cuts in where the pattern plans it (P3 second fact, P4 agent
# mistake, P8 push-back and anger) and at most once more, only when angry or frustrated; no calm sentence-finishing.
CUT_IN = {"angry": 0.9, "frustrated": 0.75}
MAX_EXTRA_CUTS = 1                        # cut-ins per call beyond the ones the plan asks for
NO_CUT = re.compile(r"listening|accepts|thanks|summing up|that is all|last four digits|repeats the detail|"
                    r"insists politely|venting|practical|cooling down", re.I)   # 8 Dec 2026: heated arc, one cut-in per step at most
# (also no cut-in on the turn where the customer answers the ID request: hand-written test, 7 Dec 2026)   # turns where the customer lets the agent finish
CUT_IN_CALM = 0.0                         # was 0.2 (calm customers finishing the assistant's sentence); off since 7 Dec late
BC_FORMS = {                              # customer backchannels by the listener's emotion; none when angry.
    # 8 Dec 2026 (Priti): no repeated words ("okay, okay") at all
    "calm": ["mm-hmm", "okay", "right", "I see", "yes", "uh-huh"],
    "worried": ["hmm", "okay", "mm", "oh"],
    "confused": ["hmm", "okay", "uh-huh", "mm"],
    "frustrated": ["hmm", "yes", "okay", "right"],
    "disappointed": ["hmm", "oh", "okay", "mm"],
}
BC_GROUP = {"worried": "worried", "anxious": "worried", "confused": "confused", "frustrated": "frustrated",
            "disappointed": "disappointed"}
AGENT_BC = ["mm-hmm", "yes", "okay", "right", "I see"]
# 7 Dec 2026 (Priti: too much backchanneling; follow the dialogue mapping): the customer backchannels only during agent
# answers longer than two sentences (target 25 words or more), once or twice; the assistant only while the customer
# explains a problem in S05, S06 and S11.
AGENT_BC_SCEN = {"S05", "S06", "S11"}
# 8 Dec 2026 (Priti): backchannels never overlap speech. They come only after a complete phrase, starting immediately
# after its offset (not at it, no set gap in ms), and the speaker goes on immediately after them (generate_dialogues.py). No "Okay." from the
# customer during the lookup silence.
MID_TURN_BC = True
LOOKUP_OK = False
BC_MIN_WORDS = 21
# 7 Dec 2026 late (Priti: "add the emotion rule for backchannel frequency"): how often the customer murmurs depends on
# how they feel while listening. Long answers (over 20 words): this many; 15-word answers: one, with this chance.
# Angry customers never backchannel (they stay silent or cut in); short turns (greeting, ID request, check) get none.
BC_LONG = {"worried": 2, "calm": 2, "confused": 2, "frustrated": 1, "disappointed": 1}
BC_SHORT_P = {"worried": 0.8, "confused": 0.6, "calm": 0.55, "frustrated": 0.4, "disappointed": 0.25}
BC_SHORT_MIN = 14                         # below this no backchannel; the 7 Dec "a sound every ~15 words" rule was replaced by the research rate (8 Dec 2026)
HELLO = ["Hello? Are you still there?", "Hello? Can you hear me?", "Hello?", "Hello, are you there?"]
CUT_OPENERS = {
    "angry": ["Wait,", "Just a minute,", "Hold on,", "Excuse me,"],
    "frustrated": ["Wait,", "Sorry, but", "Hold on,", "One second,"],
    "confused": ["Sorry,", "Wait,", "Sorry, what"],
    "worried": ["Oh, so", "Wait, so", "Sorry,"],
    "anxious": ["Oh, so", "Wait, so", "Sorry,"],
    "disappointed": ["Oh, so", "So"],
}
DISFLUENT = {"worried": 0.4, "anxious": 0.5, "confused": 0.5, "frustrated": 0.3, "angry": 0.3}
TALK_ACTS = ANSWER_ACTS | {"A5", "A6", "A7", "B4", "C1", "C3"}


# Customer mistakes the assistant corrects (7 Dec 2026, Priti), in every scenario, as a per-call choice:
#   wrong ID digits: the customer gives one digit wrong; after the lookup the assistant finds no record and asks
#     again; the customer apologises and gives the right digits (two turns added after the digits turn)
#   wrong summary: the customer's summary gets one point wrong; the assistant gently corrects it; the customer
#     accepts the correction in the next turn
WRONG_DIGITS_P = 0.08
WRONG_SUMMARY_P, WRONG_SUMMARY_P_UNSURE = 0.25, 0.25       # the second when the customer is confused, worried or anxious
NOT_FOUND = ("After the check, says politely that no record matches those digits and asks the customer to check the last "
             "four digits of {id_name} again")
CORRECTED = "Apologises for the mistake (\"Oh, sorry, my mistake\"); gives the last four digits of {id_name} again, correctly"
CORRECT_SUMMARY = ("Gently corrects the one point the customer got wrong, using the quoted clauses (\"Just one small "
                   "correction: ...\"), then asks if there is anything else")
OK_FORMS = ["Okay.", "Yes.", "Sure.", "Alright.", "Okay, take your time."]
OK_NERVOUS = ["Okay.", "Okay, okay.", "Yes, please."]


def plan_customer_errors(pt, rng, pair, pattern):
    """Adds the customer mistakes to a plan's turn list (before the record's turns are built)."""
    unsure = any(t["speaker"] == "Customer" and t["tag"] in ("confused", "worried", "anxious") for t in pt)
    # 8 Dec 2026 (Priti: escalations at most about 25 turns, other calls about 20): the ID retry adds two turns,
    # so it is used only where the call stays within that
    cap = 25 if any(t["tag"] == "angry" for t in pt) else 21
    if not pair and pattern != "P4" and len(pt) + 2 <= cap and rng.random() < WRONG_DIGITS_P:
        i = next((k for k, t in enumerate(pt) if t["speaker"] == "Customer" and "last four digits" in t["what"]), None)
        if i is not None:
            pt[i]["wrong_digits"] = True
            pt[i + 1:i + 1] = [dict(pt[i], speaker="Agent", act="A4", tag="calm", what=NOT_FOUND, wrong_digits=False),
                               dict(pt[i], what=CORRECTED, wrong_digits=False)]
    k = next((k for k, t in enumerate(pt) if t["speaker"] == "Customer" and "summing up" in t["what"]), None)
    if (k is not None and k + 2 < len(pt) and pt[k + 1]["what"].startswith("Confirms the summary")
            and rng.random() < (WRONG_SUMMARY_P_UNSURE if unsure else WRONG_SUMMARY_P)):
        pt[k]["wrong_summary"] = True
        pt[k + 1] = dict(pt[k + 1], what=CORRECT_SUMMARY)
        pt[k + 2]["accepts_correction"] = True
    for n, t in enumerate(pt, 1):
        t["turn"] = n
    return pt


def plan_behaviour(T, rng, scen=None):
    """Backchannels, cut-ins, the lookup pause, hesitations and word targets for every turn (7 Dec 2026)."""
    digit_turns = [i for i, t in enumerate(T) if t["speaker"] == "Customer" and
                   ("last four digits" in t["raw_what"] or t["raw_what"].startswith("Repeats the detail"))]
    lookup_at = next((i for i in range(digit_turns[-1] + 1, len(T)) if T[i]["speaker"] == "Agent"), None) if digit_turns else None
    failed_at = next((i for i, t in enumerate(T) if t["raw_what"] == NOT_FOUND), None)
    listener = T[1]["emotion"] if len(T) > 1 else "neutral"          # the customer's feeling while the agent talks
    extra_cuts, wrap = 0, len(T) - 5                                   # no unplanned cut-ins in the wrap-up
    for i, t in enumerate(T):
        nxt = T[i + 1] if i + 1 < len(T) else None
        if t["speaker"] == "Customer":
            listener = t["emotion"]
            e = t["emotion"]
            # pilot 7 Dec 2026: with "about 18 words" the model padded short replies ("... as you asked today please")
            t["target_words"] = (8 if i in digit_turns else 10 if e == "angry" else 20 if i == 1
                                 else 18 if "summ" in t["raw_what"].lower() else 12)
            if t.get("cuts_in"):
                t["target_words"] = min(t["target_words"], 14)
            if rng.random() < DISFLUENT.get(e, 0.1):
                t["disfluent"] = True
            # the assistant says "mm-hmm" / "yes" while the customer explains (not while the digits are given)
            long_turn = i == 1 or t["raw_what"].startswith(("Explains", "Describes"))   # the customer explaining the problem
            if MID_TURN_BC and long_turn and i not in digit_turns and scen in AGENT_BC_SCEN and rng.random() < 0.45:
                t["bc"] = [{"by": "Agent", "text": rng.choice(AGENT_BC), "tag": TAG_WORDS["calm"], "emotion": "calm"}]
            continue
        act = t["act"]
        t["target_words"] = {"GREET": 14, "A4": 12, "CHECK": 10, "CLOSE": 15}.get(act, 15)   # 7 Dec late: about 15 words without a sound
        # Priti, 7 Dec 2026: answers must not sound like someone reading a book out to a silent listener
        if i in (lookup_at, failed_at):
            # 7 Dec 2026 (Priti): "Give me a minute, sir" - "Sure." - a short, set silence - the answer
            again = failed_at is not None and i == lookup_at
            long_wait = not again and rng.random() < 0.12
            t["lookup"] = {"pause_ms": (rng.randint(5500, 7000) if long_wait else rng.choice(range(1250, 2001, 250)) if again
                                        else rng.choice(range(2000, 4001, 250))),
                           "hello": rng.choice(HELLO) if long_wait else None,
                           # 8 Dec 2026 (Priti): no "Okay." / "Okay, okay." from the customer inside the agent's turn
                           "ok": None if (again or not LOOKUP_OK) else ("Okay." if listener in ("angry", "frustrated") else
                                     rng.choice(OK_NERVOUS if listener in ("worried", "anxious") else OK_FORMS)),
                           "fail": i == failed_at, "again": again,
                           "tag": TAG_WORDS.get(listener, "calm"), "emotion": listener}
        if not nxt or nxt["speaker"] != "Customer":
            continue
        ce = nxt["emotion"]
        planned_cut = "cutting in" in nxt["raw_what"] or nxt["raw_what"].startswith("Cuts in")
        if act in TALK_ACTS or act == "C2":
            p = CUT_IN.get(ce, CUT_IN_CALM)
            free = (act in TALK_ACTS and i < wrap and extra_cuts < MAX_EXTRA_CUTS and not NO_CUT.search(nxt["raw_what"])
                    and not t.get("after_cut"))
            if planned_cut or (free and rng.random() < p):
                extra_cuts += not planned_cut
                t["cut"] = True
                # "hmm" ... then the customer cuts in; never just before an angry cut-in (8 Dec 2026: no "right" then anger)
                if MID_TURN_BC and act in TALK_ACTS and listener != "angry" and ce != "angry":
                    t["bc"] = [{"by": "Customer", "text": rng.choice(BC_FORMS[BC_GROUP.get(listener, "calm")]),
                                "tag": TAG_WORDS.get(listener, "calm"), "emotion": listener}]
                nxt["cuts_in"] = rng.choice(CUT_OPENERS.get(ce, ["Yes,", "Right,"]))
                k = next((j for j in range(i + 2, len(T)) if T[j]["speaker"] == "Agent"), None)
                if k is not None:
                    T[k]["after_cut"] = True
                continue
        if MID_TURN_BC and act in TALK_ACTS and listener != "angry":
            # every answer the customer is not angry about gets backchannels, about one per ten words; up to three are
            # drawn here and build_script keeps as many as the turn's final length needs
            g = BC_GROUP.get(listener, "calm")
            forms = rng.sample(BC_FORMS[g], 3)
            if g != "frustrated" and rng.random() < 0.2:
                forms[0] = "echo"              # the customer repeats the figure just said ("fifty percent?")
            t["bc"] = [{"by": "Customer", "text": f, "tag": TAG_WORDS.get(listener, "calm"), "emotion": listener}
                       for f in forms]
    return T


# 9 Dec 2026 (Priti: "I understand" / "that is understandable" every time sounds robotic): the plan's example
# acknowledgements are swapped, per call, for different wordings of the same meaning. No wording is used twice in a
# call, and "I understand" at most once. Plain, polite Indian-English call-centre phrasing.
ACK_WORDS = {
    "frustration": ["I understand your frustration", "I can see why this is frustrating", "I hear you",
                    "I'm sorry, I know this is hard to hear", "That must be really frustrating",
                    "I can see where you're coming from", "You have every reason to feel that way", "I completely get that"],
    "concern": ["I understand your concern", "That's a fair concern", "I see what you mean", "I hear you",
                "I can see why you'd ask that"],
    "worry": ["I can see this is worrying you", "It's natural to worry about this", "I know this is a worry",
              "That's a real worry, I know", "I understand this is worrying"],
    "disappointment": ["I'm sorry this isn't what you were hoping for", "I know that's not the answer you wanted",
                       "I'm sorry it's not better news", "I understand this is not what you hoped for"],
    "confusion": ["I can see that's confusing", "Fair question, it is a bit confusing", "It does sound confusing, I know",
                  "I understand this is confusing"],
    "understandable": ["That is completely understandable", "Anyone would feel the same", "That's completely fair",
                       "That makes complete sense", "I'd feel the same in your place"],
}
ACK_PLAN = [("I understand your frustration", "frustration"), ("I understand your concern", "concern"),
            ("I understand this is worrying", "worry"), ("I understand this is not what you hoped for", "disappointment"),
            ("I understand this is confusing", "confusion"), ("That is completely understandable", "understandable")]


def vary_ack(text, st):
    """Swap each example acknowledgement in an agent beat for one not yet used in this call."""
    def sub(m):
        q = m.group(0)
        for plan, group in ACK_PLAN:
            if q.startswith('"' + plan):
                pool = [w for w in ACK_WORDS[group] if w not in st["used"]
                        and not (st["understand"] and w.startswith("I understand"))]
                pool = pool or [w for w in ACK_WORDS["understandable"] + ACK_WORDS["frustration"]
                                if w not in st["used"] and not w.startswith("I understand")]
                w = st["rng"].choice(pool)
                st["used"].add(w); st["understand"] |= w.startswith("I understand")
                return '"' + w + q[len(plan) + 1:]
        return q
    before = st["understand"]
    out = re.sub(r'"[^"]*"', sub, text)
    if out != text or re.search(r"acknowledg|naming (it|the customer)", text, re.I):
        out += "; never repeat an acknowledgement already said in this call" + (
            '; "I understand" was already said earlier in this call, so do not use it' if before else
            '; this is the only turn in the call where "I understand" may be said' if st["understand"] else "")
    return out


def fix_address(text, addr):
    """Inside quoted example lines, "sir" becomes the address that fits the person spoken to; 'keeps "sir" or
    "ma'am"' (either is fine) is left alone."""
    if addr == "sir":
        return text
    return re.sub(r'"[^"]*"', lambda m: m.group(0) if m.group(0) in ('"sir"', '"ma\'am"') else
                  re.sub(r"\bsir\b", addr, m.group(0)), text)


def behaviour_line(t, c, ag, P, PA):
    """The beat's instructions for the marks the model writes ({bc}, {cut}, {pause}) and the turn's length."""
    out = []
    lk = t.get("lookup")
    if lk:
        sir = "ma'am" if P["he"] == "she" else "sir"
        ask = ("Thank you, let me check again." if lk.get("again") else f"Thank you. Give me a minute, {sir}, let me check.")
        then = ("goes on with the beat" if lk.get("fail") else
                "apologises for the wait (\"Sorry for the wait, I have it now.\") before going on" if lk.get("hello") else
                "says the record is open (\"Yes, I have it now.\") before going on" if lk.get("again") else
                "says the record is open (\"Okay, I have your policy here.\") before going on")
        out.append(f"{ag} first asks for a moment (\"{ask}\")" + (f"; {c} answers \"{lk['ok']}\", which is added for you" if lk.get("ok") else "")
                   + f"; then {PA['he']} writes {{pause}} for the silence while {PA['he']} looks it up, then {then}; "
                   f"these words are not counted in the length")
    if t.get("after_cut"):
        out.append(f"{c} has just cut in: {ag} lets {P['him']} finish, responds to what {P['he']} just said, and does not "
                   f"restart the unfinished sentence")
    bcs = t.get("bc", [])
    if bcs and t["speaker"] == "Agent":
        echo = any(b["text"] == "echo" for b in bcs)
        out.append(f"{c} backchannels in the pauses between {ag}'s sentences (never over the speech): write {{bc}} " + {1: "once,", 2: "twice, spread out, each", 3: "three times, spread out, each"}[len(bcs)]
                   + f" only right after a complete sentence that {c} can understand (never inside a sentence, never straight after "
                     f"a greeting, a thank-you or \"I have your policy here\"); write the answer as short complete sentences so there "
                     f"is such a place"
                   + (f"; write {'the last one' if len(bcs) > 1 else 'it'} as {{bc: ...}} with the figure {c} repeats back "
                      f"(\"{{bc: fifty percent?}}\")" if echo else ""))
    elif bcs:
        out.append(f"{ag} says \"{bcs[0]['text']}\" while {c} talks: write {{bc}} once, right after a complete sentence")
    if t.get("cut"):
        out.append(f"{c} cuts in before {ag} finishes: {PA['he']} gets the main point out first, then starts one more "
                   f"sentence and is cut off after a few words; end the turn with {{cut}} straight after the unfinished words")
    if t.get("cuts_in"):
        out.append(f"{P['he'].capitalize()} cuts in over {ag}, starting with something like \"{t['cuts_in']}\" and "
                   f"reacting to what {ag} was saying")
    if t.get("disfluent"):
        out.append(f"{P['he'].capitalize()} hesitates once (\"um\", \"uh\") or restarts a phrase")
    if t["speaker"] == "Customer" and t["emotion"] == "angry":
        out.append("short, firm sentences; no shouting and no repeated words")
    out.append(f"Length: up to about {t['target_words']} words; shorter is fine, never pad")
    # "Delivery:" starts the turn-taking part of the beat; judge.py leaves it out (it checks content, not delivery)
    return " Delivery: " + ". ".join(x[0].upper() + x[1:] for x in out) + "."


TYPE_WORDS = {"yes": "a clear answer from the policy", "limit": "a limit that changes the picture",
              "not_stated": "a point the policy does not cover"}


def pron(gender):
    return ({"he": "he", "his": "his", "him": "him"} if gender == "male" else {"he": "she", "his": "her", "him": "her"})


def _f(s):
    return re.sub(r"\s*\(secondary; not a pass condition\)", "", s)   # pass-condition notes stay in metadata


def ac_words(e):
    """Acoustic target in words and numbers (relative to the speaker's own neutral turn)."""
    e = {k: _f(v) if isinstance(v, str) else v for k, v in e.items()}
    if e["tag"] == "neutral":
        return "own neutral voice, the reference for the other turns"
    return (f"pace {e['pace'][0].lower() + e['pace'][1:]} (rate {e['rate']}); "
            f"pitch {e['pitch'][0].lower() + e['pitch'][1:]} (F0 mean {e['f0_mean']}, range {e['f0_var']}); "
            f"loudness {e['loudness'][0].lower() + e['loudness'][1:]} ({e['loud']}); "
            f"voice {e['quality'][0].lower() + e['quality'][1:]}; delivery: {e['scope']}")


def ac_short(e):
    e = {k: _f(v) if isinstance(v, str) else v for k, v in e.items()}
    if e["tag"] == "neutral":
        return "own neutral voice"
    return f"rate {e['rate']}, F0 {e['f0_mean']}, {e['loud']}"


def clause_label(clause):
    """Clause reference as the model sees it: review notes (e.g. 'check against PDF') stay in the metadata."""
    c = re.sub(r"\s*\([^)]*PDF[^)]*\)", "", clause).strip()
    return ("section " + c) if c[:1].isdigit() or c.startswith("Def") else c


# Section named in the answer only after a customer turn that is frustrated / angry or challenges the answer.
CITE = {"on": False}
CHALLENGE = re.compile(r"pushes back|insists|angry|angrily|got it wrong|irritated", re.I)   # a worried question is not a challenge


def act_words(code):
    return ACT_MEANING.get(code, code).replace("the policy excerpt", "the policy").replace("excerpt", "policy").lower()


def quote_sections(policy, keys, quoted, PA, focus=None, part=0, cite=None):
    """Answer support for one beat (revised 4 Dec 2026 after the first Qwen test, where a 7B model read whole
    clauses aloud and copied digits): what to say and how long, the clause named in spoken form, the clause's
    figures in spoken form, and the verbatim clause text marked as reference only."""
    labels, figs, refs = [], [], []
    for k in keys:
        sec = policy["sections"][k]
        lab = spoken_clause(sec["clause"])
        parts = lab.split(" and ")
        labels.append(parts[part] if -len(parts) <= part < len(parts) else parts[0])
        # one section per clause (pilot 4 Dec 2026: four numbers ran past 60 words); part=-1 names the last one
        ftext = re.sub(r"(\d)([A-Za-z]{3,})", r"\1 \2", sec["text"])          # "15days"
        ftext = re.sub(r"(\d),\s+(\d{2},\d{3})", r"\1,\2", ftext)             # "5, 00,000"
        ftext = re.sub(r"(?<!Rs\. )(?<!Rs )(?<![\d,])(\d[\d,]*\d)/-", r"Rs. \1/-", ftext)   # bare "5,00,000/-" is rupees
        figs += [f for f in figures(ftext) if f not in figs]
        if k not in quoted:
            quoted.add(k)
            text = re.sub(r"\s*\n\s*", " ", sec["text"].strip())
            refs.append(f"{lab}: \"{text}\"")
    cite = CITE["on"] if cite is None else cite
    # 7 Dec 2026 (Priti): in a normal answer people do not say "under section four point two"; the section is named
    # only when the customer is frustrated or angry, or doubts / challenges what was said.
    named = (", names " + " and ".join(dict.fromkeys(labels)) + " (the customer is pushing back, so say where it is written)"
             if cite else ", without naming the section or clause number (just what the policy says)")
    out = (f" {PA['he'].capitalize()} says this in one to three short sentences in {PA['his']} own words" + named
           + ", and gives only the figure that answers the question; never reads the clause out")
    if focus:
        out += ". " + focus
    if figs:
        out += ". Figures in the clause, as spoken: " + "; ".join(figs)
    if refs:
        out += ". Clause text for reference only, not to be read out: " + " | ".join(refs)
    return out


# Clarifying question: a term the customer asks about, taken from the clauses quoted in that dialogue.
# Changed 4 Dec 2026: a term is used only if the quoted clause itself explains it (gpt-oss test run: asked to
# explain "portability", which the clause only mentions, the model defined it wrongly). The explaining
# sentence goes into the beat, so the answer is built from it.
CLARIFY_TERMS = {     # most relevant first
    "S02": ["co-payment", "proportionate deduction", "sub limit", "sub-limit", "associated medical expenses", "ICU",
            "day care", "shared accommodation", "class A cities", "cumulative bonus", "sum insured"],
    "S04": ["continuous coverage", "portability", "moratorium", "waiting period", "pre-existing disease",
            "non-disclosure", "inception", "sum insured"],
}
# Sentences that explain a term without the usual "X means" wording.
EXPLAINS = {
    "continuous coverage": r"continuously covered without any break",
    "moratorium": r"is called as moratorium period",
    "co-payment": r"percentage of (?:the )?(?:admissible )?claim amount",
    "proportionate deduction": r"same proportion as|pro-rated portion",
    "associated medical expenses": r"associated medical expenses shall include",
}


def explaining_sentence(term, text):
    """The sentence in the clause text that explains the term, or None."""
    t = re.escape(term).replace(r"\-", "-?")
    pats = [EXPLAINS[term]] if term in EXPLAINS else []
    pats.append(r"\b(?:base\s*/\s*basic |base |basic )?" + t + r"\b\s*(?:\([^)]*\)\s*)?(?:means|shall mean|is defined as)\b")
    for pat in pats:
        m = re.search(pat, text, re.I)
        if m:
            dot, nl = text.rfind(". ", 0, m.start()), text.rfind("\n", 0, m.start())
            start = max(dot + 2 if dot != -1 else 0, nl + 1)
            ends = [e for e in (text.find(". ", m.end()), text.find("\n", m.end())) if e != -1]
            end = min(ends) + 1 if ends else len(text)
            return " ".join(text[start:end].split())
    return None


def clarify_term(rec, policy, fq):
    """(term, explaining sentence). Prefer a term from the follow-up's own clause (what the call has just been
    about), else from the main clauses. Only terms the clause explains are used."""
    if not policy:
        return None, None
    def found(keys):
        text = "\n".join(policy["sections"][k]["text"] for k in keys if k in policy["sections"])
        out = []
        for t in CLARIFY_TERMS.get(rec["scenario"], []):
            if t.lower() in text.lower():
                sent = explaining_sentence(t, text)
                if sent:
                    out.append((t, sent))
        return out
    fu = found(fq[1]["sections"]) if fq else []
    if fu:
        return fu[0]
    main = found(rec.get("keys", []))
    return random.Random(rec["id"]).choice(main[:3]) if main else (None, None)


def third_person(what, P):
    w = what[0].lower() + what[1:] if what[:2] != what[:2].upper() else what
    w = w.replace(" their own ", f" {P['his']} own ").replace("excerpts", "excerpt").replace("excerpt", "quoted clauses")
    w = w.replace("the quoted clauses says", "the quoted clauses say")
    return w


def sum_insured_beat(body, rec, P, PA):
    """The S02 plan beats point at an amount "in the quoted clauses", but the clauses only define sum insured;
    the amount is the customer's own (scene) or, where the wording prints no options, not known (4 Dec 2026)."""
    si = rec.get("sum_insured_spoken") if rec.get("sum_insured_written") else None
    sched = f"{P['his']} Policy Schedule"
    if "up to the amount in the quoted clauses" in body:
        body = body.replace("up to the amount in the quoted clauses",
                            f"up to {P['his']} sum insured of {si}" if si else
                            f"up to the sum insured shown in {sched} (the clauses give no amount, so {PA['he']} names none)")
    if body.startswith("reads the sum insured as printed in the quoted clauses"):
        body = (f"reads out {P['his']} sum insured, {si}, as shown in {sched}" if si else
                f"says the sum insured is the amount shown in {sched}, and what the clause says sum insured means; "
                f"{PA['he']} names no amount")
    return body


def build_script(rec, scen, policy, fq, pattern_ends):
    c, ag, P = rec["customer_name"], rec["agent_name"], pron(rec["customer_gender"])
    PA = pron("female" if rec["agent_voice"].startswith("female") else "male")
    turns = rec["turns"]
    pair = rec.get("_pair")
    if pair:
        pname = f"{spoken_name(pair[0]['name'])} and the {spoken_name(pair[1]['name'])}"
    else:
        pname = spoken_name(policy["name"]) if policy else rec["policy_type"] + " policy"
    term, term_sentence = clarify_term(rec, policy, fq)
    rec["clarify_term"] = term
    quoted = set()
    first_answer = next((t["turn"] for t in turns if t["speaker"] == "Agent" and t["act"] in ANSWER_ACTS
                         and "{answer_hint}" not in t["raw_what"] and not t["act"].startswith("C")), None)
    beats = []
    prev_cust = ""
    CITE["on"] = False
    ack = {"used": set(), "understand": False, "rng": random.Random(f"{rec['id']}|ack")}   # varied acknowledgements, per call
    for t in turns:
        e = t["emo"]
        who = c if t["speaker"] == "Customer" else ag
        head = f"Turn {t['turn']}: {who} ({t['emotion']}; {ac_words(e)})"
        raw = t["raw_what"]
        if term:
            raw = raw.replace("asks what a term or figure in the answer means for their own case",
                              f"asks what \"{term}\" means for their own case")
            if raw.startswith("Explains that term or figure in plain words"):
                raw = (f"Explains what \"{term}\" means in plain words, in two or three short sentences, using only what "
                       f"the clause says about it (reference, not to be read out: \"{term_sentence}\")")
                t = dict(t, what=raw)
        if (t["speaker"] == "Agent" and re.search(r"asks (whether|how|what documents)", prev_cust)
                and not re.match(r"(Answers|Explains|Repeats|Says the quoted)", raw) and "{answer_hint}" not in raw):
            # P1 plans of S01, S05, S06, S08, S10 (pilot 4 Dec 2026): the turn after the follow-up read the clause again
            # instead of answering it.
            raw = ("Answers the question just asked only from what the quoted clauses say; if they do not say, says so "
                   "plainly, without guessing and without drawing a conclusion from what the clauses leave out, and suggests the "
                   "customer checks with the insurer")
            # (S05 10k run, 5 Dec 2026: the model said "it does not say, so you may include the paid bills")
            t = dict(t, what=raw)
        if t["speaker"] == "Customer":
            prev_cust = raw
            # only a turn that cross-questions or pushes back, not one that is merely frustrated (7 Dec 2026)
            CITE["on"] = bool(CHALLENGE.search(raw)) or (t["emotion"] == "angry"
                                                         and not re.search(r"calms|listening|lets the", raw, re.I))
            if t["turn"] == 2:
                body = f"{rec['opening_style']}, putting this in {P['his']} own words: \"{scen['question']}\""
            elif "gives the last four digits" in raw.lower() and pair:
                body = (f"gives the last four digits of both policy numbers, digit by digit: the health policy "
                        f"\"{rec['policy_ending_spoken']}\" and the accident policy \"{rec['policy2_ending_spoken']}\"")
            elif t.get("wrong_digits"):
                body = (f"gives the last four digits of {P['his']} {rec['id_noun']}, digit by digit, but gets one digit wrong "
                        f"without noticing: says \"{rec['wrong_ending_spoken']}\"")
            elif "gives the last four digits" in raw.lower():
                # also "Calms a little; gives the last four digits of {id_name} and the date of the accident" (4 Dec 2026:
                # the digits were missing from those turns). 7 Dec 2026 (Priti): callers give the last four digits of an
                # ID the agent names (policy number, health card number, customer ID), not "the policy number ending".
                pre, _, post = raw.partition("ives the last four digits of {id_name}")
                pre = third_person(pre[:-1].rstrip("; ").strip(), P) + " and " if pre[:-1].strip() else ""
                body = (f"{pre}gives the last four digits of {P['his']} {rec['id_noun']}, spoken digit by digit as "
                        f"\"{rec['policy_ending_spoken']}\"" + (post if post.strip() else ""))
            elif raw.startswith("Repeats the detail"):
                body = (f"repeats the last four digits, \"{rec['policy_ending_spoken']}\", irritated at being asked again "
                        f"(\"I just told you\")")
            elif "gives the purchase date" in raw and rec.get("days_since_purchase"):
                body = (f"{third_person(raw.split('; ')[0], P) + ' and' if '; ' in raw else ''} says {P['he']} bought the "
                        f"policy {num_words(str(rec['days_since_purchase']))} days ago")
            elif "{followup}" in raw:
                lead = third_person(raw.split("; ")[0], P) if "; " in raw else "then"
                body = f"{lead}, then asks, in {P['his']} own words, a follow-up like: \"{fq[0]['ask']}\""
            else:
                body = third_person(raw.split(": ", 1)[-1] if raw.startswith("Asks: ") else raw, P)
                if raw.startswith("Calms a little; "):
                    body = "calms a little and " + third_person(raw[len("Calms a little; "):], P)
            if t.get("wrong_summary"):
                body += (f", but gets one point wrong without noticing: a figure the assistant gave (says a different "
                         f"number) or, if no figure was given, a condition (for example says it is fully covered)")
            if t.get("accepts_correction"):
                body = (f"first accepts the correction (\"Oh, okay, my mistake\"" +
                        (f", a little annoyed with {P['him']}self" if t["emotion"] in ("frustrated", "angry") else "")
                        + f"), then {body}")
        else:
            if "{answer_hint}" in raw:
                hint = fq[1]["hint"].replace("the excerpt", "the policy")
                if fq[1]["type"] == "not_stated":
                    body = f"says plainly that the policy clauses {PA['he']} has do not cover this ({hint})"
                else:
                    body = f"answers the follow-up from the policy: {hint}"
                body += ("." + quote_sections(policy, fq[1]["sections"], quoted, PA)) if policy else ""
            else:
                body = sum_insured_beat(third_person(t["what"], P), rec, P, PA)
                # 7 Dec 2026 (Priti): "reads the grace period" made the assistant recite the clause; in a normal
                # answer people just tell the customer.
                body = re.sub(r"^reads out ", "tells the customer ", body)
                body = re.sub(r"^reads(,| that| what)", r"says\1", body)
                body = re.sub(r"^reads ", "explains ", body)
                if t["act"] in ("C1", "C2", "C3", "C4"):
                    body = "makes a deliberate mistake: " + body
                    if t["act"] == "C1":
                        # gpt-oss test (4 Dec 2026): asked to answer the wrong question, the model invented a figure
                        # for it ("maternity cover starts after twelve months"); no clause backs that.
                        # Second try: told only "no figure", it said "maternity is not covered", also unbacked.
                        body += (f"; {PA['he']} only starts on that topic, in one short sentence, and says nothing about "
                                 f"what it covers or excludes, no figure, period or rule, since the quoted clauses do not "
                                 f"cover it")
                if t["turn"] == first_answer and pair:
                    # 10k run (5 Dec 2026): 216 of 1,080 S06 dialogues failed with this turn over 60 words; two
                    # policies need more room, so this turn may use up to 80 (checked in generate_dialogues.py).
                    body += (f". In all, at most about fifty-five words: one short sentence for each policy. "
                             + " ".join(f"From the {spoken_name(q['name'])} ({q['policy_type'].lower()}):"
                                        + quote_sections(q, rec["keys"], set(), PA,
                                                         part=-1 if "accident" in q["policy_type"].lower() else 0)
                                        + "." for q in pair))
                    # 7 Dec 2026: the accident policies' coverage clauses list death first and hospitalisation
                    # last (NIVA-SSB 3.1 / 3.2 b, ABHI-PAC, REL-PA 3 / 8); the answer is about the hospital bill
                    next(x for x in rec["turns"] if x["turn"] == t["turn"])["max_words"] = 70
                    t["target_words"] = 55
                elif t["turn"] == first_answer and policy:
                    fk = [k for k in FIRST_ANSWER_KEYS.get(rec["scenario"], rec["keys"]) if k in rec["keys"]]
                    focus = (freelook_focus(" ".join(policy["sections"][k]["text"] for k in fk))
                             if rec["scenario"] == "S11" else
                             FIRST_ANSWER_FOCUS.get((rec["scenario"], "B1" if t["act"] == "B1" else "other")))
                    body += f", from the {pname}." + quote_sections(policy, fk, quoted, PA, focus)
                    t["target_words"] = 28
                elif policy and not pair and t["act"] not in ("CLOSE", "GREET"):
                    left = [k for k in rec["keys"] if k not in quoted]
                    if left and first_answer and t["turn"] > first_answer and LATER_KEYS_BEAT.search(raw):
                        body += "." + quote_sections(policy, left, quoted, PA)
        if (t["speaker"] == "Agent" and CITE["on"] and t["act"] in ("A1", "A2", "A3", "B1", "B2", "B3", "B4")
                and "pushing back, so say" not in body and "without naming the section" not in body):
            # beats without quoted clauses (e.g. "holds to the clause"): after a challenge the section may be named
            body = body.rstrip(".") + f"; {PA['he']} may name the section where this is written, since {c} is pushing back"
        body = body.rstrip(".")
        if t["speaker"] == "Agent" and t.get("bc"):
            tw = t["target_words"]
            g = BC_GROUP.get(t["bc"][0].get("emotion"), "calm") if t["bc"][0]["by"] == "Customer" else None
            brng = random.Random(f"{rec['id']}|{t['turn']}|bc")
            if g is None:                                   # the assistant's backchannel in S05/S06/S11
                k = len(t["bc"])
            elif tw >= BC_SHORT_MIN:
                # 8 Dec 2026 (Priti: "use the research rate"; backchannel timing research): about one per 10-20 s of agent
                # explanation, i.e. one per 25-50 words at about 150 words a minute, unevenly spaced (IFADV mean interval
                # 14.4 s, SD 22 s). Expected count = words / U(25, 50); the fraction becomes a chance, so a 15-word turn
                # gets one about a third to half of the time. The listener's emotion only caps it (BC_LONG); never when angry.
                x = tw / brng.uniform(25, 50)
                k = min(BC_LONG.get(g, 2) + (1 if tw > 60 else 0), int(x) + (1 if brng.random() < x - int(x) else 0))
            else:
                k = 0
            rt0 = next(x for x in rec["turns"] if x["turn"] == t["turn"])
            if k == 0:
                rt0.pop("bc", None)
                t = {x: v for x, v in t.items() if x != "bc"}
        if t["speaker"] == "Agent" and t.get("bc"):
            rt0["bc"] = rt0["bc"][:k]
            if any(b["text"] == "echo" for b in rt0["bc"][:-1]):
                rt0["bc"] = [b for b in rt0["bc"] if b["text"] != "echo"] + [b for b in rt0["bc"] if b["text"] == "echo"]
            t = dict(t, bc=rt0["bc"])
        # tags before "Delivery" (pilot 7 Dec 2026: with the delivery text in between, the second tag was often dropped)
        if t["speaker"] == "Agent":
            body = vary_ack(body, ack)
        # 8 Dec 2026 (logic check): the plan's example lines say "sir"; use the address that fits the listener
        body = fix_address(body, ("ma'am" if P["he"] == "she" else "sir") if t["speaker"] == "Agent"
                           else ("ma'am" if PA["he"] == "she" else "sir"))
        beats.append(f"{head} {body}" + ("" if body.endswith(('"', "?", "!")) else ".") + tag_line(t["tags"])
                     + behaviour_line(t, c, ag, P, PA))
        # the limit generate_dialogues.py enforces (7 Dec 2026): about 1.6 times the target, at least target + 15
        rt = next(x for x in rec["turns"] if x["turn"] == t["turn"])
        rt["target_words"] = t["target_words"]
        rt.setdefault("max_words", max(round(t["target_words"] * 1.4), t["target_words"] + 8))

    n = len(turns)
    phases = [("opening", 0, 4), ("initial_discussion", 4, 6), ("main_discussion", 6, n - 5), ("wrapping_up", n - 5, n)]
    # 7 Dec 2026: the scene read "wants to know about nominee section, change process" (the mapping's document labels)
    topic = TOPICS.get(scen["id"], scen["answered_from"].lower()).replace("the caller's", P["his"]).replace("the caller", P["he"])
    if rec["plan"] in S01_DRINK:
        topic = (f"a fall at home late one evening, after a family function where {P['he']} had had a drink or two, and "
                 f"whether it counts as an accident under the policy")
    cust = [t for t in turns if t["speaker"] == "Customer"]
    e0, eN = cust[0]["emotion"], cust[-1]["emotion"]
    fa = next(t for t in turns if t["turn"] == (first_answer or 5))
    prog = {
        "opening": f"Greeting, {c}'s question about {topic}, and the last four digits of {P['his']} {rec['id_noun']}.",
        "initial_discussion": f"First answer from the {pname}: {act_words(fa['act'])}.",
        "main_discussion": (f"Follow-up \"{fq[0]['ask']}\" and {TYPE_WORDS[fq[1]['type']]}, then working through what it means for {c}."
                            if fq else f"Working through what the answer means for {c}."),
        "wrapping_up": f"Understanding check, {c}'s own summary and the close; {c} ends {eN}.",
    }
    narrative = {k: {"dialogue_beats": beats[s:e], "topic_progression": prog[k]} for k, s, e in phases}

    age = rec["customer_age"]
    pers = rec["persona"].split(",")[0]
    # 7 Dec 2026: "a thirty-five-year-old family member calling for someone, calls ..." / "She holds the policy"
    family = pers.startswith("Family member")
    pdesc = "relative of the insured person" if family else pers.lower()
    si = (f" {P['his'].capitalize()} sum insured is {rec['sum_insured_spoken']}."
          if rec.get("sum_insured_written") else "")
    agent_e = turns[0]["emo"]
    age = num_words(age)
    scene = (f"The scene is set in {rec['city']} {rec['time_of_day']}. {c}, a {age}-year-old "
             f"{pdesc}, calls the insurance policy assistant line {rec['place']}. "
             + (f"{P['he'].capitalize()} holds two policies: the {spoken_name(pair[0]['name'])}, a health policy whose policy "
                f"number ends {rec['policy_ending_spoken']}, and the {spoken_name(pair[1]['name'])}, a personal accident policy whose "
                f"policy number ends {rec['policy2_ending_spoken']}.{si} " if pair else
                (f"{P['he'].capitalize()} has the details of the family's {pname}; the last four digits of its {rec['id_noun']} are "
                 if family else f"{P['he'].capitalize()} holds the {pname}; the last four digits of {P['his']} {rec['id_noun']} are ")
                + f"{rec['policy_ending_spoken']}.{si} ")
             + (f"The policy record shows {P['his']} {rec['nominee']['relation']}, {rec['nominee']['name']}, as the nominee. "
                if rec.get("nominee") else "")
             + (f"{P['he'].capitalize()} bought the policy {num_words(str(rec['days_since_purchase']))} days ago. "
                if rec.get("days_since_purchase") else "")
             + f"{P['he'].capitalize()} wants to know about {topic}. The mood on {P['his']} side is {MOOD.get(e0, 'calm')}. "
             f"{ag}, the insurance policy assistant, answers from a quiet office with the policy wording open in front of {PA['him']}, "
             f"ready to look up the relevant clauses.")

    agent_voice_sp = re.sub(r"(\d+)-(\d+)", lambda m: "aged " + num_words(m.group(1)) + " to " + num_words(m.group(2)), rec["agent_voice"])
    s1 = [
        f"{c} is a {age}-year-old {pdesc} who speaks Indian English at a {rec['persona_pace']}; when {P['he']} first asks, {P['he']} {rec['opening_style']}.",
        f"{P['he'].capitalize()} asks practical 'what if' questions about {P['his']} own situation and sums up answers in {P['his']} own words.",
        f"Like a real caller, {P['he']} says \"mm-hmm\", \"okay\" or \"yes, yes\" while the assistant talks, and cuts in when an answer confuses, worries or annoys {P['him']}; when angry {P['he']} does not wait for the assistant to finish.",
        f"{P['his'].capitalize()} Indian English is natural, with no Hindi words, code-mixing or transliterated words; {P['he']} says the last four digits "
        f"of {P['his']} {rec['id_noun']} digit by digit, saying 'zero' and never 'oh' and never 'double' or 'triple'.",
        f"{P['his'].capitalize()} emotion on each turn is shown by the words and phrasing, never by naming it; each turn's acoustic target in the "
        f"dialogue beats is a change against {P['his']} own neutral voice (st = semitones, dB = loudness, rate = syllables per second).",
    ]
    s2 = [
        f"{ag} is the insurance policy assistant: {agent_voice_sp}; {PA['he']} speaks in a steady, unhurried way.",
        f"{PA['he'].capitalize()} states only what the quoted policy clauses say, in plain words; {PA['he']} names a section or clause number only when {c} is frustrated or angry or doubts the answer, never in a normal answer; {PA['he']} never promises an outcome the clauses do not state; "
        f"when the clauses do not cover something, {PA['he']} says so." +
        (" Where a clause gives a limit as a percentage of the sum insured, she may work out the rupee amount from the customer's sum insured."
         .replace("she", PA["he"]) if rec.get("sum_insured_written") else
         (" The customer's sum insured is not given, so limits are stated exactly as the clause words them." if rec["scenario"] in SI_SCENARIOS else "")),
        f"{PA['his'].capitalize()} Indian English is clear and plain, with no Hindi words or code-mixing; amounts use the Indian system (lakh, crore), "
        f"section numbers, when named, are read as printed; {PA['he']} asks only for the last four digits of {c}'s {rec['id_noun']}, never the full number.",
        f"{PA['he'].capitalize()} keeps to the calm, reassuring or empathetic tone set for each turn and never rises with {c}'s tone.",
        f"{PA['he'].capitalize()} keeps turns short and stops when {c} cuts in; while {c} explains, {PA['he']} may say \"mm-hmm\" or \"yes\".",
    ]

    # emotional progression from the turn plan
    mid_turns = turns[2:]          # every change after the opening question (4 Dec 2026: was turns 5 to n-5, which missed the P5 calming step at turn 4)
    steps, prev, prev_agent = [], e0, None
    for t in mid_turns:
        if t["speaker"] == "Agent":
            prev_agent = t
            continue
        if t["emotion"] != prev and prev_agent:
            act = act_words(prev_agent["act"])
            steps.append(f"after {ag} {act.split(',')[0]} ({prev_agent['emotion']}), {c} turns {t['emotion']} ({ac_short(t['emo'])})")
            prev = t["emotion"]
    middle = ("; ".join(steps) if steps else f"{c} stays {prev} while {ag} answers") + "."
    middle = middle[0].upper() + middle[1:]
    tone = ("positive" if eN in ("happy", "satisfied", "relieved") else
            "plain, neutral" if eN == "neutral" else "subdued but polite")
    emo_prog = {
        "start": {"description": f"{c} begins {e0} ({ac_short(cust[0]['emo'])}) as {P['he']} asks about {topic}. "
                                 f"{ag} is calm ({ac_short(agent_e)}) and keeps an even tone."},
        "middle": {"description": middle},
        "end": {"description": f"By the close, {c} is {eN} ({ac_short(cust[-1]['emo'])}) and thanks {ag}; {ag} closes calmly. "
                               f"The call ends on a {tone} note."},
    }
    return {"scene": scene, "narrative_flow": narrative, "character_behaviors": {"s1": s1, "s2": s2},
            "emotional_progression": emo_prog}


# ---------------------------------------------------------------- main generation
def allocate(total, mix, units_by_pattern, rng, scenario_of):
    """How many prompts each (pattern, unit) gets. Pattern totals follow the mix; inside a pattern the count is
    split evenly over the scenarios that use it, then evenly over each scenario's units (policies or pairs).
    (4 Dec 2026: was evenly over units, which gave S06, with 40 health + accident pairs, a third of all records.)"""
    alloc = {}
    pats = [p for p in mix if units_by_pattern.get(p)]
    norm = sum(mix[p] for p in pats)
    counts = {p: int(round(total * mix[p] / norm)) for p in pats}
    diff = total - sum(counts.values())
    counts[pats[0]] += diff
    def spread(n, items):
        items = items[:]
        rng.shuffle(items)
        q, r = divmod(n, len(items))
        return {x: q + (1 if i < r else 0) for i, x in enumerate(items)}
    for p in pats:
        by_sc = defaultdict(list)
        for u in units_by_pattern[p]:
            by_sc[scenario_of(u)].append(u)
        for sc, n in spread(counts[p], sorted(by_sc)).items():
            alloc.update({(p, u): k for u, k in spread(n, by_sc[sc]).items()})
    return alloc, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mapping", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapping"))
    ap.add_argument("--policies")
    ap.add_argument("--total", type=int, default=110000)
    ap.add_argument("--mix")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--agent-voice", help="fix the assistant's voice for every record, e.g. \"%s\" "
                    "(default: female or male per record, equal chance)" % AGENT_VOICES["female"])
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--out", default=os.path.join(here, "..", "scenarios_100k"))
    ap.add_argument("--part-size", type=int, default=10000,
                    help="write the scripts in sub-folders of this many (10k, 20k, ...), each a complete set with its own "
                         "metadata; uniqueness is checked over all of them. 0 = one folder")
    ap.add_argument("--question-bank", default=os.path.join(here, "..", "question_bank"))
    ap.add_argument("--scenarios", help="comma-separated scenario ids to build, e.g. S02")
    ap.add_argument("--validate")
    ap.add_argument("--record-id")
    a = ap.parse_args()

    if a.validate:
        return validate_cli(a)

    M = a.mapping
    scenarios = {s["id"]: s for s in load(M, "scenarios")}
    turns = load(M, "turns")
    plans = load(M, "plans")
    patterns = load(M, "patterns")
    voices = load(M, "voices")
    numbers = load(M, "numbers")
    emo = {e["tag"]: e for e in load(M, "emotions_spec")}

    mix = {p["id"]: p["share_pct"] for p in patterns}
    pattern_ends = {p["id"]: p["ends"] for p in patterns}
    if a.mix:
        mix = {k: float(v) for k, v in (x.split("=") for x in a.mix.split(","))}

    dry = not a.policies
    policies = [] if dry else load_policies(a.policies)
    units, skipped = units_for(list(scenarios.values()), policies, dry)
    if a.scenarios:
        keep = set(a.scenarios.split(","))
        units = [u for u in units if u["scenario"] in keep]
        skipped = [s for s in skipped if s[0] in keep]
    banks = load_question_banks(a.question_bank)

    plan_turns = defaultdict(list)
    for t in turns:
        plan_turns[t["plan"]].append(t)
    for k in plan_turns:
        plan_turns[k].sort(key=lambda t: t["turn"])
    plan_info = {p["plan"]: p for p in plans}

    # (pattern, unit) -> plans usable for that unit. A plan with a follow-up slot is usable only if the
    # unit's policy has at least one bank question with the matching answer type (else it is logged).
    plans_by_sp = defaultdict(list)
    for p in plans:
        plans_by_sp[(p["scenario"], p["pattern"])].append(p["plan"])
    units_by_pattern, usable = defaultdict(list), {}
    for i, u in enumerate(units):
        for (sid, pat), pls in plans_by_sp.items():
            if sid != u["scenario"]:
                continue
            ok = []
            for pl in pls:
                fu = plan_info[pl].get("followup")
                if dry or not fu or followup_options(banks, u, fu):
                    ok.append(pl)
                else:
                    skipped.append((sid, "+".join(u["policy_ids"]), f"plan {pl}: no '{fu}' question in the bank for this policy"))
            if ok:
                units_by_pattern[pat].append(i)
                usable[(pat, i)] = ok

    rng = random.Random(a.seed)
    alloc, pat_counts = allocate(a.total, mix, units_by_pattern, rng, lambda i: units[i]["scenario"])

    # One JSON file per dialogue, exactly like the reference script (inventory/broadband_outage_script.json):
    #   <out>/<scenario>/<id>.json         one script object (model input), the four reference keys only
    #   <out>/metadata/<scenario>_meta.json   {"records": [...]}, one per dialogue, with "file" pointing to its script
    # Parts (4 Dec 2026, Priti): one run, written as <out>/10k, <out>/20k, ... of --part-size scripts each. Each scenario's
    # scripts are dealt to the parts in turn, so every part has the same scenario mix.
    nparts = max(1, -(-a.total // a.part_size)) if a.part_size else 1
    lab = (lambda k: f"{k // 1000}k") if a.part_size and a.part_size % 1000 == 0 else str
    part_dirs = [os.path.join(a.out, lab((i + 1) * a.part_size)) for i in range(nparts)] if a.part_size else [a.out]
    dealt = Counter()
    files, first = {}, {}
    def write_rec(script, meta):
        sid = meta["scenario"]
        part = dealt[sid] % nparts
        dealt[sid] += 1
        out = part_dirs[part]
        if (part, sid) not in files:
            os.makedirs(os.path.join(out, sid), exist_ok=True)
            os.makedirs(os.path.join(out, "metadata"), exist_ok=True)
            fm = open(os.path.join(out, "metadata", f"{sid}_meta.json"), "w", encoding="utf-8")
            sc = scenarios[sid]
            fm.write('{"scenario": %s, "question": %s, "policy_type": %s, "dry_run": %s, "records": [\n' % (
                json.dumps(sid), json.dumps(sc["question"]), json.dumps(sc["policy"]), json.dumps(dry)))
            files[(part, sid)], first[(part, sid)] = fm, True
        fm = files[(part, sid)]
        meta["file"] = f"{sid}/{meta['id']}.json"
        with open(os.path.join(out, meta["file"]), "w", encoding="utf-8") as fs:
            json.dump(script, fs, ensure_ascii=False, indent=1)
        fm.write(("" if first[(part, sid)] else ",\n") + json.dumps(meta, ensure_ascii=False))
        first[(part, sid)] = False

    seen, n = set(), 0
    C = defaultdict(Counter)
    for (pat, ui), k in sorted(alloc.items()):
        u = units[ui]
        sid = u["scenario"]
        pls = usable[(pat, ui)]
        pers = personas_for(voices, sid)
        for j in range(k):
            plan = pls[(j + ui) % len(pls)]                # split evenly over this unit's usable plans
            fu_type = None if dry else plan_info[plan].get("followup")
            opts = followup_options(banks, u, fu_type)
            # Each record has its own random stream, keyed by where it sits (4 Dec 2026). With one shared stream,
            # a change to one question or policy reshuffled the names, picks and IDs of every record after it.
            rkey = f"{a.seed}|{sid}|{pat}|{'+'.join(u['policy_ids'])}|{plan}|{j}"
            rrng = random.Random(rkey)
            # The assistant's gender and name come from their own stream, so they do not shift the other picks.
            arng = random.Random(rkey + "|agent")
            # Every script must be unique (4 Dec 2026, Priti, for the 100k-110k set): no two scripts share plan, policy,
            # follow-up question, sum insured, persona, customer gender, opening style, assistant gender, customer name
            # and city. The random policy ending and mobile number are left out of the test, as they are cosmetic.
            for _try in range(200):
                agent_voice = a.agent_voice or AGENT_VOICES[arng.choice(["female", "male"])]
                persona = rrng.choice(pers)
                gender = rrng.choice(["female", "male"])
                cname = rrng.choice(MALE if gender == "male" else FEMALE)
                city = rrng.choice(CITIES)
                style = rrng.choice(OPENING_STYLES)
                ending = "".join(str(rrng.randint(0, 9)) for _ in range(4))
                mob = make_mobile(rrng) if sid in PHONE_SCENARIOS else None
                fq = rrng.choice(opts)
                si_opts = None if dry else (u["policy"].get("sum_insured_options_lakh") if sid in SI_SCENARIOS else None)
                si = rrng.choice(si_opts) if si_opts else None
                key = (plan, tuple(u["policy_ids"]), persona["persona"], gender, style, agent_voice[:6],
                       fq[0]["id"] if fq else None, si, cname, city)
                if key not in seen:
                    seen.add(key)
                    break
            else:
                sys.exit(f"could not find a unique script for {rkey} after 200 tries: too many scripts for this plan "
                         f"and policy; lower --total or add variety")
            excerpt = u["excerpt"]
            if fq:
                extra = [s for s in fq[1]["sections"] if s not in u["keys"]]
                if extra:
                    excerpt += "\n\n" + excerpt_text(u["policy"], extra)
            rec = {
                "id": "BFSI-" + hashlib.sha1(repr(key).encode()).hexdigest()[:12],
                "dry_run": dry,
                "scenario": sid, "pattern": pat, "plan": plan,
                "policy_ids": u["policy_ids"], "policy_type": u["policy_type"],
                "persona": persona["persona"], "customer_gender": gender,
                "agent_voice": agent_voice, "opening_style": style,
                "policy_ending_written": ending, "policy_ending_spoken": digits_spoken(ending),
                "excerpt": excerpt,
                "excerpt_pages": {k2: u["policy"]["sections"][k2].get("page") for k2 in
                                  (u["keys"] + ([s for s in fq[1]["sections"] if s not in u["keys"]] if fq else []))}
                                 if not dry and u.get("policy") else {},
                "language": "en-IN",
                "keys": u.get("keys", []),
            }
            agender = "female" if agent_voice.startswith("female") else "male"
            xrng = random.Random(rkey + "|detail")
            if u.get("policies"):
                e2 = "".join(str(xrng.randint(0, 9)) for _ in range(4))
                rec["policy2_ending_written"], rec["policy2_ending_spoken"] = e2, digits_spoken(e2)
                rec["excerpt_pages"] = {f"{q['policy_id']}:{k2}": q["sections"][k2].get("page") for q in u["policies"] for k2 in u["keys"]}
            if sid == "S10":
                # 7 Dec 2026: a seventy-year-old's nominee was his mother; the nominee now fits the caller's age
                pool = (["spouse", "son", "daughter"] if persona["persona"].startswith("Senior") else
                        ["spouse", "mother", "father"] if persona["persona"].startswith(("Young", "Family")) else
                        NOMINEE_RELATIONS)
                rel = xrng.choice(pool)
                rel = {"spouse": "husband" if gender == "female" else "wife"}.get(rel, rel)
                rec["nominee"] = {"relation": rel, "name": xrng.choice([x for x in (FEMALE if rel in FEMALE_RELATIONS else MALE) if x != cname])}
            if sid == "S11":
                rec["days_since_purchase"] = xrng.randint(4, 12)      # inside every free-look period in the corpus (15 or 30 days)
            ages = [int(x) for x in re.findall(r"\d+", persona["persona"])][:2] or [30, 50]
            pk = persona["persona"].split(",")[0]
            pk = next((k for k in PLACES if pk.startswith(k)), "Middle-aged policyholder")
            rec.update({
                "customer_name": cname, "customer_age": rrng.randint(ages[0], ages[1]),
                "agent_name": arng.choice([x for x in AGENT_NAMES[agender] if x != cname]),
                "city": city, "time_of_day": rrng.choice(TIMES),
                "place": rrng.choice(PLACES[pk]).format(his=pron(gender)["his"]),
            })
            # a place that implies a time of day keeps it (7 Dec 2026: "on a weekday morning ... from his flat after work")
            fit = [x for x in TIMES if ("evening" in x) == ("after work" in rec["place"])] if (
                "after work" in rec["place"] or "break at" in rec["place"]) else None
            if fit and rec["time_of_day"] not in fit:
                rec["time_of_day"] = random.Random(rkey + "|time").choice(fit)
            rec.update({
                "persona_pace": {"slower pace": "slower pace", "faster pace allowed": "brisk pace"}.get(
                    persona["attributes"].replace("Indian English, ", "").replace("Indian English", "").strip(), "medium pace"),
            })
            if mob:
                rec["mobile_written"], rec["mobile_spoken"] = mobile_forms(mob)
            if si:
                rec["sum_insured_lakh"] = si
                rec["sum_insured_written"], rec["sum_insured_spoken"] = lakh_forms(si)
            # Which ID the assistant asks the last four digits of (7 Dec 2026, Priti): varies per call.
            if u.get("policies"):
                rec["id_noun"], id_name = "policy numbers", "both of the caller's policy numbers"
            else:
                rec["id_noun"] = random.Random(rkey + "|id").choice(
                    ID_NOUNS["health" if "health" in rec["policy_type"].lower() else "other"])
                id_name = "the caller's " + rec["id_noun"]
            pt = plan_customer_errors([dict(x) for x in plan_turns[plan]], random.Random(rkey + "|customer-error"),
                                      bool(u.get("policies")), pat)
            if any(x.get("wrong_digits") for x in pt):
                wr = list(ending)
                p0 = random.Random(rkey + "|wrong").randrange(4)
                wr[p0] = random.Random(rkey + "|wrong-d").choice([d for d in "0123456789" if d != ending[p0]])
                rec["wrong_ending_written"], rec["wrong_ending_spoken"] = "".join(wr), digits_spoken("".join(wr))
            rec["turns"] = []
            for t in pt:
                e = emo[t["tag"]]
                what, act = clean_what(t["what"]).replace("{id_name}", id_name), t["act"]
                if plan in S01_DRINK:     # 9 Dec 2026: the bad news must apply to this customer's own fall
                    if t["speaker"] == "Customer" and what.startswith("Asks: "):
                        what += ("; mentions that the fall happened at home late one evening, after a family function "
                                 "where they had had a drink or two")
                    elif what.startswith("Reads, as a condition, one exclusion"):
                        what = ("Reads the exclusion in the quoted clauses for injury while under the influence of liquor "
                                "or drugs, and says plainly what it means for this fall: if it happened under the influence, "
                                "it would not be paid; never says a fall at home in general is not an accident")
                if fq:
                    what = what.replace("{followup}", f"\"{fq[0]['ask']}\"").replace("{answer_hint}", fq[1]["hint"])
                    if "{answer_hint}" in t["what"]:
                        act = fq[1]["act"]                  # B1 or B3 per question (P3); A1 / B4 unchanged
                rec["turns"].append({
                    "turn": t["turn"], "speaker": t["speaker"], "act": act, "emotion": t["tag"],
                    "what": what, "raw_what": t["what"], "emo": e,
                    "acoustics": acoustic_line(e),
                    "tts_instruction": tts_instruction(e),
                    "acoustic_check": e.get("gate", ""),
                    "b1": e.get("b1", ""),
                    **{k2: True for k2 in ("wrong_digits", "wrong_summary", "accepts_correction") if t.get(k2)},
                })
                if t["speaker"] == "Customer" and "last four digits" in t["what"]:
                    # the digits this turn must say (checked in generate_dialogues.py)
                    rec["turns"][-1]["digits_spoken"] = (
                        [rec["wrong_ending_spoken"]] if t.get("wrong_digits") else
                        [rec["policy_ending_spoken"]] + ([rec["policy2_ending_spoken"]] if rec.get("policy2_ending_spoken") else []))
            if fq:
                ask_turn = next(t["turn"] for t in pt if "{followup}" in t["what"])
                ans_turn = next(t["turn"] for t in pt if "{answer_hint}" in t["what"])
                rec["followup"] = {"question_id": fq[0]["id"], "ask": fq[0]["ask"], "answer_type": fq[1]["type"],
                                   "act": fq[1]["act"], "hint": fq[1]["hint"], "sections": fq[1]["sections"],
                                   "turn": ask_turn, "answer_turn": ans_turn}
            plan_tags(rec["turns"])
            plan_behaviour(rec["turns"], random.Random(rkey + "|behaviour"), rec["scenario"])
            rec["_pair"] = u.get("policies")
            script = build_script(rec, scenarios[sid], u.get("policy"), fq, pattern_ends)
            del rec["_pair"]
            for t in rec["turns"]:
                del t["raw_what"], t["emo"]
            write_rec(script, rec)
            n += 1
            C["pattern"][pat] += 1; C["scenario"][sid] += 1; C["plan"][plan] += 1
            C["policy"]["+".join(u["policy_ids"])] += 1; C["persona"][persona["persona"]] += 1
            C["agent_gender"][agender] += 1; C["customer_gender"][gender] += 1
            if fq:
                C["followup_question"][fq[0]["id"]] += 1; C["followup_type"][fq[1]["type"]] += 1
            if si:
                C["sum_insured_lakh"][si] += 1
            C["n_turns"][len(rec["turns"])] += 1
            for t in rec["turns"]:
                C["emotion_turns"][t["emotion"]] += 1
    for fm in files.values():
        fm.write("\n]}\n"); fm.close()

    summary = {
        "total": n, "dry_run": dry, "seed": a.seed, "mix_requested_pct": mix,
        "units": len(units), "unique_keys": len(seen),
        "by_pattern": dict(C["pattern"]), "by_plan": dict(sorted(C["plan"].items())),
        "by_scenario": dict(sorted(C["scenario"].items())),
        "by_policy": dict(C["policy"]), "by_persona": dict(C["persona"]),
        "by_agent_gender": dict(C["agent_gender"]), "by_customer_gender": dict(C["customer_gender"]),
        "by_followup_question": dict(sorted(C["followup_question"].items())),
        "by_followup_type": dict(C["followup_type"]),
        "by_sum_insured_lakh": dict(sorted(C["sum_insured_lakh"].items())),
        "emotion_turns": dict(C["emotion_turns"]),
        "files": sorted(f"{s}/ ({C['scenario'][s]} files)" for s in C["scenario"]) + sorted(f"metadata/{s}_meta.json" for s in C["scenario"]),
        "parts": {os.path.basename(d): sum(dealt[sid] // nparts + (1 if i < dealt[sid] % nparts else 0) for sid in dealt)
                  for i, d in enumerate(part_dirs)} if a.part_size else None,
        "turns_per_dialogue": dict(sorted(C["n_turns"].items())),
        "skipped": [{"scenario": s, "policy": p, "reason": r} for s, p, r in skipped],
        # Scenarios with no usable policy at all (S03, S07, S09 are out of scope: no term/endowment
        # wordings in the corpus). Their share goes to the other scenarios of the same pattern.
        "scenarios_without_policies": sorted(set(scenarios) - {u["scenario"] for u in units}) if not a.scenarios else [],
    }
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: summary[k] for k in ("total", "dry_run", "units", "unique_keys", "by_pattern", "files")}, indent=1))
    if dry:
        print("DRY RUN: policy excerpts are placeholders. Pass --policies to build real prompts.")


# ---------------------------------------------------------------- validator for the LLM reply
HINDI_WORDS = {"haan", "achha", "accha", "ji", "nahi", "theek", "hai", "kya", "bhai", "arre", "yaar", "matlab"}

def validate(rec, reply):
    errs = []
    T = reply.get("turns", [])
    if len(T) != len(rec["turns"]):
        errs.append(f"turn count {len(T)} != plan {len(rec['turns'])}")
    for got, want in zip(T, rec["turns"]):
        i = want["turn"]
        if got.get("speaker") != want["speaker"]:
            errs.append(f"turn {i}: speaker {got.get('speaker')} != {want['speaker']}")
        if got.get("emotion") != want["emotion"]:
            errs.append(f"turn {i}: emotion {got.get('emotion')} != {want['emotion']}")
        sp = got.get("spoken", "")
        if re.search(r"[0-9₹%/]", sp):
            errs.append(f"turn {i}: digits or symbols in spoken form")
        if any(ord(c) > 127 for c in sp):
            errs.append(f"turn {i}: non-ASCII characters in spoken form")
        words = set(re.findall(r"[a-z]+", sp.lower()))
        if words & HINDI_WORDS:
            errs.append(f"turn {i}: non-English words {sorted(words & HINDI_WORDS)}")
        if re.search(r"\b(double|triple) (zero|one|two|three|four|five|six|seven|eight|nine)\b", sp.lower()):
            errs.append(f"turn {i}: 'double/triple' digit form")
        if re.search(r"\boh\b", sp.lower()) and rec.get("mobile_written") and rec["mobile_written"] in got.get("written", ""):
            errs.append(f"turn {i}: 'oh' used for zero")
    if rec.get("mobile_written"):
        full = " ".join(t.get("written", "") for t in T)
        if rec["mobile_written"] in full and rec["mobile_spoken"] not in " ".join(t.get("spoken", "") for t in T):
            errs.append("mobile number spoken form does not match the given digits")
    interrupts = sum(1 for t in T if t.get("interrupts"))
    if rec["scenario"] in INTERRUPT_SCENARIOS and interrupts != 1:
        errs.append(f"expected exactly one interruption, got {interrupts}")
    if rec["scenario"] not in INTERRUPT_SCENARIOS and interrupts:
        errs.append("interruption in a scenario that does not allow it")
    return errs


def validate_cli(a):
    rec = None
    md = os.path.join(a.out, "metadata")
    for fn in sorted(os.listdir(md)):
        if fn.endswith("_meta.json"):
            with open(os.path.join(md, fn), encoding="utf-8") as f:
                rec = next((r for r in json.load(f)["records"] if r["id"] == a.record_id), None)
            if rec:
                break
    if rec is None:
        sys.exit("record id not found")
    with open(a.validate, encoding="utf-8") as f:
        reply = json.load(f)
    errs = validate(rec, reply)
    print("PASS" if not errs else "FAIL\n" + "\n".join(errs))
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main() or 0)
