#!/usr/bin/env python3
"""
Dialogue generator: turns the generated scripts into dialogues (Indian English, insurance assistant).

Input   the output of ../scenario_generation/generate_scenarios.py
          <scripts>/<scenario>/<id>.json          script (scene, narrative_flow, character_behaviors, emotional_progression)
          <scripts>/metadata/<scenario>_meta.json turn plan per script (speaker, emotion, act, policy number ending ...)
Output  in the format of inventory/broadband_outage_dialogue.json
          <out>/<scenario>/<id>.json              {"utterances": [{"speaker", "text", "kind", "emotion", "speech_rate", "pause_ms"}, ...]}
          <out>/_failed/<scenario>/<id>.json       last attempt of dialogues that failed the checks after all retries
          <out>/_review/<scenario>/<id>.json       passed the checks but not the judge after all retries: for a person
          <out>/_judge/<scenario>/<id>.json        the judge's verdict for each dialogue (also under _review/_judge/)
          <out>/report.json                       pass / review / fail per dialogue, errors, warnings, settings

What keeps the dialogue consistent with the script
  - The LLM writes only the "text" of each turn. Speaker, emotion, speech_rate and pause_ms are filled from the
    turn plan, so they cannot drift.
  - The number of turns is checked on every dialogue. For non-reasoning models (e.g. Qwen) a JSON schema with
    exactly the planned number of turns is also enforced; gpt-oss thinks before answering, so no schema is used
    there and the check alone catches a wrong count.
  - Checks on every dialogue: turn count; no digits or symbols in the text (everything is spoken); no Hindi or
    transliterated words; no "double/triple" digits, "zero" never "oh"; the policy number ending spoken digit by
    digit on the customer's policy-number turn; no acoustic terms, emotion labels, or bracketed / starred stage
    directions such as "(sigh)"; no turn over 60 words.
    Failed dialogues are generated again (new seed) up to --retries times.
  - Numbers the assistant says that do not appear in the quoted clauses (or the sum insured, or amounts worked
    out from them) fail the dialogue (a warning until 4 Dec 2026; invented figures got through that way).
  - Second stage, the judge (judge.py; off with --no-judge): the same model reads each dialogue that passed the
    checks against its script and clause text, blind, and marks every turn. A major fact error or a missed beat
    on a normal turn, a wrongly answered follow-up, or a summary that does not match sends the dialogue back to be
    generated again. Turns planned as deliberate mistakes (C1-C4) are not held against it. Minor slips and the
    facts the judge thinks are invented are kept as warnings in report.json. The judge also errs, both ways: its
    verdicts are a filter and a to-do list, not proof; a person still checks a sample.

Model (decided 4 Dec 2026): gpt-oss-120b, the shared copy on /fsx, with vLLM on two H100s (--tp 2; the weights
take 66 GiB, which leaves one GPU no room for the cache). It passed 20 of 20 on the first attempt where
Qwen2.5-7B passed 8 of 20. Run it with run_dialogues_gptoss.sbatch, which also picks two free GPUs.
Facts are not checked automatically: about 1 dialogue in 5 still has a small clause slip, so review the
dialogues against the clauses (eval_dialogues.py helps) before text-to-speech.

Backends
  --backend vllm   loads the model on the local GPU(s) with vLLM (default; needed for gpt-oss)
  --backend hf     plain Hugging Face transformers; fine for small models such as Qwen2.5-7B-Instruct, but it
                   cannot run gpt-oss-120b on one GPU (it unpacks the weights and runs out of memory)
  --backend api    any OpenAI-compatible server (--base-url)
  --backend mock   no model; fills placeholder text, to test the plumbing without a GPU

Examples
  sbatch run_dialogues_gptoss.sbatch                       # all scripts, gpt-oss-120b (the normal run)
  python3 generate_dialogues.py --per-scenario 5          # on a node with 2 free GPUs: 5 per scenario, same defaults
  python3 generate_dialogues.py --backend hf --model Qwen/Qwen2.5-7B-Instruct --tp 1   # the old Qwen route
"""
import argparse, glob, hashlib, json, os, random, re, sys, time, urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from spoken import normalize, digits_words
import judge as J

GPT_OSS = "/fsx/opensource-models/hub/models--openai--gpt-oss-120b/snapshots/b5c939de8f754692c1647ca79fbf85e8c1e70f8a"
MAX_WORDS = 60          # a turn longer than this fails (the first test had the assistant reading whole clauses aloud)
OVER_OK = 5             # up to this many words over the limit is only a warning (Priti, 5 Dec 2026)

# ---------------------------------------------------------------- fixed fields from the turn plan
def _rate_value(rate):
    """Mean of the signed percentages in the spec ("-5 to -10%" -> -7.5); uneven or reference rates count as 0."""
    if "Uneven" in rate or "Reference" in rate:
        return 0.0
    nums = [float(x) for x in re.findall(r"[+-]?\d+(?:\.\d+)?", rate)]
    return sum(nums) / len(nums) if nums else 0.0


def speech_rate(e):
    v = _rate_value(e["rate"])
    return "slow" if v <= -4 else "fast" if v >= 4 else "medium"


def pause_ms(turns, i, emo, rng):
    """Gap after turn i, set by how the next turn starts (delivery cue of its emotion). 7 Dec 2026: gaps between turns
    in phone talk cluster at 100-300 ms (Stivers et al. 2009; Heldner & Edlund 2010); the old 500 / 1000 ms made calls
    drag. A cut turn is handled in write()."""
    if i + 1 >= len(turns):
        return 500
    nxt = emo[turns[i + 1]["emotion"]]
    cue = (nxt["scope"] + " " + nxt["quality"]).lower()
    if "longer pause" in cue or "pause at turn start" in cue or "exhale" in cue:
        return rng.randrange(400, 701, 10)             # before bad news or after an upset turn
    if turns[i + 1]["emotion"] in ("frustrated", "anxious", "angry"):
        return rng.randrange(50, 151, 10)
    return rng.randrange(150, 301, 10)


# ---------------------------------------------------------------- prompt
SYSTEM = """You write realistic phone conversations between an insurance policy assistant and a customer in India. The text is read aloud by a speech synthesiser.
You follow the script exactly: one entry per planned turn, in the planned order, each turn doing what its beat says and carrying the planned emotion through its words and phrasing.
The assistant states only facts that appear in the policy clauses quoted in the script, names a section only where the beat says so, and never promises an outcome the clauses do not state. If the clauses do not cover something, the assistant says so.
Return JSON only."""

RULES = """RULES
1. Write exactly {n} turns, numbered as in the beats. Turn 1 is spoken by {first}. Speakers alternate as planned.
2. Natural Indian English only. No Hindi or any other language, no code-mixing, no transliterated words (no "haan", "achha", "ji", "na", "arre", "yaar"). Indian English usage such as "lakh", "crore" and "kindly" is fine.
3. Everything is spoken: write every number in words, never digits or symbols (no 0-9, no ₹, no %). Amounts in the Indian system ("five lakh rupees", "ten thousand rupees"), percentages as "one percent", decimals with "point". The last four digits of an ID are said digit by digit, exactly as in the beats (for example "two four zero two"); say "zero", never "oh", and never "double" or "triple".
4. Name policies and sections exactly as the beats say them (for example "section two point five two", "exclusion zero one"), and name a section only when the beat asks for it; in a normal answer, just say what the policy says.
5. Emotion tags: each turn starts with the tag given in its beat, copied exactly, in square brackets, for example "[calm]". Where the beat gives two tags, put the second one where the feeling shifts, at a sentence boundary, for example "[upset] Really? [irritated, controlled] Nobody told me that when I bought it." Two tags are never next to each other: there are always spoken words after the first tag, before the second. Use exactly the planned tags, no others, and nothing else in square or round brackets. The emotion also comes through the wording: never say the emotion's name in the spoken words, never write stage directions or acoustic terms (pitch, rate, semitones, dB).
6. Keep to the length in each beat ("Length: about N words"); real callers and assistants speak in short turns. Never more than fifty words (tags and marks not counted), unless the beat allows more. No small talk beyond the greeting. No extra topics.
7. Turns marked as a deliberate mistake are written as that mistake; the next turns react to it as planned.
8. Clause text in the beats is for reference only. Never read it out or quote it. The assistant says the one fact that answers the question, in plain words, using the spoken figures given in the beat, and never adds a figure or a promise that the clause does not contain.
9. Each turn moves the call forward. Do not repeat a point already made in an earlier turn, except in the customer's one summary turn.
10. Turn-taking marks, in curly braces, only where a beat's "Delivery" asks for them, never anywhere else:
   {{bc}} where the other person says a short backchannel ("mm-hmm") while this speaker goes on; put it at a natural break, never at the start or end of a turn. {{bc: words}} only when the beat asks for words, for example {{bc: fifty percent?}}.
   {{cut}} at the very end of a turn that is cut off: the last words are an unfinished sentence, for example "The waiting period for this is {{cut}}". The next turn then cuts in.
   {{pause}} for the silence while the assistant looks up the record, between "One moment, let me check." and what comes after.
   Hesitations ("um", "uh") are written as words, only where a beat asks for them.

Return JSON only: {{"turns": [{{"turn": 1, "text": "[tag] ..."}}, ...]}}"""


def build_messages(script, rec):
    names = {"Customer": rec["customer_name"], "Agent": rec["agent_name"]}
    beats = [b for ph in script["narrative_flow"].values() for b in ph["dialogue_beats"]]
    n = len(rec["turns"])
    plan = "\n".join(f"{t['turn']}. {names[t['speaker']]} ({'customer' if t['speaker'] == 'Customer' else 'assistant'}), emotion: {t['emotion']}"
                     for t in rec["turns"])
    user = "\n".join([
        "SCENE", script["scene"], "",
        f"CHARACTERS\n{names['Customer']} (customer):", *("- " + x for x in script["character_behaviors"]["s1"]),
        f"{names['Agent']} (insurance policy assistant):", *("- " + x for x in script["character_behaviors"]["s2"]), "",
        "EMOTIONAL PROGRESSION",
        *(f"{k.capitalize()}: {v['description']}" for k, v in script["emotional_progression"].items()), "",
        "BEATS (one per turn; the acoustic target in brackets tells you how the turn should sound, so pick words that fit it):",
        *beats, "",
        "TURN PLAN (speaker and emotion are fixed):", plan, "",
        RULES.format(n=n, first=names[rec["turns"][0]["speaker"]]),
    ])
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def schema(n):
    return {"type": "object", "required": ["turns"], "additionalProperties": False,
            "properties": {"turns": {"type": "array", "minItems": n, "maxItems": n,
                                     "items": {"type": "object", "required": ["turn", "text"], "additionalProperties": False,
                                               "properties": {"turn": {"type": "integer"},
                                                              "text": {"type": "string", "minLength": 2, "maxLength": 700}}}}}}


# ---------------------------------------------------------------- checks
HINDI = {"haan", "han", "achha", "accha", "acha", "ji", "nahi", "nahin", "theek", "thik", "hai", "kya", "bhai", "arre", "arey",
         "yaar", "matlab", "na", "bas", "chalo", "beta", "sahib", "saab", "bhaiya", "didi", "namaste", "dhanyavaad", "shukriya"}
# Any bracketed or starred text is a stage direction that TTS would read out, e.g. "(sigh)" (gpt-oss run, 4 Dec 2026).
STAGE = re.compile(r"\b(?:semitones?|decibels?|dB|F0|pitch|speech rate)\b|\([^)]*\)|\[[^\]]*\]|\*[^*]+\*", re.I)
EMO_LABEL = re.compile(r"^\s*[\(\[]?\s*(calm|reassuring|empathetic|neutral|curious|happy|confused|worried|anxious|frustrated|angry|"
                       r"disappointed|relieved|satisfied)\s*[\)\]:]", re.I)

# 8 Dec 2026: with one-word Fish tags gpt-oss echoed the tag in the words ("One second, I'm upset.", "I understand your
# frustration."). The feeling must come through the wording, never its name.
FEELING_NAMES = re.compile(r"\b(upset|upsetting|frustrat\w*|irritat\w*|angry|anger|disappoint\w*|anxious|anxiety|scared|nervous|doubtful|"
                           r"resigned|hopeful|relaxed|uncertain|unsure|confused|worried)\b", re.I)


# 8 Dec 2026 (Priti, complaint-language research): real complaints repeat the fact, not the adjective; none of these
# was attested in the calls read (question_bank/complaint_escalation_language_research_2026-12-08.md, section 5)
HEATED_WORDS = re.compile(r"\b(absurd|unacceptable|ridiculous|outrageous|nonsense|pathetic|disgusting|shameful|"
                          r"completely unfair|totally unfair|I demand|I insist|cheat\w*|fraud\w*|scam\w*)\b", re.I)


def heated_words(text):
    return sorted({m.group(0).lower() for m in HEATED_WORDS.finditer(plain(text))})


ACK_OPENERS = re.compile(r"\b(I understand|I can see|I hear you|I know (?:this|that)|I completely get|I see what you mean|"
                         r"that(?:'s| is) (?:completely |quite )?(?:understandable|fair|a fair|a real)|anyone would|"
                         r"that must be|that makes (?:complete )?sense|I'?m sorry)\b[^.,!?]*", re.I)


def repeated_ack(text, earlier):
    """9 Dec 2026 (Priti): the assistant's acknowledgement must not repeat within a call, and "I understand" is said
    at most once. Returns a problem string or ""."""
    y = plain(text).lower()
    before = " ".join(plain(e).lower() for e in earlier)
    if "i understand" in y and "i understand" in before:
        return "\"I understand\" was already said in this call; acknowledge in other words"
    for m in ACK_OPENERS.finditer(y):
        phrase = re.sub(r"\s+", " ", m.group(0).strip())
        if len(phrase.split()) >= 3 and phrase in before:
            return f"the acknowledgement \"{phrase}\" was already used in this call; use different words"
    return ""


def named_feelings(text, tags=()):
    """Feeling words spoken in a turn: the fixed list above plus the turn's own tags ("Still happy." under [happy])."""
    y = plain(text)
    found = {m.group(0).lower() for m in FEELING_NAMES.finditer(y)}
    found |= {g for g in tags if re.search(rf"\b{re.escape(g)}\b", y, re.I)}
    return sorted(found)


ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                   "fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
SCALE = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lakhs": 100000, "crore": 10000000, "crores": 10000000}


def spoken_numbers(text):
    """Integers said in words ('ten thousand', 'five lakh', 'twenty-four'). Runs of three or more single digits
    (a policy or phone number said digit by digit) are skipped."""
    toks = re.findall(r"[a-z]+|[;,.!?:]", text.lower().replace("-", " "))
    runs, cur = [], []
    for w in toks:
        if w in ONES or w in TENS or w in SCALE or (w == "and" and cur):
            cur.append(w)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    out = []
    for r in runs:
        r = [w for w in r if w != "and"]
        while r and r[0] in SCALE:
            r = r[1:]
        if not r:
            continue
        if len(r) >= 3 and all(w in ONES and ONES[w] < 10 for w in r):
            continue
        total, cur_v = 0, 0
        for w in r:
            if w in ONES:
                cur_v += ONES[w]
            elif w in TENS:
                cur_v += TENS[w]
            elif SCALE[w] == 100:
                cur_v = max(cur_v, 1) * 100
            else:
                total += max(cur_v, 1) * SCALE[w]; cur_v = 0
        out.append(total + cur_v)
    return [x for x in out if x > 10]               # small counts ("one question", "two options") are not checked


def allowed_numbers(script, rec, said=""):
    """Numbers the assistant may say: those in the beats (clause text, figures, plan facts) and the scene, what the
    customer has said so far, "one", and month/year equivalents (twenty-four months = two years). Turn labels and
    acoustic targets are left out (until 4 Dec 2026 the whole script counted, so almost any small number passed)."""
    beats = [J.strip_target(b) for ph in script["narrative_flow"].values() for b in ph["dialogue_beats"]]
    txt = " ".join(re.sub(r"^Turn \d+:", "", b) for b in beats) + " " + script["scene"] + " " + said
    nums = set(spoken_numbers(txt)) | {1}
    for m in re.findall(r"\d[\d,]*(?:\.\d+)?", txt):
        try:
            v = float(m.replace(",", ""))
        except ValueError:
            continue
        nums.add(int(v)) if v == int(v) else None
    for k in list(nums):
        if 0 < k <= 1200 and k % 12 == 0:
            nums.add(k // 12)                             # months -> years
        if 0 < k <= 100:
            nums.add(k * 12)                              # years -> months
    si = (rec.get("sum_insured_lakh") or 0) * 100000
    if si:
        nums.add(si)
        for p in list(nums):
            if 0 < p <= 100:
                nums.add(int(si * p / 100))              # percentage of the sum insured, worked out
    for k in list(nums):
        if k >= 100000 and k % 100000 == 0:
            nums.add(k // 100000)                         # "five lakh" also parses as 500000; keep both
    return nums


PLAIN = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2013": "-", "\u2014": ", ", "\u2018": "'", "\u2019": "'",
                       "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u00a0": " ", "\u202f": " "})
TAG = re.compile(r"\[([^\]]*)\]\s*")


MARK = re.compile(r"\s*\{\s*(bc|cut|pause)\s*(?::\s*([^}]*))?\}\s*", re.I)    # turn-taking marks (7 Dec 2026)


def plain(x):
    """The spoken words without the inline emotion tags and turn-taking marks."""
    return re.sub(r"\s{2,}", " ", MARK.sub(" ", TAG.sub("", x))).strip()


def marks(x):
    return [m.group(1).lower() for m in MARK.finditer(x)]


SETUP = re.compile(r"\b(i have (it|your policy|both policies)|let me check|thank you|give me a minute|one moment)\b", re.I)


def complete_thought(before):
    """8 Dec 2026 (Priti): a backchannel comes only after a sentence the listener can take in: it ends with . ? or !,
    has at least four words and is not a set phrase ("I have your policy here.")."""
    b = re.sub(r"\[[^\]]*\]|\{[^}]*\}", " ", before).strip()
    if not b or b[-1] not in ".?!":
        return False
    last = re.split(r"(?<=[.?!])\s+", b)[-1]
    return len(last.split()) >= 4 and not SETUP.search(last)


def fix_marks(x, t):
    """Make the marks match the plan where that is safe: drop marks the plan does not have, and add a missing {bc}
    at the sentence or comma break nearest the middle. Returns (text, notes). A missing {cut} or {pause} cannot be
    added (the words around it matter), so the check fails those."""
    notes = []
    # pilot 7 Dec 2026: a planned tag written in curly braces ("{disappointed, quiet, sighing}") is a tag
    for g in t.get("tags") or []:
        x = re.sub(r"\{\s*" + re.escape(g) + r"\s*[}\]]", f"[{g}]", x)
    x = drop_repeated_tags(x, t.get("tags"))
    # pilot 7 Dec 2026: a hesitation written as a mark ("{uh}") is just a word
    x = re.sub(r"[{\[]\s*(um+|uh+|er+|hmm+|ah+)\s*[}\]]", lambda m: m.group(1) + ",", x, flags=re.I)
    # a {bc} at the very start or end has nowhere to go: drop it and place it again below
    x = re.sub(r"^((?:\s*\[[^\]]*\])*)\s*\{\s*bc[^}]*\}", r"\1", x)
    x2 = re.sub(r"\{\s*bc[^}]*\}\s*((?:\{\s*cut\s*\}\s*)?)$", r"\1", x.strip())
    if x2 != x.strip():
        notes.append("{bc} at the start or end moved")
        x = x2
    want_bc = len(t.get("bc", []))
    allowed = {"bc"} if want_bc else set()
    allowed |= {"cut"} if t.get("cut") else set()
    allowed |= {"pause"} if t.get("lookup") else set()
    def drop(m):
        if m.group(1).lower() in allowed:
            return m.group(0)
        notes.append(f"unplanned {{{m.group(1).lower()}}} removed")
        return " "
    x = MARK.sub(drop, x).strip()
    # the second planned tag left out: put it at the first sentence break after a few words (pilot 7 Dec 2026)
    tg = t.get("tags") or []
    got = [g.strip() for g in TAG.findall(x)]
    if len(tg) == 2 and got == tg[:1]:
        head = TAG.match(x.lstrip())
        x = x.lstrip()
        rest = x[head.end():] if head else x
        end = len(re.sub(r"\s*\{\s*cut\s*\}\s*$", "", rest))
        spots = [m.end() for m in re.finditer(r"[.?!,](?=\s+[^\s{])|[.?!,](?=\s+\{\s*bc)", rest[:end])
                 if len(rest[:m.end()].split()) >= 2 and rest[:m.end()].count("{") == rest[:m.end()].count("}")]
        sent = [p for p in spots if rest[p - 1] in ".?!"]
        if spots:
            k = (sent or spots)[0]
            x = x[:head.end() if head else 0] + rest[:k] + f" [{tg[1]}]" + rest[k:]
            notes.append("second tag added")
    bcs = [m for m in MARK.finditer(x) if m.group(1).lower() == "bc"]
    for m in reversed(bcs[want_bc:]):                       # more than planned: keep the first ones
        x = x[:m.start()] + " " + x[m.end():]
        notes.append("extra {bc} removed")
    # missing {bc}: spread them evenly over the spoken part (after any {pause}, before a final {cut})
    while len([m for m in MARK.finditer(x) if m.group(1).lower() == "bc"]) < want_bc:
        body = x.split("{pause}")[-1] if "{pause}" in x else x
        off = len(x) - len(body)
        end = len(body.split("{cut}")[0].rstrip())
        spots = [m.end() + off for m in re.finditer(r"[.?!](?=\s+(?:\[[^\]]*\]\s*)?[A-Za-z])", body[:end])
                 if complete_thought(body[:m.end()]) and "{" not in body[m.end():m.end() + 3]
                 and "}" not in body[max(0, m.end() - 3):m.end()]
                 and body[:m.end()].count("[") == body[:m.end()].count("]")]          # never inside a tag
        if not spots:
            break
        have = [m.start() for m in MARK.finditer(x) if m.group(1).lower() == "bc"]
        targets = [off + end * (i + 1) / (want_bc + 1) for i in range(want_bc)]
        # the target point furthest from any existing {bc}, then the break nearest to it
        aim = max(targets, key=lambda p: min([abs(p - h) for h in have] or [1e9]))
        k = min(spots, key=lambda p: abs(p - aim))
        x = x[:k] + " {bc}" + x[k:]
        notes.append("{bc} added")
    return re.sub(r"[ \t]{2,}", " ", x).strip(), notes


def drop_repeated_tags(x, planned):
    """A planned tag written again later in the same turn ("[relieved, exhaling] ... [relieved, exhaling] ...") is
    removed: the voice does not change, so it is not an error (Priti, 5 Dec 2026). Missing or other tags still fail."""
    if not planned:
        return x
    seen, out, pos = [], [], 0
    for m in TAG.finditer(x):
        tag = m.group(1).strip()
        if tag in seen and planned.count(tag) <= seen.count(tag):
            out.append(x[pos:m.start()])
            pos = m.end()
            continue
        seen.append(tag)
    out.append(x[pos:])
    return "".join(out).replace("  ", " ").strip()


MAX_STRETCH = 10**6      # 8 Dec 2026 (Priti): no backchannels inside a turn, so the 15-word stretch rule is retired


def check(texts, rec, script):
    errs, warns = [], []
    T = rec["turns"]
    if len(texts) != len(T):
        errs.append(f"turn count {len(texts)} != plan {len(T)}")
    ending = rec["policy_ending_spoken"].replace("ending ", "")
    for i, (t, x) in enumerate(zip(T, texts), 1):
        mk = marks(x)
        for m in re.finditer(r"\{\s*bc[^}]*\}", x):
            if not complete_thought(x[:m.start()]):
                errs.append(f"turn {i}: backchannel is not after a complete sentence the listener can take in")
                break
        if t["speaker"] == "Agent":
            # 7 Dec 2026 late (Priti): the agent never talks more than about 15 words without a sound from the customer
            # (a backchannel or the lookup silence breaks the stretch)
            longest = max(len(plain(seg).split()) for seg in re.split(r"\{[^}]*\}", x))
            if longest > MAX_STRETCH:
                errs.append(f"turn {i}: {longest} words in a row without a sound from the customer (keep each stretch under about 15)")
        if t.get("cut") and not re.search(r"\{\s*cut\s*\}\s*$", x):
            errs.append(f"turn {i}: planned to be cut off, but does not end with {{cut}}")
        if t.get("lookup"):
            if mk.count("pause") != 1:
                errs.append(f"turn {i}: needs exactly one {{pause}} for the lookup")
            elif re.match(r"^\s*(\[[^\]]*\]\s*)*\{", x) or not plain(x.split("{pause}")[1] if "{pause}" in x else "x"):
                errs.append(f"turn {i}: {{pause}} at the start or end of the turn")
        if re.match(r"^\s*(\[[^\]]*\]\s*)*\{\s*bc", x) or re.search(r"\{\s*bc[^}]*\}\s*(\{\s*cut\s*\}\s*)?$", x):
            errs.append(f"turn {i}: {{bc}} at the start or end of the turn")
        for m in MARK.finditer(x):
            if m.group(2) and len(m.group(2).split()) > 4:
                errs.append(f"turn {i}: backchannel too long: {m.group(2)!r}")
        counted = plain(x.split("{pause}", 1)[1]) if t.get("lookup") and "{pause}" in x else None   # the lookup words
        # ("Thank you. One moment, let me check.") are not counted in the length
        if not x.strip():
            errs.append(f"turn {i}: empty")
            continue
        if t.get("tags") is not None:              # scripts from 4 Dec 2026 on plan inline emotion tags
            got = [g.strip() for g in TAG.findall(x)]
            if got != t["tags"]:
                errs.append(f"turn {i}: emotion tags {got} != planned {t['tags']}")
            elif not x.lstrip().startswith("["):
                errs.append(f"turn {i}: does not start with its emotion tag")
            elif len(t["tags"]) == 2 and not plain(x.split("[" + t["tags"][1] + "]")[0]):
                errs.append(f"turn {i}: the two tags have no words between them")
            x = plain(x)
        if re.search(r"[0-9₹%/#@]", x):
            errs.append(f"turn {i}: digits or symbols in the text")
        words = set(re.findall(r"[a-z]+", x.lower()))
        if words & HINDI:
            errs.append(f"turn {i}: non-English words {sorted(words & HINDI)}")
        if re.search(r"\b(double|triple) (zero|one|two|three|four|five|six|seven|eight|nine)\b", x.lower()):
            errs.append(f"turn {i}: 'double/triple' digit form")
        if re.search(r"\boh\b(?=[ ,]+(zero|one|two|three|four|five|six|seven|eight|nine)\b)|"
                     r"\b(zero|one|two|three|four|five|six|seven|eight|nine)[ ,]+oh\b", x.lower()):
            errs.append(f"turn {i}: 'oh' used for zero")
        if (t.get("tags") or [""])[0] == "sighing" and not re.match(r"^\s*\[sighing\]\s*Haah,", texts[i - 1]):
            errs.append(f"turn {i}: [sighing] must be followed by the written exhale \"Haah,\"")
        # 8 Dec 2026 (Priti): the agent may name the customer's feeling ("I understand your frustration"); the customer
        # never announces their own ("I'm upset")
        if t["speaker"] == "Customer" and named_feelings(x, t.get("tags") or []):
            errs.append(f"turn {i}: names a feeling in the spoken words {named_feelings(x, t.get('tags') or [])}; show it through the wording instead")
        if t["speaker"] == "Agent":
            rep = repeated_ack(x, [texts[k] for k in range(i - 1) if T[k]["speaker"] == "Agent"])
            if rep:
                errs.append(f"turn {i}: {rep}")
        if t["speaker"] == "Customer" and heated_words(x):
            errs.append(f"turn {i}: judgement words {heated_words(x)}; repeat the fact instead")
        if STAGE.search(x) or EMO_LABEL.search(x) or re.search(r"[{}]", x):
            errs.append(f"turn {i}: stage direction, acoustic term or emotion label in the text")
        lim = t.get("max_words", MAX_WORDS)        # 80 for the two-policy answer in S06 (5 Dec 2026)
        n = len((counted if counted is not None else x).split())
        if n > lim + OVER_OK:
            errs.append(f"turn {i}: {n} words (limit {lim}); a clause was probably read out")
        elif n > lim:
            warns.append(f"turn {i}: {n} words, {n - lim} over the limit of {lim} (allowed)")
        # the lookup words before {pause} and the "I have your policy here" after it are not part of the answer (7 Dec 2026)
        body = re.sub(r"^[^.!?]*(here|now|it now)[.!?]\s*", "", counted.strip()) if counted is not None else x
        if len(re.findall(r"[.!?]+(\s|$)", body.strip())) > 4:
            warns.append(f"turn {i}: more than three sentences")
        if t["speaker"] == "Agent":
            said = " ".join(y for u, y in zip(T[:i - 1], texts) if u["speaker"] == "Customer")
            odd = [v for v in spoken_numbers(x) if v not in allowed_numbers(script, rec, said)]
            if odd:
                errs.append(f"turn {i}: numbers not found in the quoted clauses {odd}")
    # the customer's ID digits (7 Dec 2026: "the last four digits of ..."; older scripts: "policy number ending")
    for i, (t, x) in enumerate(zip(T, texts), 1):
        if "digits_spoken" in t:                    # scripts from 7 Dec 2026: every turn that gives ID digits (a planned
            said = " ".join(re.sub(r"[^a-z ]", " ", plain(x).lower()).split())        # wrong set included)
            for e in t["digits_spoken"]:
                if " ".join(e.split()) not in said:
                    errs.append(f"turn {i}: last four digits not said digit by digit as \"{e}\"")
    pn = next((i for i, t in enumerate(T) if t["speaker"] == "Customer" and
               ("last four digits" in t["what"].lower() or "policy number" in t["what"].lower())), None)
    if any("digits_spoken" in t for t in T):
        pn = None
    if pn is not None and pn < len(texts):
        said = " ".join(re.sub(r"[^a-z ]", " ", plain(texts[pn]).lower()).split())
        for e in [ending] + ([rec["policy2_ending_spoken"]] if rec.get("policy2_ending_spoken") else []):
            if " ".join(e.replace("ending ", "").split()) not in said:
                errs.append(f"turn {pn + 1}: last four digits not said digit by digit as \"{e}\"")
    return errs, warns


def parse(raw, n):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", raw, re.S)
        if not m:
            return None
        try:
            d = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
    turns = d.get("turns") if isinstance(d, dict) else None
    if not isinstance(turns, list):
        return None
    return [str(t.get("text", "")).strip() if isinstance(t, dict) else "" for t in turns]


# ---------------------------------------------------------------- backends
def final_answer(text):
    """gpt-oss writes its reasoning first, then the answer after the "final" channel marker; other models just answer."""
    for marker in ("<|channel|>final<|message|>", "assistantfinal"):
        if marker in text:
            text = text.rsplit(marker, 1)[1]
    if "</think>" in text:                             # Qwen3 and similar: thinking inside <think>...</think>
        text = text.rsplit("</think>", 1)[1]
    for end in ("<|return|>", "<|end|>", "<|eot_id|>", "<end_of_turn>", "<|im_end|>"):
        text = text.replace(end, "")
    return text.strip()


def is_reasoning_model(path):
    try:
        cfg = json.load(open(os.path.join(path, "config.json")))
        return cfg.get("model_type") == "gpt_oss"
    except (OSError, ValueError):
        return "gpt-oss" in path


class HFBackend:
    """Plain Hugging Face transformers: loads the model on the local GPU(s) and generates one dialogue at a time."""
    def __init__(self, a):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch, self.a = torch, a
        free = []
        for i in range(torch.cuda.device_count()):
            f, t = torch.cuda.mem_get_info(i)
            free.append(f)
            print(f"GPU {i}: {f / 2**30:.0f} of {t / 2**30:.0f} GiB free" + ("  <- in use by another process" if f < 0.8 * t else ""))
        if not free:
            sys.exit("no GPU visible: run this on a GPU node (see the srun command)")
        # only place the model on GPUs that are actually free, leaving headroom for generation
        max_mem = {i: f"{int(f / 2**30) - 6}GiB" for i, f in enumerate(free) if f / 2**30 > 20}
        self.tok = AutoTokenizer.from_pretrained(a.model)
        self.model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype="auto", device_map="auto", max_memory=max_mem)
        self.model.eval()

    def _final(self, text):
        return final_answer(text)

    def generate(self, jobs, seed, effort=None, temperature=None, structured=True):
        out = []
        for k, j in enumerate(jobs):
            self.torch.manual_seed(seed + k)
            ids = self.tok.apply_chat_template(j["messages"], add_generation_prompt=True, return_tensors="pt",
                                               reasoning_effort=effort or self.a.reasoning_effort)
            if hasattr(ids, "input_ids"):
                ids = ids["input_ids"]                  # transformers 5.x returns a BatchEncoding
            ids = ids.to(self.model.device)
            with self.torch.no_grad():
                gen = self.model.generate(ids, max_new_tokens=self.a.max_tokens, do_sample=True,
                                          temperature=temperature or self.a.temperature, top_p=0.9)
            out.append(self._final(self.tok.decode(gen[0, ids.shape[1]:], skip_special_tokens=False)))
            print(f"  {k + 1}/{len(jobs)} {j['file']}", flush=True)
        return out


class VLLMBackend:
    def __init__(self, a):
        from vllm import LLM
        self.llm = LLM(model=a.model, tensor_parallel_size=a.tp, max_model_len=a.max_model_len,
                       gpu_memory_utilization=a.gpu_mem, seed=a.seed)
        self.tok = self.llm.get_tokenizer()
        self.a = a
        # gpt-oss thinks before answering: a JSON schema would constrain the thinking too, so it is not used;
        # the answer is cut out after the "final" marker and the checks catch a wrong turn count.
        self.reasoning = is_reasoning_model(a.model)

    def _params(self, n, seed, temperature=None, structured=True):
        from vllm import SamplingParams
        kw = dict(temperature=temperature or self.a.temperature, top_p=0.9, max_tokens=self.a.max_tokens, seed=seed)
        if self.reasoning or not structured:
            return SamplingParams(skip_special_tokens=False, **kw)
        js = schema(n)
        try:                                             # vLLM >= 0.10
            from vllm.sampling_params import StructuredOutputsParams
            return SamplingParams(structured_outputs=StructuredOutputsParams(json=js), **kw)
        except ImportError:
            pass
        try:                                             # vLLM 0.6 - 0.9
            from vllm.sampling_params import GuidedDecodingParams
            return SamplingParams(guided_decoding=GuidedDecodingParams(json=js), **kw)
        except ImportError:
            return SamplingParams(**kw)                  # no structured output: the checks still catch bad counts

    def generate(self, jobs, seed, effort=None, temperature=None, structured=True):
        prompts = [self.tok.apply_chat_template(j["messages"], tokenize=False, add_generation_prompt=True,
                                                reasoning_effort=effort or self.a.reasoning_effort) for j in jobs]
        params = [self._params(len(j["rec"]["turns"]), seed + k, temperature, structured) for k, j in enumerate(jobs)]
        outs = self.llm.generate(prompts, params)
        return [final_answer(o.outputs[0].text) for o in outs]


class APIBackend:
    def __init__(self, a):
        self.a = a

    def _one(self, j, seed, effort=None, temperature=None, structured=True):
        body = {"model": self.a.model, "messages": j["messages"], "temperature": temperature or self.a.temperature,
                "top_p": 0.9, "max_tokens": self.a.max_tokens, "seed": seed,
                "reasoning_effort": effort or self.a.reasoning_effort}
        if structured:
            body["response_format"] = {"type": "json_schema",
                                       "json_schema": {"name": "dialogue", "schema": schema(len(j["rec"]["turns"]))}}
        req = urllib.request.Request(self.a.base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=600) as r:
                    c = json.load(r)["choices"][0]
                    if c["message"].get("content") is None:     # e.g. the thinking used up max_tokens
                        return "ERROR: empty answer (finish_reason %s)" % c.get("finish_reason")
                    return c["message"]["content"]
            except Exception as e:                       # network or server error: wait and try again
                err = e
                time.sleep(2 * (attempt + 1))
        return "ERROR: " + str(err)

    def generate(self, jobs, seed, effort=None, temperature=None, structured=True):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(self.a.workers) as ex:
            return list(ex.map(lambda kj: final_answer(self._one(kj[1], seed + kj[0], effort, temperature, structured)),
                               enumerate(jobs)))


class FileBackend:
    """No model: reads written dialogues from --responses DIR/<scenario>/<id>.json ({"turns": [{"turn", "text"}]}),
    e.g. hand-written ones (7 Dec 2026 test), and puts them through the same checks and turn-to-utterance mapping."""
    def __init__(self, a):
        self.dir = a.responses

    def generate(self, jobs, seed, effort=None, temperature=None, structured=True):
        out = []
        for j in jobs:
            p = os.path.join(self.dir, j["file"])
            out.append(open(p, encoding="utf-8").read() if os.path.exists(p) else "")
        return out


class MockBackend:
    """No model: placeholder text that passes the checks, to test the plumbing."""
    def __init__(self, a):
        pass

    def generate(self, jobs, seed, effort=None, temperature=None, structured=True):
        out = []
        for j in jobs:
            rec, ending = j["rec"], j["rec"]["policy_ending_spoken"].replace("ending ", "")
            def line(t):
                tg = t.get("tags", [])
                x = ("It is " + " and ".join(t["digits_spoken"]) + "." if "digits_spoken" in t else
                     f"It is {ending}" + (f" and {rec['policy2_ending_spoken']}." if rec.get("policy2_ending_spoken") else ".") if "last four digits" in t["what"].lower() and t["speaker"] == "Customer"
                     else "Placeholder line, with a few more words, and then some more.")
                if t.get("lookup"):
                    x = "Thank you. One moment, let me check. {pause} Okay, I have it. " + x
                x = (f"[{tg[0]}] " if tg else "") + x + (f" [{tg[1]}] And more words here." if len(tg) > 1 else "")
                return x + (" And the next part is {cut}" if t.get("cut") else "")
            out.append(json.dumps({"turns": [{"turn": t["turn"], "text": line(t)} for t in rec["turns"]]}))
        return out


ONES_W = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scripts", default=os.path.join(HERE, "..", "Generated_Scenarios_10k"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "Generated_Dialogues_10k"))
    ap.add_argument("--mapping", default=os.path.join(HERE, "..", "scenario_generation", "mapping"))
    ap.add_argument("--scenarios", help="comma-separated, e.g. S02,S04 (default: all found)")
    ap.add_argument("--limit", type=int, help="only the first N scripts (for a test run)")
    ap.add_argument("--per-scenario", type=int, help="only the first N scripts of each scenario (for a test run)")
    ap.add_argument("--responses", help="for --backend file: folder of written dialogues, <scenario>/<id>.json")
    ap.add_argument("--plans", help="only these kinds of call, e.g. P1,P7 (10 Dec 2026)")
    ap.add_argument("--files", help="only these scripts: a JSON list of <scenario>/<id>.json")
    ap.add_argument("--backend", choices=["hf", "vllm", "api", "mock", "file"], default="vllm",
                    help="vllm (default, needed for gpt-oss); hf = plain transformers, small models only; api; mock")
    ap.add_argument("--model", default=GPT_OSS,
                    help="model folder or Hugging Face id (default: the shared gpt-oss-120b)")
    ap.add_argument("--reasoning-effort", default="low", help="gpt-oss only: low / medium / high thinking before answering")
    ap.add_argument("--base-url", default="http://localhost:8000/v1", help="for --backend api")
    ap.add_argument("--workers", type=int, default=16, help="parallel requests for --backend api")
    ap.add_argument("--tp", type=int, default=2, help="GPUs per model for --backend vllm (gpt-oss-120b needs 2)")
    ap.add_argument("--gpu-mem", type=float, default=0.85)
    ap.add_argument("--max-model-len", type=int, default=16384)
    ap.add_argument("--max-tokens", type=int, default=8000, help="includes gpt-oss's thinking before the answer")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--retries", type=int, default=3, help="extra attempts for dialogues that fail the checks")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--overwrite", action="store_true", help="redo every dialogue, including ones already done")
    ap.add_argument("--retry-failed", action="store_true",
                    help="on a rerun, try again the dialogues that ended in _review/ or _failed/ (default: skip them)")
    ap.add_argument("--split", action="store_true",
                    help="split generation (split_turns.py): code writes the fixed turns and the structure, the model one turn's content at a time")
    ap.add_argument("--agent-effort", default="medium", help="with --split: gpt-oss thinking effort for the assistant's turns")
    ap.add_argument("--turn-retries", type=int, default=3, help="with --split: rewrites of a turn that fails its checks")
    ap.add_argument("--no-judge", action="store_true",
                    help="skip the second stage (the model judges each dialogue against its script and clauses)")
    ap.add_argument("--judge-effort", default="medium", help="gpt-oss thinking effort for the judge")
    ap.add_argument("--batch-size", type=int, default=100,
                    help="scripts per batch: each batch is generated, checked, judged and retried, then saved with "
                         "report.json before the next starts, so a stopped run loses at most one batch")
    ap.add_argument("--shard", help="I/N: do only part I of N (0 to N-1), so N copies of the model can share the scripts; "
                         "each part writes report_shardI-of-N.json in --out (python3 progress.py --out DIR adds them up)")
    a = ap.parse_args()
    shard = tuple(int(x) for x in a.shard.split("/")) if a.shard else None
    if shard and not 0 <= shard[0] < shard[1]:
        sys.exit("--shard must be I/N with 0 <= I < N")
    a.report_name = f"report_shard{shard[0]}-of-{shard[1]}.json" if shard else "report.json"

    emo = {e["tag"]: e for e in json.load(open(os.path.join(a.mapping, "emotions_spec.json"), encoding="utf-8"))}
    meta = {}
    for fn in sorted(glob.glob(os.path.join(a.scripts, "metadata", "*_meta.json"))):
        for r in json.load(open(fn, encoding="utf-8"))["records"]:
            meta[r["file"]] = r
    keep = set(a.scenarios.split(",")) if a.scenarios else None
    finished = {}       # from every report in --out, so a rerun with a different --shard still skips finished dialogues
    for rp in glob.glob(os.path.join(a.out, "report*.json")):
        finished.update({f: v["status"] for f, v in json.load(open(rp, encoding="utf-8")).get("dialogues", {}).items()})
    jobs = []
    for f, rec in sorted(meta.items()):
        if keep and rec["scenario"] not in keep:
            continue
        if shard and int(hashlib.md5(f.encode()).hexdigest(), 16) % shard[1] != shard[0]:
            continue
        dst = os.path.join(a.out, f)
        if not a.overwrite and (os.path.exists(dst) or (finished.get(f) in ("review", "fail") and not a.retry_failed)):
            continue
        jobs.append({"file": f, "rec": rec})       # script and prompt are read per batch (110k scripts, 4 Dec 2026)
    if a.plans:
        kinds = set(a.plans.split(","))
        jobs = [j for j in jobs if j["rec"]["plan"].split("-")[1] in kinds]
    if a.files:
        want = set(json.load(open(a.files)))
        jobs = [j for j in jobs if j["file"] in want]
    jobs.sort(key=lambda j: hashlib.md5(j["file"].encode()).hexdigest())     # 10 Dec 2026: every batch mixes all scenarios, so a sample can be read early
    if a.per_scenario:
        # N per scenario, spread over the plans first (one per plan, then a second per plan, ...)
        picked = []
        for sid in sorted({j["rec"]["scenario"] for j in jobs}):
            by_plan = {}
            for j in jobs:
                if j["rec"]["scenario"] == sid:
                    by_plan.setdefault(j["rec"]["plan"], []).append(j)
            order = [g[i] for i in range(max(map(len, by_plan.values()))) for g in by_plan.values() if i < len(g)]
            picked += order[:a.per_scenario]
        jobs = picked
    if a.limit:
        jobs = jobs[:a.limit]
    if not jobs:
        sys.exit("no scripts to do: all are done (check --scripts, --scenarios; --retry-failed redoes _review/ and _failed/, --overwrite redoes all)")
    print(f"{len(jobs)} scripts -> {a.out} with {a.backend} ({a.model})")

    backend = {"hf": HFBackend, "vllm": VLLMBackend, "api": APIBackend, "mock": MockBackend, "file": FileBackend}[a.backend](a)
    if a.split:
        from split_turns import SplitBackend
        backend = SplitBackend(backend, a)
        print("split generation: fixed turns and structure by code, one turn's content per model call")
    use_judge = not a.no_judge and a.backend not in ("mock", "file")
    nb = (len(jobs) + a.batch_size - 1) // a.batch_size
    t0 = time.time()
    for b in range(nb):
        batch = jobs[b * a.batch_size:(b + 1) * a.batch_size]
        print(f"batch {b + 1} of {nb}: {len(batch)} scripts", flush=True)
        for j in batch:
            j["script"] = json.load(open(os.path.join(a.scripts, j["file"]), encoding="utf-8"))
            j["messages"] = build_messages(j["script"], j["rec"])
        report = run_batch(batch, backend, a, emo, use_judge)
        st = save_report(a, report)
        for j in batch:
            j.clear()                               # free the batch's scripts and outputs
        print(f"batch {b + 1} of {nb} saved; so far {st['pass']} passed, {st['review']} for review, {st['fail']} failed "
              f"({(time.time() - t0) / 60:.1f} min)", flush=True)
    st = save_report(a, {})
    print(f"done: {st['pass']} passed, {st['review']} for review (in _review/), {st['fail']} failed "
          f"(see {os.path.join(a.out, a.report_name)})")


def run_batch(jobs, backend, a, emo, use_judge):
    """Generate, check, judge and retry one batch; write its dialogues. Returns {file: report entry}."""
    report, todo = {}, jobs
    if a.split:
        import split_turns                          # 10 Dec 2026: scene facts and word targets, once per call
        for j in jobs:
            split_turns.prepare(j["script"], j["rec"])
    for rnd in range(a.retries + 1):
        if not todo:
            break
        raws = backend.generate(todo, a.seed + 1000 * rnd)
        nxt, judged = [], []
        for j, raw in zip(todo, raws):
            texts = parse(raw, len(j["rec"]["turns"]))
            if texts is None:
                errs, warns, texts = ["output is not valid JSON with a 'turns' list"], [], []
            else:
                ending = j["rec"]["policy_ending_written"]
                fixed = [normalize(x, ending) for x in texts]      # digits the model still wrote -> words
                # plain characters for TTS: non-breaking hyphens, curly quotes, ellipsis (gpt-oss pilot, 4 Dec 2026)
                fixed = [x.translate(PLAIN) for x in fixed]
                fixed = [drop_repeated_tags(x, t.get("tags")) for x, t in zip(fixed, j["rec"]["turns"])]
                conv = [f"turn {i}: digits or symbols converted to words" for i, (x, y) in enumerate(zip(texts, fixed), 1) if x != y]
                mfix = [fix_marks(x, t) for x, t in zip(fixed, j["rec"]["turns"])]
                conv += [f"turn {i}: {n}" for i, (_, ns) in enumerate(mfix, 1) for n in ns]
                texts = [x for x, _ in mfix]
                errs, warns = check(texts, j["rec"], j["script"])
                warns = conv + warns
            j["last"] = {"texts": texts, "raw": raw, "errors": errs, "warnings": warns, "verdict": None, "stage": "checks"}
            (nxt if errs else judged).append(j)
        if use_judge and judged:
            verdicts = judge_all(backend, judged, a, a.seed + 1000 * rnd + 500)
            for j, v in zip(judged, verdicts):
                L = j["last"]
                L["verdict"], L["stage"] = v, "judge"
                if v is None:
                    L["errors"] = ["judge gave no usable verdict"]
                else:
                    je, jw = J.problems(v, j["rec"])
                    L["errors"], L["warnings"] = je, L["warnings"] + jw
        for j in judged:
            L = j["last"]
            if L["errors"]:
                nxt.append(j)
            else:
                write(a.out, j["file"], j["rec"], L["texts"], emo)
                if L["verdict"] is not None:
                    save_verdict(a.out, j["file"], L["verdict"])
                report[j["file"]] = {"status": "pass", "attempts": rnd + 1, "warnings": L["warnings"]}
        print(f"round {rnd + 1}: {len(todo) - len(nxt)} passed, {len(nxt)} to retry"
              + (f" ({sum(j['last']['stage'] == 'judge' for j in nxt)} on the judge)" if use_judge else ""), flush=True)
        if nxt:                                         # 10 Dec 2026: keep why each call was sent back, and its text
            os.makedirs(os.path.join(a.out, "_sent_back"), exist_ok=True)
            with open(os.path.join(a.out, "_sent_back", "reasons.jsonl"), "a", encoding="utf-8") as fh:
                for j in nxt:
                    fh.write(json.dumps({"file": j["file"], "plan": j["rec"]["plan"], "round": rnd + 1, "stage": j["last"]["stage"],
                                         "errors": j["last"]["errors"], "texts": j["last"]["texts"]}, ensure_ascii=False) + "\n")
        todo = nxt
    for j in todo:
        L = j["last"]
        if L["stage"] == "judge":       # passed the checks, not the judge: kept for a person to look at
            write(os.path.join(a.out, "_review"), j["file"], j["rec"], L["texts"], emo)
            if L["verdict"] is not None:
                save_verdict(os.path.join(a.out, "_review"), j["file"], L["verdict"])
            report[j["file"]] = {"status": "review", "attempts": a.retries + 1, "errors": L["errors"], "warnings": L["warnings"]}
        else:
            path = os.path.join(a.out, "_failed", j["file"])
            os.makedirs(os.path.dirname(path), exist_ok=True)
            json.dump({"errors": L["errors"], "warnings": L["warnings"], "texts": L["texts"], "raw": L["raw"]},
                      open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            report[j["file"]] = {"status": "fail", "attempts": a.retries + 1, "errors": L["errors"], "warnings": L["warnings"]}

    return report


def save_report(a, report):
    """Merge this batch into report.json and return the status counts over all dialogues so far."""
    old = {}
    rp = os.path.join(a.out, a.report_name)
    if os.path.exists(rp):
        old = json.load(open(rp, encoding="utf-8")).get("dialogues", {})
    old.update(report)
    st = Counter(v["status"] for v in old.values())
    os.makedirs(a.out, exist_ok=True)
    json.dump({"settings": {k: v for k, v in vars(a).items()}, "passed": st["pass"], "failed": st["fail"],
               "for_review": st["review"],
               "with_warnings": sum(1 for v in old.values() if v.get("warnings")), "dialogues": old},
              open(rp + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(rp + ".tmp", rp)
    return st


def judge_all(backend, done, a, seed):
    """Judge verdicts for dialogues that passed the checks; one more try for any verdict that does not parse."""
    jobs = [{"file": j["file"], "rec": j["rec"], "messages": J.messages(j["script"], j["rec"], j["last"]["texts"])} for j in done]
    verdicts, pending = [None] * len(jobs), list(range(len(jobs)))
    for k in range(2):
        if not pending:
            break
        # the second try thinks less: long scripts plus long thinking can overrun the 8k context (10 Dec 2026)
        raws = backend.generate([jobs[i] for i in pending], seed + 100 * k, effort=a.judge_effort if k == 0 else "low",
                                temperature=0.2, structured=False)
        for i, raw in zip(pending, raws):
            verdicts[i] = J.parse(raw)
        pending = [i for i in pending if verdicts[i] is None]
    if a.split:                                     # the separate fact check (10 Dec 2026)
        facts = [{"file": j["file"], "rec": j["rec"], "messages": J.fact_messages(j["script"], j["rec"], j["last"]["texts"])} for j in done]
        pending = [i for i in range(len(facts)) if verdicts[i] is not None]
        for k in range(2):
            if not pending:
                break
            raws = backend.generate([facts[i] for i in pending], seed + 1000 + 100 * k, effort=a.judge_effort if k == 0 else "low",
                                    temperature=0.2, structured=False)
            got = {i: J.parse_facts(r) for i, r in zip(pending, raws)}
            for i, f in got.items():
                if f is not None:
                    verdicts[i]["fact_check"] = f
            pending = [i for i in pending if got[i] is None]
        for i in pending:                           # no usable fact check: not a pass
            verdicts[i] = None
    return verdicts


def save_verdict(out, f, verdict):
    path = os.path.join(out, "_judge", f)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(verdict, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# 10 Dec 2026 (Priti): the customer's backchannel fits the sentence just said. New or bad news: "oh", "oh, okay", "hmm" with mild
# surprise; ordinary information: "okay", "mm-hmm", "I see"; sympathy: "hmm", "mm"; "yes"/"right" only when the assistant confirms
# what the customer said.
BC_GOOD = re.compile(r"waiting period (?:may be|is|will be|would be|can be|gets) reduced|reduces? (?:the|your) waiting|reduction corresponds|mention (?:any |a )?(?:late fee|fee|charge|penalty)|\bno (?:deduction|co-?pay\w*|limit|waiting|cut)|not (?:excluded|deducted|reduced)|cannot be (?:contested|rejected|questioned)|"
                     r"will not be (?:rejected|reduced|deducted)|does not apply|without any (?:limit|deduction)", re.I)
BC_BAD = re.compile(r"\bexclu|\bnot (?:be )?(?:cover|pa(?:y|id)|includ|elig|allow|avail|refund|qualif|mention)|won't|cannot|can't|does(?: not|n't) (?:cover|pay|"
                    r"mention|allow|include|say)|waiting period|only after|not until|\bno (?:cover|claim|refund|benefit|payment)|lapse|reject|declin|deduct|"
                    r"reduc|co-?pay|must wait|denied|\bvoid\b|forfeit|afresh|restarts|another \w+[- ]?\w* (?:months|years)", re.I)
BC_WORDS = {"bad": ["oh", "oh, okay", "hmm"], "info": ["okay", "mm-hmm", "I see"], "sympathy": ["hmm", "mm"], "confirm": ["right", "yes", "okay"]}


def bc_kind(prev, t):
    what = t["what"].lower()
    if t["act"] == "A5":
        return "sympathy"
    s = re.split(r"(?<=[.?!])\s+", plain(prev))[-1]
    if "confirms the summary" in what:
        return "confirm"
    if BC_BAD.search(s) and not BC_GOOD.search(s):
        return "bad"
    return "info"


def bc_fit(prev, t, b, used, rng):
    """(word, tag, emotion) for a customer backchannel after the sentence prev."""
    kind = bc_kind(prev, t)
    words = [w for w in BC_WORDS[kind] if w not in used] or BC_WORDS[kind]
    tag, e = b["tag"], b["emotion"]
    if kind == "bad" and e in ("calm", "neutral", "curious", "happy", "satisfied", "relieved", "reassured"):
        tag, e = "uncertain", "worried"
    return rng.choice(words), tag, e


BC_QUIET = {"disappointed", "worried", "anxious", "confused"}


def utterances(rec, texts, emo, seed=""):
    """Turns -> utterances (7 Dec 2026). Each mark splits its turn:
         {bc}     -> the listener's backchannel (kind "backchannel"), then the rest of the turn (kind "continuation")
         {pause}  -> the lookup silence; a long one may be broken by the customer (kind "interjection", "Hello?")
         {cut}    -> the turn is cut off ("cut": true) and the next turn starts before it ends
       pause_ms is the gap from the end of this utterance to the start of the next; negative = the next one starts
       that many ms before this one ends (overlap); null around a backchannel = no set gap: the next one starts
       immediately after this one's offset (8 Dec 2026). Every utterance starts with an emotion tag; a continuation repeats
       the tag in force where the turn was split."""
    T = rec["turns"]
    rng = random.Random(f"{seed}|{rec['id']}")
    S = {"Customer": "S1", "Agent": "S2"}
    other = {"Customer": "Agent", "Agent": "Customer"}
    out = []
    bc_seen = set()
    def add(spk, text, kind, e, turn, **kw):
        out.append({"speaker": S[spk], "text": text, "kind": kind, "emotion": e,
                    "speech_rate": speech_rate(emo[e]), "pause_ms": 0, "turn": turn, **kw})
    for i, (t, x) in enumerate(zip(T, texts)):
        bcs = list(t.get("bc", []))
        tag, first = None, True
        for k, part in enumerate(re.split(r"(\{\s*(?:bc|cut|pause)[^}]*\})", x)):
            if k % 2 == 0:
                part = part.strip()
                if not plain(part):
                    tg = TAG.findall(part)                 # a tag on its own before a mark: it opens what follows
                    tag = tg[-1].strip() if tg else tag
                    continue
                dangling = re.search(r"\s*\[([^\]]*)\]\s*$", part)
                if dangling:                               # "Oh, that is good. [relieved, exhaling] {bc} If I ..."
                    part = part[:dangling.start()]
                    pending = dangling.group(1).strip()
                else:
                    pending = None
                tags = TAG.findall(part)
                if not part.startswith("[") and tag:
                    part = f"[{tag}] " + part
                tag = (tags[-1].strip() if tags else tag)
                add(t["speaker"], part, "turn" if first else "continuation", t["emotion"], t["turn"])
                first = False
                if pending:
                    tag = pending
                continue
            m = MARK.match(part)
            kind, words = m.group(1).lower(), (m.group(2) or "").strip()
            if kind == "bc" and bcs and out:
                b = bcs.pop(0)
                said = words if (words and b["text"] == "echo") else None
                if said is None and b.get("by") == "Customer":
                    used = {w for s, w in bc_seen if s == S["Customer"]}
                    w, tg_, e_ = bc_fit(out[-1]["text"], t, b, used, random.Random(f"{rec['id']}|{t['turn']}|{k}|fit"))
                    said, b = w, dict(b, tag=tg_, emotion=e_)
                elif said is None:
                    said = b["text"] if b["text"] != "echo" else "hmm"
                # 8 Dec 2026 (Priti: "just after a phrase is complete, do not define timestamp, immediately AFTER the
                # offset, not at the offset"): no gap in ms. The backchannel starts immediately after the previous phrase's
                # offset (its last voiced frame), never at or before it; the speaker goes on immediately after the
                # backchannel's offset. Assembly: VAD-trim every clip so the offsets are the voiced ends, not file ends.
                out[-1]["pause_ms"] = None
                add(other[t["speaker"]], f"[{b['tag']}] {said[0].upper() + said[1:]}", "backchannel",
                    b["emotion"] if b["emotion"] in emo else "calm", t["turn"],
                    starts="immediately after the offset of the previous phrase", next_starts="immediately after this offset")
                # 8 Dec 2026 (Priti: "one okay can be different in duration than the other ... the second one more fading";
                # question_bank/repetition_prosody_research_2026-12-08.md): each backchannel clip is scaled at assembly.
                # Spread: duration 0.80-1.20x, gain -2..+2 dB (interpolated around measured backchannel duration spread,
                # CV 0.19-0.38, Boettcher & Rossi 2025). A word the same listener already used in this call is drawn from the
                # lower half (0.80-1.00x, -2..0 dB): repeats shorten and fade (Curl, Local & Walker 2006, measured 0.75x).
                key = (out[-1]["speaker"], plain(said).lower().strip(" .!?,"))
                seen = key in bc_seen
                bc_seen.add(key)
                out[-1]["duration_scale"] = round(rng.uniform(0.80, 1.00) if seen else rng.uniform(0.85, 1.20), 2)
                # 8 Dec 2026 (Priti): a quiet listener's backchannel is never louder than usual (cap 0 dB); our rows put
                # disappointed, worried and anxious below neutral loudness, confused at it
                top = 0.0 if out[-1]["emotion"] in BC_QUIET else 2.0
                out[-1]["gain_db"] = round(rng.uniform(-2.0, 0.0) if seen else rng.uniform(-1.0, top), 1)
                out[-1]["pause_ms"] = None                # the speaker goes on just after the backchannel ends, never over it
            elif kind == "pause" and out:
                lk = t["lookup"]
                if lk.get("ok"):                                        # "Give me a minute, sir" - "Sure."
                    # pilot 7 Dec 2026: the model sometimes wrote the customer's "Yes, sure." into the assistant's line
                    out[-1]["text"] = re.sub(r"\s*(?:(?:yes|okay|ok),?\s*)?sure(?:,\s*(?:sure|take your time))?[.!]?\s*$", "",
                                             out[-1]["text"], flags=re.I).strip()
                    out[-1]["pause_ms"] = rng.randrange(150, 301, 10)
                    add("Customer", f"[{lk['tag']}] {lk['ok']}", "interjection",
                        lk["emotion"] if lk["emotion"] in emo else "neutral", t["turn"])
                if lk.get("hello"):
                    out[-1]["pause_ms"] = lk["pause_ms"]
                    add("Customer", f"[{lk['tag']}] {lk['hello']}", "interjection",
                        lk["emotion"] if lk["emotion"] in emo else "neutral", t["turn"])
                    out[-1]["pause_ms"] = rng.randrange(300, 601, 10)
                else:
                    out[-1]["pause_ms"] = lk["pause_ms"]
            elif kind == "cut" and out:
                out[-1]["cut"] = True
        if out and out[-1]["turn"] == t["turn"] and out[-1]["kind"] != "backchannel":
            if out[-1].get("cut"):
                out[-1]["pause_ms"] = -rng.randrange(350, 451, 10)    # interruptions overlap 350-450 ms (Behavior-SD)
            else:
                out[-1]["pause_ms"] = pause_ms(T, i, emo, rng)
    return out


def write(out, f, rec, texts, emo):
    utt = utterances(rec, texts, emo, f)
    path = os.path.join(out, f)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"utterances": utt}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
