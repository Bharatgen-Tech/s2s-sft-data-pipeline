"""Split generation (7 Dec 2026, after the gpt-oss vs hand-written comparison): the model writes only the content of
each turn, one turn at a time; the code writes the fixed turns and all the structure.

  code:   greeting (time of day, "insurance policy assistant line", never the insurer's name), the request for the ID
          digits, the customer's digits, "no record matches", the lookup wrapper ("Give me a minute ... {pause} Okay,
          I have your policy here."), "Does that answer your question?", the close; emotion tags; {bc} at phrase breaks (an echo
          backchannel only with a figure the speaker said); {cut} after the opening words of an unfinished sentence.
  model:  plain spoken text for the other turns, given the scene, the conversation so far and the turn's beat (with
          its clause text); checked turn by turn (digits, numbers not in the clauses, section names, Hindi, length)
          and rewritten with the reason when a check fails.

The result is the same {"turns": [...]} text the one-prompt route returns, so generate_dialogues.py's checks, judge,
retries and utterance timing apply unchanged. Used with `generate_dialogues.py --split`.
"""
import json
import random
import re

import generate_dialogues as G
import judge as J

NUMW = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
        "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand lakh lakhs crore crores "
        "point half").split()
FIGURE = re.compile(r"\b((?:(?:" + "|".join(NUMW) + r")[\s-]+)+(?:days?|months?|years?|hours?|percent|lakhs?|crores?|"
                    r"rupees|thousand))\b", re.I)
ROBOTIC = re.compile(r"\b(?:(?:we|i) (?:have )?(?:note|noted|value|acknowledge)\b|(?:is|are) noted|request is clear|remain here|here to (?:help|assist)|"
                     r"you have reason|your patience|your situation|we will guide|rest assured|i (?:hear|note) your concern|anything\?$)", re.I)
SECTION = re.compile(r"\b(section|sub-?section|clause|exclusion (?:zero|one|two|three|four|five|six|seven|eight|nine))\b", re.I)
CALM = {"calm", "neutral", "curious", "happy", "satisfied", "relieved", "reassured"}

SYSTEM = """You write one turn at a time of a realistic phone call in India between an insurance policy assistant and a customer. The text is spoken by a speech synthesiser.
Rules for every turn:
- Natural spoken Indian English. No Hindi or any other language, no code-mixing, no transliterated words.
- Everything is spoken: numbers in words ("thirty days", "five lakh rupees", "ten percent"), never digits or symbols.
- Complete, grammatical sentences, the way an educated Indian English speaker talks on the phone: keep the small words (the, a, is, of, will); never drop words to save length, say less instead. Commas between phrases. Never read a clause out.
- The assistant states only what the POLICY WORDING says, in plain words. It never adds a figure, time limit, charge, step, section number, condition or promise that is not written there, and never presents itself as the insurance company: it is the insurance policy assistant line. It does not send the customer to check elsewhere, unless what the turn does says so. If the policy wording does not mention a point, it says exactly that: not mentioned is never the same as "not covered", "not paid" or "no". If a rule, deadline or document applies only in some cases (only on death, only for the increased amount, only for one policy), it says so or leaves it out; it never states it as if it applied to everyone.
- The assistant sounds like a kind, competent person, not a notice board: "I", never "we", "us" or "our" (it is not the insurance company: "inform the insurer", not "inform us"); never "noted", "your situation" or "we are here to help".
- No brackets, no stage directions, no names of emotions, no descriptions of sounds.
- Do not greet, do not close the call, do not repeat a point already made.
Return JSON only."""


def sir(rec):
    return "sir" if rec["customer_gender"] == "male" else "ma'am"


def greet_word(rec):
    tod = rec["time_of_day"]
    return "morning" if "morning" in tod else "afternoon" if "afternoon" in tod else "evening"


def wish(rec):
    tod = rec["time_of_day"]
    return ("a good night" if "late in the evening" in tod else "a good evening" if "evening" in tod else "a good day")


def cap(x):
    x = x.strip()
    return x[:1].upper() + x[1:] if x else x


def id_noun(rec):
    return "both your policy numbers" if rec.get("policy2_ending_spoken") else "your " + rec["id_noun"]


DIG = "zero one two three four five six seven eight nine".split()


def spoken_label(x):
    """'5.1.1' -> 'five point one point one'; '01' -> 'zero one'"""
    return " ".join("point" if c == "." else DIG[int(c)] for c in x if c.isdigit() or c == ".").strip()


def section_labels(rec):
    """the section numbers printed in the excerpt headers, as tuples of ints: '5.1.1' -> (5, 1, 1)"""
    out = set()
    for h in re.findall(r"^\[[^\]]*?section ([^\]:(]*)", rec["excerpt"], re.M):
        for tok in re.findall(r"\d+(?:\.\d+)*", h):
            out.add(tuple(int(v) for v in tok.split(".")))
    return out


WORDNUM = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                      "fifteen sixteen seventeen eighteen nineteen twenty".split())}


def said_label(words):
    """'five point one point one' -> (5, 1, 1); 'ten point two four' -> (10, 24); 'twelve' -> (12,)"""
    parts, cur = [], ""
    for w in words.lower().replace("-", " ").split():
        if w == "point":
            parts.append(cur); cur = ""
        elif w in WORDNUM:
            v = WORDNUM[w]
            cur = cur + str(v) if (cur and v < 10) else (cur or "") + str(v)
    parts.append(cur)
    return tuple(int(x) for x in parts if x != "")


def agent_address(rec):
    return "sir" if rec["agent_voice"].lower().startswith("male") else "ma'am"


def prev_customer(T, i):
    return next((T[k] for k in range(i - 1, -1, -1) if T[k]["speaker"] == "Customer"), None)


# ---------------------------------------------------------------- fixed turns written by code
def fixed_turn(rec, T, i, rng):
    """Text for a turn the code writes, or None if the model writes it."""
    t, s = T[i], sir(rec)
    tags, what = t.get("tags") or [], t["what"]
    lk = t.get("lookup") or {}
    def tagged(*parts):
        return " ".join(f"[{g}] {p}" for g, p in zip(tags, parts)) if len(parts) == len(tags) else f"[{tags[0]}] " + " ".join(parts)
    if t["act"] == "GREET":
        g, a = greet_word(rec), rec["agent_name"]
        return tagged(rng.choice([f"Good {g}, this is {a} from the insurance policy assistant line. How can I help?",
                                  f"Good {g}, {a} here, from the insurance policy assistant line. How may I help?",
                                  f"Good {g}, insurance policy assistant line, {a} speaking. How may I help you?"]))
    if t["speaker"] == "Agent" and lk.get("fail"):
        ask = rng.choice([f"Thank you. Give me a minute, {s}, let me check.", f"Thank you, {s}. Give me a minute, let me check."])
        return tagged(ask + " {pause} " + rng.choice([f"I'm sorry, {s}, I can't find a record with those digits. Could you check them once again?",
                                                      "I'm sorry, no record matches those digits. Could you check them once more?"]))
    if t["speaker"] == "Agent" and t["act"] == "A4" and "last four digits" in what and len(tags) == 1 and not lk:
        pc = prev_customer(T, i)
        e = pc["emotion"] if pc else "calm"
        # 8 Dec 2026 (Priti): a question ("Have I lost my policy?") is answered with "Let me check", never "Sure";
        # "Sure" only follows a request ("I want to cancel my policy")
        request = bool(pc) and re.search(r"\b(I want|I would like|I'd like|please (cancel|change|send))\b", pc.get("raw_what", pc["what"]), re.I)
        lead = ([f"Sure, {s}, I can help with that."] if request else
                [f"I understand, {s}. Let me check."] if e in ("frustrated", "angry") else
                [f"Let me check that for you, {s}.", f"I'll check that for you, {s}."])
        noun = id_noun(rec)
        ask = ([f"The last four digits of {noun}, please?"] if " " in noun and noun.startswith("both") else
               [f"Could you share the last four digits of {noun}?", f"May I have the last four digits of {noun}?"])
        return tagged(rng.choice(lead) + " " + rng.choice(ask))
    if t["speaker"] == "Customer" and t.get("digits_spoken") and "date" not in what and not t.get("cut") and not t.get("bc"):
        d = t["digits_spoken"]
        e = t["emotion"]
        if len(d) == 2:
            body = rng.choice([f"The health policy is {d[0]}, and the accident policy is {d[1]}.",
                               f"Health is {d[0]}, accident is {d[1]}."])
        else:
            body = rng.choice([f"Yes, um, {d[0]}.", f"Okay, it's {d[0]}.", f"Um, {d[0]}.", f"{cap(d[0])}."] if e in ("worried", "anxious", "confused") else
                              [f"{cap(d[0])}.", f"It's {d[0]}."] if e in ("frustrated", "angry") else
                              [f"Sure, it's {d[0]}.", f"Yes, {d[0]}.", f"It's {d[0]}.", f"{cap(d[0])}."])
        if what.startswith("Apologises"):
            body = rng.choice([f"Oh, sorry, my mistake. It's {d[0]}.", f"Oh, sorry, I read it wrong. {cap(d[0])}.",
                               f"Sorry, my mistake, it's {d[0]}."])
        if len(tags) == 2:                                  # "Calms a little; gives the last four digits ..."
            return f"[{tags[0]}] " + rng.choice(["Okay, okay."] if t["emotion"] in ("worried", "anxious") else ["Okay.", "Fine.", "Alright."]) + f" [{tags[1]}] " + body
        return tagged(body)
    if t["act"] == "CHECK" and len(tags) == 1:
        # 9 Dec 2026 (Priti): "Is that clear?" sounds like a teacher on a service call; service phrasings only
        q = rng.choice(["Does that answer your question?", f"Does that answer your question, {s}?", f"Does that help, {s}?",
                        "Does that help?", "Does that answer what you wanted to know?"])
        return tagged((rng.choice(["Sure.", "Of course.", "Right."]) + " " if t.get("after_cut") else "") + q)
    if only_asks_more(t) and len(tags) == 1:          # 10 Dec 2026: written by code, so it is always a full question
        return tagged(rng.choice(["Is there anything else I can help you with, ", "Can I help you with anything else, "]) + s + "?")
    if t["act"] == "CLOSE" and len(tags) == 1:
        pc = prev_customer(T, i)
        w = wish(rec)
        if pc and pc["emotion"] == "disappointed":
            x = rng.choice([f"Thank you for calling, {s}, and I'm sorry it wasn't better news. Take care.",
                            f"You're welcome, {s}. I'm sorry it wasn't the answer you hoped for. Have {w}."])
        elif pc and pc["emotion"] not in CALM:
            x = rng.choice([f"Thank you for your patience, {s}. Have {w}.", f"You're welcome, {s}. Thank you for calling, and take care."])
        else:
            x = rng.choice([f"You're welcome, {s}. Thank you for calling, and have {w}.", f"My pleasure, {s}. Thank you for calling, have {w}.",
                            f"You're welcome. Thanks for calling, {s}, and take care."])
        return tagged(x)
    return None


def lookup_wrap(rec, t, rng):
    """(before, after) for a lookup turn the model writes the answer of."""
    s, lk = sir(rec), t["lookup"]
    if lk.get("again"):
        ask = "Thank you, let me check again."
        after = rng.choice(["Yes, I have it now.", "Okay, I have it now."])
    else:
        ask = rng.choice([f"Thank you. Give me a minute, {s}, let me check.", f"Thank you, {s}. Give me a minute, let me check.",
                          f"Thank you. One moment, {s}, let me check."])
        after = ("Sorry for the wait, I have it now." if lk.get("hello") else
                 "Okay, I have both policies here." if rec.get("policy2_ending_spoken") else
                 "Okay, I have it here.")
    return ask, after


# ---------------------------------------------------------------- turns written by the model

# ---------------------------------------------------------------- planned summary mistake (9 Dec 2026)
# A planned mistake must make sense: the customer gets one figure wrong that the assistant really said, and the
# correction names it. If the assistant said no figure, there is no planned mistake: a plain summary and confirmation.
NUMW = (r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
        r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|lakh|crore)")
FIGURE = re.compile(rf"\b((?:{NUMW}[\s-]*)+)\s*(days?|months?|years?|hours?|percent|per cent|rupees)\b", re.I)
PLAIN_SUMMARY = "Says yes and confirms by summing up the main point in their own words, briefly (\"So just to confirm, ...\")"
PLAIN_CONFIRM = "Confirms the summary matches the quoted clauses, corrects anything missed, and asks if there is anything else"

# 10 Dec 2026 (Priti): a point the policy wording does not mention must never become "not covered" / "no extra", and the
# confirmation after the customer's summary must answer that summary, not agree with something the wording does not say.
GAP = re.compile(r"says (?:plainly )?(?:that )?the (?:excerpt|quoted clauses|policy clauses (?:he|she|they) has|policy clauses (?:he|she|they) have) (?:does|do) not cover (?:this|it)\b(?: \([^)]*\))?(?: and suggests asking the insurer "
                 r"to confirm in writing, without guessing)?", re.I)
NO_CLAIM = re.compile(r"\b(?:not|n't|never)\s+(?:be\s+)?(?:cover|pay|paid|payable|include|allow|provide)\w*|\bno (?:extra|additional|cover|coverage|"
                      r"difference|payment|benefit|refund)\b|\bexcluded\b", re.I)


def is_gap(t):
    return t["speaker"] == "Agent" and bool(re.search(r"(?:excerpt|quoted clauses) (?:does|do) not cover (?:this|it)\b", t["what"], re.I))


def gap_call(T, i):
    return any(is_gap(t) for t in T[:i])


def sums_up(t):
    return t["speaker"] == "Customer" and "summing up the main point" in t["what"]


def confirms(t):
    return t["speaker"] == "Agent" and t["what"].lower().startswith("confirms the summary matches")


# 10 Dec 2026 (Priti, review of the 10k): facts the scripts left open and the model then made up, added to the scene at run
# time; word targets raised so that turns are full sentences (15 words gave note-style speech).
SCENE_FACT = {"S05": " {father} is insured under this policy. He was injured in the accident and is being treated in hospital. He "
                     "has not lost a limb or his sight, so rules and documents that apply only to death or such a loss do not apply.",
              "S06": " The bill is for a hospital stay after an accident (a fall or a road accident), not an illness."}
EXPLAIN = {"A1", "A2", "A3", "A5", "A7", "B1", "B2", "B3", "B4", "C1", "C3"}   # 10 Dec 2026: A5/A7 too; at 15 words they read like notes

# 10 Dec 2026 (review of 100 calls): what the assistant must be careful about in each scenario (also given to the fact check).
CASE_NOTES = {
    "S01": "The words external, visible and violent describe what caused the injury; do not say a fall must be seen by someone or must be violent. "
           "If a drink was mentioned, say \"if\" the fall happened under the influence; the wording does not say how much drink counts. "
           "Never mention alcohol if the customer did not.",
    "S04": "It is right to treat this customer's diabetes as pre-existing, unless they say it was diagnosed after the policy began. The main answer is the pre-existing disease waiting period; leave the first thirty "
           "days rule out unless the customer asks or this turn must give it, and then say that accidents are not affected. If the sum insured is raised, the fresh waiting period is only for the added amount: the original "
           "amount keeps the time already served, so never say that raising it restarts the whole wait.",
    "S02": "It is right to say that a hospital stay is covered up to the sum insured shown in the schedule, as long as limits such as room rent are not denied. If the co-pay or limit depends on the Policy Schedule, say so; do not settle on one of several figures.",
    "S05": "Never say that there is no other deadline. The wording only says how to report and claim; do not say the accident is covered or that the claim will be paid.",
    "S06": "Never say the whole bill will be paid. Always make clear which of the two policies a sentence is about. Say the lower of two limits applies only where one policy's own wording says so.",
    "S08": "Nobody knows yet how many days have passed or whether the premium is paid monthly: never say the grace period is over or the policy is "
           "already cancelled, only what happens if. If the wording gives a different grace period for monthly instalments, give both once, in full sentences; after that just say \"the grace period\". Say about cover during the grace "
           "period exactly what the wording says. The wording does not say how to make the payment.",
    "S12": "Nobody has said when the policy began, so do not say whether a waiting period is over or whether a planned treatment falls inside it. "
           "Earlier continuous cover shortens only the pre-existing disease waiting period, not the thirty days one. A pre-existing disease is one from before the policy: never say an illness that starts later is pre-existing.",
    "S11": "This customer is within the free look period: returning the policy in that time gets the refund. The written notice of some days belongs to cancelling later, "
           "so leave it out. A drafted form, address or email is not in the wording. It is fine to say that once the policy is returned they will no longer have its cover, so they should return it only if they are sure.",
}
ONE_YEAR = " {name} has held the policy for about one year, so any waiting period longer than that is not over yet."
TENURE = re.compile(r"\b(?:paid|pay|paying|premiums?|with you|had this|held|covered|continuous)\b[^.?!]*\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty)\s+years\b|"
                    r"\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty)\s+years\b[^.?!]*\b(?:paid|pay|paying|premiums?|with you|held|covered|continuous)\b", re.I)
GRACE_OVER = re.compile(r"grace period (?:has|is) (?:already )?(?:ended|over|expired|passed)|(?:remains|stays) cancelled|policy is (?:now |already )?cancelled(?! if\b)(?=[^.?!]*\b(?:because|as|since)\b)|cannot be revived", re.I)
MORE_Q = ("Is there anything else I can help you with?", "Is there anything else you would like to know?", "Can I help you with anything else?")


def waits(rec):
    """Angry plans on a waiting period: a customer who has paid for ten years has already served it."""
    return (rec["scenario"] in ("S04", "S12") and rec["plan"].split("-")[1] in ("P5", "P8")
            and bool(re.search(r"months? of continuous|waiting period", rec["excerpt"], re.I)))


def asks_more(t):
    return t["speaker"] == "Agent" and "if there is anything else" in t["what"].lower() and t["act"] != "CLOSE"


def only_asks_more(t):
    return asks_more(t) and t["what"].lower().startswith("asks if there is anything else")


def clarifies(t):
    return t["speaker"] == "Customer" and "one clarifying question" in t["what"]


TAIL_MORE = re.compile(r"(?:(?<=[.;!?])|,)\s*(?:so\s+|and\s+)?(?:(?:is there\s+)?any(?:thing| other| more)?\s*(?:else|question|help|clarif|concern)\w*|(?:do you (?:need|have)|can i (?:help|assist)|"
                       r"please (?:tell me|let me know) if|let me know)\b|other questions?\b|okay\b|any question)[^.;!?]*[.?!]?\s*$", re.I)


def drop_more(x):
    y = TAIL_MORE.sub("", x).strip()
    y = re.sub(r"[,;:\s]+$", "", y)
    return (y if y[-1] in ".?!" else y + ".") if y else y


RECAP_OPEN = ["Yes, that's right.", "Exactly.", "That's correct.", "Yes, you've understood it correctly.", "Yes, that's it.", "That's right.", "Absolutely."]


# 10 Dec 2026 (Priti, weaker types): the opening line of a kind turn is written by code. gpt-oss opened almost every one with "I understand your
# concern", and a two-feeling turn was cut after its "first" words ("I can see this. Is worrying you, ma'am?").
ACKS = {"sorry": ["I'm so sorry about that, {s}.", "My apologies, {s}, I mixed that up.", "I'm sorry, {s}, that was my mistake.", "Oh, I'm sorry, {s}, I got that wrong."],
        "frustrated": ["I can see why that's frustrating, {s}.", "I'd feel the same in your place, {s}.", "That must be really frustrating, {s}.", "You have every right to feel that way, {s}.",
                       "I do hear what you're saying, {s}.", "I know this isn't easy to hear, {s}."],
        "worry": ["I know this is a worry, {s}.", "It's only natural to worry about this, {s}.", "That's a real worry, I know, {s}.", "I can tell this is on your mind, {s}.", "Of course you'd worry about that, {s}."],
        "news": ["I know that's not what you were hoping for, {s}.", "I wish I had better news, {s}.", "I realise this is disappointing, {s}.", "I know this is hard to hear, {s}."],
        "plain": ["Let me put it more simply, {s}.", "Let me say that another way, {s}.", "Let me explain that better, {s}."],
        "question": ["That's a good question, {s}.", "I see why you ask, {s}.", "That's a fair question, {s}.", "Yes, let me explain that, {s}."]}
# 10 Dec 2026 (after run8): no sympathy for a customer who is relieved or neutral; at most two sympathy openers in a worried (P3) call
NEUTRAL = ["Yes, {s}.", "Right, {s}.", "Of course, {s}."]
PATIENCE = ["Please take your time, {s}.", "There's no hurry, {s}, take your time.", "Take a moment if you need to, {s}."]
RELIEF = re.compile(r"\b(?:relie(?:f|ved)|glad|good to (?:hear|know)|great|wonderful|happy to|that's good|that is good)\b", re.I)
FILL = {"Agent": ["Of course.", "Yes, I see.", "I know."], "Customer": ["Oh.", "Hmm.", "Okay."]}


def ack_line(rec, T, i, texts, beat):
    """The opening line for a two-feeling assistant turn, or None."""
    t = T[i]
    if t["speaker"] != "Agent" or len(t.get("tags") or []) != 2 or t.get("lookup") or t["act"] in ("GREET", "CLOSE"):
        return None
    b, pc = beat.lower(), prev_customer(T, i)
    e = pc["emotion"] if pc else ""
    kind = ("sorry" if "apologis" in b else "plain" if "same point again" in b else "worry" if "worr" in b and "acknowledg" in b else
            "frustrated" if "frustrat" in b or holds(t) or (e in ("frustrated", "angry") and "acknowledg" in b) else
            "news" if "acknowledg" in b and e in ("disappointed", "frustrated", "angry") else "worry" if "acknowledg" in b else
            "question" if i and (clarifies(T[i - 1]) or "follow-up" in T[i - 1]["what"] or "asks" in T[i - 1]["what"].lower()) else
            "news" if e in ("disappointed", "frustrated", "angry") else "worry" if e in ("worried", "anxious", "nervous", "scared") else "neutral")
    heard = G.plain(texts[-1]) if texts else ""
    if kind in ("worry", "news", "frustrated") and not only_acknowledges(t) and RELIEF.search(heard) and not re.search(r"\b(?:but|no|not|n't)\b", heard, re.I):
        kind = "neutral"
    t["_cap"] = kind in ("worry", "news", "frustrated") and rec["plan"].endswith("-P3") and sum(bool(u.get("_sym")) for u in T[:i]) >= 2
    t["_sym"] = kind in ("worry", "news", "frustrated") and not t["_cap"]
    t["_kind"] = kind
    if t["_cap"] or kind == "neutral":
        r0 = random.Random(f"ack|{rec['id']}|{i}")
        return r0.choice(PATIENCE if t["_cap"] and only_acknowledges(t) else NEUTRAL).format(s=sir(rec))
    rng = random.Random(f"ack|{rec['id']}|{i}")
    cands = []
    if kind != "sorry":                                  # the script's own example, where it has one
        for q in re.findall(r"\"([^\"]+)\"", beat):
            q = re.split(r",? (?:but|and) ", q)[0].strip(" .")
            if re.match(r"(?:I(?:'d| can| know| hear| do|'m)?\b|That(?:'s| is| must)|It(?:'s| is)|You have|Anyone)", q) and 4 <= len(q.split()) <= 18 and "?" not in q and not re.search(r"sorry|please|appl(?:y|ies)|call\b", q, re.I):
                cands.append(q + ".")
                break
    pool = [x.format(s=sir(rec)) for x in ACKS[kind]]
    rng.shuffle(pool)
    said = re.sub(r"[^a-z ]", "", " ".join(G.plain(x) for x, u in zip(texts, T) if u["speaker"] == "Agent").lower())
    key = lambda x: " ".join(re.sub(r"[^a-z ]", "", x.lower().replace("sir", "").replace("ma'am", "")).split()[:3])
    for x in cands + pool:
        if key(x) not in said and not G.repeated_ack(x, [z for z, u in zip(texts, T) if u["speaker"] == "Agent" and z]):
            return x
    return pool[0]


WRONG_TOPIC = ["So, this is about {x}, {s}. Let me just see what {{cut}}", "You wanted to know about {x}, {s}. It says here that {{cut}}", "Right, {s}, about {x}. I have that page open, so the {{cut}}",
               "Okay, so {x}, {s}. Let me read out what {{cut}}"]


def wrong_topic(rec, t, rng):
    """10 Dec 2026: the planned wrong answer (P4) is written by code; the model invented premium dates and maternity rules."""
    w = t["what"].lower()
    x = ("maternity cover" if "maternity" in w else "your premium due date" if "due date" in w else "your premium" if "premium" in w else "your accident policy" if "accident policy" in w else None)
    return rng.choice(WRONG_TOPIC).format(x=x, s=sir(rec)).replace("{{cut}}", "{cut}") if x else None


def report_line(rec, rng):
    """10 Dec 2026 (after run8): how to report the injury (S01), written by code from the policy's own wording."""
    s, pid = sir(rec), rec["policy_ids"][0]
    first = rng.choice([f"You can still report it, {s}, and the insurer will decide once they have the details.", f"You can still report the injury, {s}, and the insurer will decide after seeing the details.",
                        f"Please do still report it, {s}. The insurer will decide once they have all the details."])
    then = {"ABHI-PAC": ["You need to inform them within seven days of the accident, by phone, email, fax or letter.", "Please let them know within seven days of the accident. You can call, email, fax or write to them."],
            "BAJ-GPA": ["You need to inform them in writing immediately, and in any case within thirty days. Please also see a doctor right away.",
                        "Please write to them immediately, and within thirty days at the most. You should also see a doctor right away."],
            "REL-PA": ["You need to tell them immediately, either through the call centre or in writing.", "Please inform them immediately. You can do that through the call centre or in writing."],
            "NIVA-SSB": ["You need to inform them within thirty days of the fall, through the website, by phone or by email.", "Please let them know within thirty days of the fall. You can do it on the website, by phone or by email."]}.get(pid)
    return first + " " + rng.choice(then) if then else None


def recaps(t):
    return confirms(t) or (t["speaker"] == "Agent" and "corrects the one point" in t["what"])


# 10 Dec 2026 (sample of the P1/P7 run): note-like clauses without "is/are" ("pre-existing disease excluded for thirty-six months", "pays lower of forty percent")
NO_VERB = re.compile(r"\b(?:payments?|diseases?|illness(?:es)?|injur(?:y|ies)|expenses|coverage|benefits|claims|stay|hospitalisation|refund)\s+(?!(?:is|are|was|were|will|be|been|being|not be|that|which|if)\b)"
                     r"(?:not |also |only |still )?(?:excluded|covered up|covered after|protected|available|payable|deducted|reduced by)\b|\b(?:of|to|up to|pays?) lower of\b|\bfor modes\b|"
                     r"\bof forty percent settlement\b|\bor twenty percent sum insured\b", re.I)


def prepare(script, rec):
    """Once per call: scene facts, word targets, and no backchannel after plain sympathy."""
    if rec.get("_prepared"):
        return
    rec["_prepared"] = True
    rec["_scene"] = script["scene"]
    prepare_logic(rec)
    script["scene"] += SCENE_FACT.get(rec["scenario"], "").replace("{father}", "The caller's father")
    if waits(rec):
        script["scene"] += ONE_YEAR.replace("{name}", rec["customer_name"])
    note = CASE_NOTES.get(rec["scenario"])
    if rec["scenario"] == "S08" and "cancel" not in rec["excerpt"].lower():
        note += " The wording does not say the policy is cancelled: never use that word; say only what it says happens."
    if rec["scenario"] == "S06" and "Activ Secure" in rec["excerpt"] + script["scene"]:
        note += " The Activ Secure hospital cover applies only if the schedule shows that additional cover was taken; say so."
    low = rec["excerpt"].lower()
    if rec["scenario"] == "S08":
        if "coverage is available during the grace period" in low:
            pass
        elif "for which no premium is received" in low or "till the date of receipt of premium" in low:
            note += (" Where there is no cover in the grace period, that means the days before the premium is received: say \"the days before you pay are not covered\", and never that paying now still "
                     "leaves them without cover until the grace period ends.")
        else:
            note += (" The wording does not say from which day cover starts again after they pay: if that comes up, say so, and never say that paying now still leaves them without cover until the grace period ends.")
    acc = " ".join(b for b in rec["excerpt"].split("\n\n[") if re.match(r"\[?(?:Personal Accident Policy|Group Personal Accident|Saral Suraksha|Activ Secure)", b)).lower()
    rec["_acc_pays"] = rec["scenario"] == "S06" and bool(re.search(r"medical expenses|hospitali[sz]ation", acc))
    if rec["_acc_pays"]:
        note += " The accident policy can also pay medical or hospital expenses after an accident, up to its own limit and as its wording says: never say that it does not cover them."
        if re.search(r"optional|if the schedule shows you opted", acc):
            note += " That cover is optional: say it pays only if they have taken that cover."
    rec["_note"] = note
    for t in rec["turns"]:
        tw = t.get("target_words", 20)
        if t["speaker"] == "Agent" and t["act"] in EXPLAIN:
            t["target_words"] = {15: 24, 28: 34}.get(tw, tw)
        elif t["speaker"] == "Customer":
            t["target_words"] = {8: 12, 10: 20, 12: 16, 18: 26}.get(tw, tw)
        if "how to report the injury" in t["what"]:
            t["target_words"] = 34
        if recaps(t):
            t["target_words"] = 36
        if t["target_words"] != tw:
            t["max_words"] = max(t.get("max_words", 0), round(t["target_words"] * 1.4))
        if t["speaker"] == "Agent" and "target_words" in t:      # room for the fixed "Is there anything else ..." sentence
            t["max_words"] = max(t.get("max_words", 0), round(t["target_words"] * 1.4)) + (10 if asks_more(t) else 0)
        if t["speaker"] == "Agent" and len(t.get("tags") or []) == 2:            # room for the opening line
            t["max_words"] = max(t.get("max_words", 0), round(t.get("target_words", 20) * 1.4)) + 10
        if only_acknowledges(t) or only_asks_more(t) or t["act"] == "A7":
            t.pop("bc", None)


# 10 Dec 2026 (Priti): logic problems in the plans themselves, found by reading one script of each of the 45 plans. Corrected when a call is
# generated (the judge sees the corrected lines too), so the script files stay as they are.
COVER_WORRY = r"asks what this means for them if they really need the cover(?: \(for example \"But what if I really need it\?\"\))?"
def logic_beat(T, i, beat):
    ctx = T[0].get("_ctx")
    if not ctx:
        return beat
    sc, pl = ctx["plan"].split("-")
    if T[i].get("_cap"):                                  # sympathy already shown twice in this call
        if only_acknowledges(T[i]):
            return re.sub(r"acknowledges (?:how the customer feels|that this changes things).*?(?= Tags?:|$)", "kindly gives the customer time, in one short sentence (\"Please take your time\"); adds nothing new.", beat, count=1, flags=re.I | re.S)
        beat = re.sub(r"acknowledges (?:the|their|his|her) (?:worry|concern|frustration)(?: \([^)]*\))?,?(?: and| then)? ", "goes straight to the point and ", beat, count=1, flags=re.I)
    def r(a, b):
        nonlocal beat
        beat = re.sub(a, lambda m: b, beat, flags=re.I)
    if sc == "S04" and pl in ("P1", "P3"):
        r(r"relieved by the good news(?:, then|; then)?", "takes in, a little let down, that there is a waiting period, then")
        r(r"reacts to the answer(?=, then asks)", "takes in, a little let down, that there is a waiting period")
    if sc == "S11" and pl in ("P5", "P8"):
        r(r"\(how long they have paid, what they declared\)", "(they bought the policy only days ago, they have not used it at all)")
        r(r"especially since you have paid every year", "especially when you have only just bought it")
        r(r"I just feel I have been paying for no reason", "I just feel I am losing money on a policy I have had for only a few days")
    if any("Holds to the clause" in t["what"] for t in T):      # angry plans: say the rule once, then do not recite it again
        r(r"then says again, briefly and calmly, that the rule applies as written; gives no new reason", "then says in one short, calm sentence that the wording makes no exception for what they just said; "
          "does not repeat the rule, its figures or any list")
        r(r"but the clause applies as written\"\); gives no new reason", "but I have to go by what is written\"); refers to \"that rule\" without reading it out again; gives no new reason")
        r(r"and answers it from the quoted clause, adding no new fact", "and says in one short sentence what it comes down to for them, without repeating figures or a list; adds no new fact")
        r(r", then sums up calmly what the customer can do now, adding no new fact", "; answers only that question, adding no new fact")
        r(r"; (?:he|she) may name the section where this is written, since [^;.]*? is pushing back", "")
        if sc == "S05":
            r(r"\(how long they have paid, what they declared\)", "(their father is in hospital and they are running around there, so they have no time for all this)")
            r(r"especially since you have paid every year", "especially with your father in hospital")
            r(r"I just feel I have been paying for no reason", "It is just too much to manage at a time like this")
            r(r"That should count for something, no\?", "Surely they can understand that, no?")
        if sc == "S06":
            r(r"\(how long they have paid, what they declared\)", "(they pay for two policies, and still there is a limit)")
            r(r"especially since you have paid every year", "especially when you are paying for two policies")
            r(r"I just feel I have been paying for no reason", "I just feel I am paying twice for no reason")
    if pl == "P3" and i > 8 and T[i]["speaker"] == "Agent" and T[i]["act"] == "A1" and not only_asks_more(T[i]) and not confirms(T[i]):
        if not re.search(r"clarifying question", beat):
            beat = re.sub(r"\b(?:explains|tells|says|lists)\b.*", "gently comes back to the main point: in one or two new, plain sentences, the one thing the customer should remember from this call; does not read the rule "
                          "or a list out again", beat, count=1, flags=re.S)
    # every plan x every policy read on 10 Dec 2026: customers used words the assistant may never have said
    r(r"asks what (\"[^\"]+\") means for (?:his|her|their) own case", "asks what " + (m.group(1) if (m := re.search(r"asks what (\"[^\"]+\") means", beat)) else "")
      + " means for them; if the assistant has not used those words in this call, the customer says they saw them in the policy papers (\"My policy papers also say ... What does that mean?\")")
    if sc == "S02":
        r(r"Does that cut still apply\?", "If my room costs more than the limit, are my other charges still cut?")
        r(r"does that come out of the same room limit\?", "is the ICU part of the room rent limit, or separate?")
        r(r"Does that room limit also cut my surgeon's fee and the operation theatre charges\?", "If my room costs more than the limit, do they also cut the surgeon's fee and the operation theatre charges?")
    agent = T[i]["speaker"] == "Agent"
    if not agent:
        r(r"taken aback and unsure, asks what that means", "taken aback and unsure, asks in one short question what that means for them; asks only about the point just made and does not guess the answer")
        r(r"reacts to the second fact, cutting in as soon as it lands", "cuts in with one short, worried statement about what was just said (for example \"Oh no, that is not what I was hoping to hear.\"); asks nothing and draws no conclusion")
        if sc == "S11" and pl == "P6":
            r(r"reacts to the honest answer", "says in one short statement that this is not what they expected; does not ask for amounts")
    else:
        r(r"says the same point again in plainer words, adding no new fact", "says the same point again in one short sentence of everyday words, about this customer's own case; no list and no new fact")
        if pl in ("P4", "P6") or (sc, pl) == ("S11", "P3"):
            if (sc, pl) != ("S12", "P6") and sc != "S10":
                r(r"and answers from the quoted clause, adding no new fact", "and says in one short sentence what it comes down to in their own case, without repeating figures or a list; adds no new fact")
        if sc == "S05":
            r(r"(?:lists the steps, deadlines and documents given in|explains the claim deadline and documents \([^)]*\) as printed in) the quoted clauses",
              "says first by when and how to inform the insurer, as the quoted clauses say for this injury, and then, in one sentence, that the claim form and the papers from the hospital will be needed; names at most three papers; says by when the claim must be sent in "
              "only if the quoted clauses give that deadline")
            if pl == "P3" and "same point again" in beat:
                r(r"says the same point again[^;]*;[^;.]*", "says it simply: the first thing is to tell the insurer about the accident, and the papers come after that")
    if sc == "S04" and pl == "P3" and agent:
        r(r"gently comes back to the main point:.*", "gently says the one thing to remember, in one or two plain sentences: the cover they have now keeps the waiting time already served, and only the added amount waits afresh")
    if sc == "S05" and not ctx["figure"]:
        r(r"the key figure or period", "how soon they have to inform them")
    if sc == "S04":
        r(r"; renewing does not shorten the period", "")
    if sc == "S10" and pl == "P8":
        r(r"says what the quoted clauses say a nominee change needs", "first names the nominee on record, as given in the scene, and says that it can be changed; then says what the quoted clauses say the change needs")
        r(r"\(how long they have paid, what they declared\)", "(they only want one name changed)")
        r(r"especially since you have paid every year", "especially when you only want one name changed")
        r(r"I just feel I have been paying for no reason", "I just feel it should not be so much trouble to change one name")
        r(r"That should count for something, no\?", "It is only one name, surely that can be done easily, no?")
        r(r"plus the same fact again", "plus that they only want one name changed, in new words")
    if sc == "S10":
        r(COVER_WORRY, "asks who gets the money if something happens to them before the change is recorded")
        r(r"and answers (?:it )?from the quoted clause, adding no new fact", "and says that until the change takes effect, a claim would be paid to the nominee now on record")
    if sc == "S06":
        r(r"explains a limit or condition from the quoted clauses that reduces what is paid for this bill", "first answers the question: says which policy covers the hospital bill and what the accident policy "
          "adds; then gives the limit or condition from the quoted clauses that reduces what is paid")
    if sc == "S12":
        r(r"explains the conditions and exclusions in the quoted clauses", "first answers the question in a short sentence: payment cannot be promised in advance, it depends on the policy terms; then "
          "explains the main conditions and exclusions in the quoted clauses")
    if sc == "S02" and ctx["no_limit"]:
        a = ctx["no_limit"] == "actuals"
        r(r"explains the room-rent sub-limit as printed in the quoted clauses", "says room rent is paid at actuals, but the Policy Schedule may set a limit, so the customer cannot be sure until they look at it" if a else
          "says the policy does not limit the choice of room, but a costlier room uses up the sum insured faster, so it is wise to choose carefully")
        r(r"reacts to the unwelcome fact", "reacts, worried that the schedule may set a limit they do not know about" if a else "reacts, worried that the sum insured may run out on the room")
    return beat


def prepare_logic(rec):
    T, (sc, pl) = rec["turns"], rec["plan"].split("-")
    x = rec["excerpt"]
    T[0]["_ctx"] = {"plan": rec["plan"], "figure": sc != "S05" or "IndusInd" not in rec.get("_scene", ""), "no_limit": "actuals" if re.search(r"at actuals", x, re.I) else "choice" if re.search(r"limit your choice", x, re.I) else ""}
    if T[0]["_ctx"]["no_limit"] and sc == "S02" and pl == "P2":      # no fixed limit here: a small worry, not a shock ("Oh no")
        for t in T:
            if t["speaker"] == "Customer" and "unwelcome fact" in t["what"]:
                t["emotion"], t["tags"] = "worried", ["uncertain", "worried"]
    if sc == "S04" and pl in ("P1", "P3"):          # a wait of years is no reason for relief or delight
        for i, t in enumerate(T):
            for b in t.get("bc") or []:
                if b.get("emotion") in ("relieved", "happy", "satisfied"):
                    b["emotion"], b["tag"] = "neutral", "calm"
            if t["speaker"] == "Customer" and t["emotion"] in ("relieved", "happy", "satisfied"):
                if t["emotion"] == "relieved":
                    t["emotion"], t["tags"] = "worried", ["uncertain", "worried"]
                else:
                    t["emotion"], t["tags"] = "neutral", ["calm"]


def gap_beat(T, i, beat):
    beat = logic_beat(T, i, beat)
    t = T[i]
    if i == 1 and "a drink or two" in t["what"] and not re.search(r"drink", beat, re.I):
        # 10 Dec 2026: the 9 Dec fix reached the plan and the scene but not the script's turn 2, so the customer often left the drink out
        return beat.rstrip(" .") + "; mentions that it happened at home late one evening, after a family function where they had had a drink or two"
    if t["speaker"] == "Agent":                      # 10 Dec 2026: plan lines that asked for something the wording does not say
        for a, b in ((r"confirms the accident is covered under the policy", "says reassuringly that they can make a claim under the policy, and by when to inform the insurer"),
                     (r"explains how to pay the premium now", "says the thing to do now is to pay the premium as soon as possible, and what the wording says happens if it is paid within the "
                      "grace period; says nothing about where or how to pay"),
                     (r"explains how to report the injury within the deadline in the quoted clauses", "first says, in a full sentence, that they can still report the injury and the insurer "
                      "will decide once they have the details; then how and by when the wording says to report it, as a full sentence, not a list"),
                     (r"explains the nominee change form", "says how a change is made: tell the company in writing, and it takes effect once an endorsement is made on the policy; mentions no form"),
                     (r"explains how to submit the cancellation request", "says what to do now: return the policy within the free look period, and what is refunded; mentions no form, address or notice period")):
            beat = re.sub(a, b, beat, flags=re.I)
    if t["speaker"] == "Agent" and "which claim to file first" in t["what"]:
        return re.sub(r"explains which claim to file first", "says what each policy's wording covers for this bill; only if the wording itself "
                      "gives an order, which claim comes first, otherwise that the wording does not give an order and the insurer can "
                      "confirm it", beat, flags=re.I)
    if is_gap(t):
        return GAP.sub("says plainly that the policy wording does not mention this point (naming the point), so it cannot say yes or no, "
                       "and suggests asking the insurer" + (" to confirm in writing" if "in writing" in t["what"] else "") +
                       "; never says it is not covered or not paid", beat)
    if gap_call(T, i) and sums_up(t):
        return ("Sums up in their own words, briefly (\"So just to confirm, ...\"): the policy wording does not mention their point, so they "
                "need to ask the insurer. Does not say it is covered or not covered")
    if gap_call(T, i) and confirms(t):
        return ("Agrees that the policy wording does not mention that point and the insurer can confirm it; never says it is covered, not "
                "covered or not paid, brings up no other point; asks if there is anything else")
    return beat


def wrong_value(n):
    """A plausible slip: the figure a caller might mix it up with."""
    common = {7: 10, 10: 20, 12: 24, 15: 30, 30: 45, 90: 60, 180: 90, 365: 180}
    if n in common:
        return common[n]
    if n >= 100000:
        return n * 2
    if n in (24, 36, 48, 60):
        return n - 12
    if n >= 20 and n % 10 == 0:
        return n + 10
    if n >= 20:
        return n + 6
    return n + 1 if n < 12 else n + 5


def summary_mistake(T, texts, k):
    """For the customer's summary at turn index k: (wrong phrase, right phrase) from the last figure the assistant said
    before it, or None (no figure: no planned mistake)."""
    cust_nums = {words_to_int(m.group(1)) for x, t in zip(texts[:k], T[:k]) if t["speaker"] == "Customer"
                 for m in FIGURE.finditer(G.plain(x).lower().replace("-", " "))}
    flat = [G.plain(x).lower().replace("-", " ").replace("  ", " ") if t["speaker"] == "Agent" and not t.get("digits_spoken") else "" for x, t in zip(texts[:k], T[:k])]
    heard = {words_to_int(m.group(1)) for x in flat for m in FIGURE.finditer(x)}
    for x in flat:                               # 10 Dec 2026: the first (main) figure of the call; a later one was often a special case (24 hours for AYUSH)
        for sent in re.split(r"(?<=[.?!;])\s+", x):
            if re.search(r"ayush|\bdeath\b|amputation|loss of", sent):
                continue
            for m in FIGURE.finditer(sent):
                n, unit = words_to_int(m.group(1)), m.group(2).lower()
                if not n or n < 2 or n in cust_nums:          # the customer's own fact (years paid, ...), not a policy figure
                    continue
                # never a figure that is true of something else in the call
                bad = next((v for v in (wrong_value(n), 2 * n, n + 6, n + 10, n + 12) if v not in heard and v not in cust_nums), None)
                if bad:
                    return f"{num_words_(bad)} {unit}", f"{num_words_(n)} {unit}"
    return None


SMALL = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                    "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS_ = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}


def words_to_int(words):
    total, cur = 0, 0
    for w in words.lower().replace("-", " ").split():
        if w in SMALL:
            cur += SMALL[w]
        elif w in TENS_:
            cur += TENS_[w]
        elif w == "hundred":
            cur = (cur or 1) * 100
        elif w in ("thousand", "lakh", "crore"):
            total += (cur or 1) * {"thousand": 1000, "lakh": 100000, "crore": 10 ** 7}[w]
            cur = 0
        else:
            return None
    return total + cur


def num_words_(n):
    from spoken import num_words
    return num_words(n)


def mistake_turns(T):
    """Indexes of the planned summary mistake: (summary, correction, accepts) or None."""
    k = next((j for j, t in enumerate(T) if t.get("wrong_summary")), None)
    if k is None:
        return None
    acc = next((j for j in range(k + 1, len(T)) if T[j].get("accepts_correction")), None)
    return k, k + 1, acc


def planned_beat(T, i, texts, beat):
    """The beat for turn i after the planned summary mistake is made concrete (or dropped)."""
    mt = mistake_turns(T)
    if not mt or i not in mt:
        return gap_beat(T, i, beat), None
    k, c, acc = mt
    sm = summary_mistake(T, texts, k)
    if sm is None:                                   # nothing concrete to get wrong: no planned mistake
        if i == k:
            return PLAIN_SUMMARY, None
        if i == c:
            return PLAIN_CONFIRM, None
        # 9 Dec 2026: the beat starts with the customer's name ("Subhash first accepts ..."), so not anchored at ^
        return re.sub(r"\bfirst accepts the correction \(.*?\), then ", "", beat, flags=re.I | re.S), None
    wrong, right = sm
    if i == k:
        return (f"Says yes and sums up the main point in their own words, briefly (\"So just to confirm, ...\"), but gets "
                f"one figure wrong without noticing: says \"{wrong}\" where the assistant said \"{right}\"; everything else "
                f"in the summary is right"), ("summary", wrong)
    if i == c:
        return (f"Gently corrects that one figure: it is {right}, not {wrong} (\"Just one small correction: ...\"); "
                f"confirms the rest, and asks if there is anything else"), ("correction", right)
    return beat, None

def beat_text(beats, i):
    b = J.strip_target(beats[i])
    b = re.sub(r" (Delivery|Tags?): .*$", "", b, flags=re.S)
    return re.sub(r"^Turn \d+:\s*", "", b).strip()


def history(rec, T, texts):
    names = {"Customer": rec["customer_name"], "Agent": rec["agent_name"]}
    out = []
    for t, x in zip(T, texts):
        y = G.plain(re.sub(r"\{\s*pause\s*\}", " (looks up the record) ", x))
        if t.get("cut"):
            y = y.rstrip() + " (cut off)"
        out.append(f"{names[t['speaker']]}: {y}")
    return "\n".join(out) if out else "(the call has just started)"


def allowed_section(beat):
    return "pushing back, so say" in beat or "may name the section" in beat


# 10 Dec 2026: turns where the customer only listens ("lets the assistant go on", "with no question") must not ask
# anything: the model kept adding a new question, which the next planned turn then did not answer (plan P3).
def listens(t):
    w = t["what"]
    return (t["speaker"] == "Customer" and "asks" not in w
            and bool(re.search(r"listening, not yet ready|lets the assistant go on|with no (?:new )?question|cutting in as soon as it lands", w, re.I)))


def asks_question(y):
    if "?" in y:
        return True
    for c in re.split(r"[.!,;]", y):
        c = re.sub(r"^\s*(?:(?:um+|uh+|oh|okay|so|but|and|sir|ma'am)\b\s*)+", "", c.strip().lower()).strip()
        if re.match(r"(?:can|could|will|would|should|do|does|did|is|are|am|what|how|when|where|why|which|who)\s+"
                    r"(?:i|we|you|it|this|that|they|there|the|my|our|if|about|happens|should|do|does|is|are|can|will)\b", c):
            return True
    return False


def only_acknowledges(t):
    w = t["what"].lower()
    return t["speaker"] == "Agent" and ("acknowledges how the customer feels, briefly, and adds nothing new" in w
                                        or w.startswith(("acknowledges the frustration specifically", "acknowledges that again, briefly", "acknowledges that this changes things")))   # 10 Dec 2026: angry calls


# 10 Dec 2026 (Priti): in angry calls the assistant read out the same rule up to seven times.
RULE_WORDS = re.compile(r"\b(?:policy|wording|clause|exclu\w+|waiting period|grace period|refund\w*|deduct\w+|claim form|submit\w*|documents?|endorsement|percent|limit\w*|until|unless|"
                        r"(?:\w+) (?:days|months|hours|rupees))\b", re.I)
KEEP_REPEAT = re.compile(r"confirms the summary|corrects the one point|same point again in plainer|repeats the key figure|only repeats the customer", re.I)


def copied(y, earlier):
    """share of a turn's four-word runs that the assistant already said in one earlier turn"""
    g = lambda x: {tuple(w[k:k + 4]) for w in [re.findall(r"[a-z']+", x.lower())] for k in range(len(w) - 3)}
    a = g(y)
    return max((len(a & g(e)) / len(a) for e in earlier), default=0) if len(a) > 5 else 0


def turn_request(script, rec, T, i, texts, beats, feedback=None):
    t = T[i]
    names = {"Customer": rec["customer_name"], "Agent": rec["agent_name"]}
    role = "the customer" if t["speaker"] == "Customer" else "the insurance policy assistant"
    beat, _ = planned_beat(T, i, texts, beat_text(beats, i))
    tags = t.get("tags") or []
    lk = t.get("lookup")
    two = len(tags) == 2 and not lk
    extras = []
    if t.get("cuts_in"):
        extras.append(f"{names[t['speaker']]} is cutting in: start with something like \"{t['cuts_in'].strip()}\" and react to what was just said.")
    if t.get("after_cut"):
        extras.append("The other person has just cut in: answer what they said; do not restart your unfinished sentence.")
    if t.get("disfluent"):
        extras.append("Include one hesitation (\"um\" or \"uh\") or restart one phrase.")
    if lk:
        extras.append("The first sentence of your answer is under nine words.")
        extras.append("The assistant has just looked up the record and has it open; go straight to the answer (the code adds "
                      "\"Give me a minute ... I have your policy here\").")
    pc = prev_customer(T, i)
    if (t["speaker"] == "Agent" and pc and pc["emotion"] in ("frustrated", "angry") and tags and tags[0] == "empathetic"
            and not two and "(\"" not in t.get("raw_what", t["what"])):           # the plan gives its own opener (heated arc, 8 Dec 2026)
        extras.append(f"Open by naming the customer's frustration, for example \"I can see why this is frustrating, {sir(rec)}.\" "
                      "(not just \"I understand\"), in words not already used in this call.")
    if t["speaker"] == "Agent" and not allowed_section(beat):
        extras.append("Do not name any section, clause or exclusion number; just say what the policy says.")
    if t["speaker"] == "Customer" and i + 1 < len(T) and T[i + 1]["act"] == "CHECK":
        extras.append("Do not say that it is clear or that you understand everything; just react briefly.")
    if t["speaker"] == "Agent" and i and clarifies(T[i - 1]):
        extras.append("If the wording does not answer exactly what was asked, say so plainly; never stretch it to a yes or no, and never add that something makes no difference.")
    if is_gap(t):
        extras.append("\"This point\" is the customer's follow-up question, not their first question: never say the wording does not mention something you have already explained from it.")
    if asks_more(t):
        extras.append("Leave out the question whether there is anything else; it is added automatically after your text.")
    if t["speaker"] == "Agent" and rec.get("_note"):
        extras.append("Careful: " + rec["_note"])
    if t["speaker"] == "Customer" and waits(rec):
        extras.append("If the customer says how long they have paid or held the policy, it is one year, never more.")
    if i == 1 and "a drink or two" in t["what"]:
        extras.append("The customer must mention the drink or two.")
    if i == 1 and rec["scenario"] == "S10":
        extras.append("The customer does not know who the nominee is, so does not name anyone.")
    if clarifies(t):
        extras.append("Ask about something the POLICY WORDING above actually answers, in the customer's own words; never about a signature, form, "
                      "time or detail it does not mention, and nothing already answered. Never about an illness that starts after the policy began being pre-existing.")
    if t["speaker"] == "Customer" and "senior" in t["what"]:
        extras.append("If the customer asks for a senior, it is a full polite sentence (\"Please let me speak to a senior person.\"), never just \"Senior, sir\".")
    if listens(t):
        extras.append("The customer only listens here: one short reaction to what the assistant just said, as a statement. "
                      "Ask nothing, request nothing and bring up nothing new; the assistant carries on next.")
    if sums_up(t):
        extras.append("Sum up only what the assistant actually said in this call; draw no conclusion of your own from it.")
    if confirms(t):
        extras.append("First compare what the customer just said with the POLICY WORDING. If it is right, confirm that same point. If it says "
                      "anything the wording does not say (also a yes or no on a point the wording does not mention), do not say yes: "
                      "politely say what the wording does say. Bring up no other point.")
    if recaps(t):
        extras.append("This is the warm wrap-up of the call, not a list: say first that the customer has it right, for example \"" + RECAP_OPEN[sum(map(ord, rec["id"])) % len(RECAP_OPEN)] + "\" (or the one correction), then in one or two complete, flowing sentences the main point only, "
                      "with every \"is\", \"are\", \"the\" and \"of\" in place. Leave the small details out.")
    if only_acknowledges(t):
        extras.append("Only acknowledge the feeling, in one warm, natural sentence that fits what the customer just said, the way a kind person "
                      "would say it on the phone. Do not explain, repeat or add any policy point, figure, step or promise.")
    if t.get("bc"):
        extras.append("Write at least " + {1: "two", 2: "three", 3: "four"}.get(len(t["bc"]), "two") +
                      " complete sentences, each under sixteen words (the listener answers only after a full sentence).")
    t["_heard"] = texts[-1] if texts else ""
    t["_ack"] = ack_line(rec, T, i, texts, beat)
    if t.get("_cap"):
        beat, _ = planned_beat(T, i, texts, beat_text(beats, i))
    fmt = {"text": "..."}
    if t["_ack"]:
        extras.append(f"The assistant has already opened this turn with: \"{t['_ack']}\" Write only what comes right after it, in full sentences; do not acknowledge, sympathise or apologise again"
                      + (", except for one short, warm sentence that fits what the customer just said." if only_acknowledges(t) else "."))
    elif two:
        fmt = {"first": "two to six words in the first feeling", "text": "the rest of the turn, not repeating \"first\""}
        if tags[0] == "sighing":
            extras.append("Start \"first\" with the exhale \"Haah,\" and then a few words of relief.")
        extras.append(f"The feeling shifts during the turn: a short first reaction that sounds {tags[0]}, then the rest sounding "
                      f"{tags[1]}. Put the short first reaction in \"first\". Never say these feeling words; show them through what is said.")
    if t["speaker"] == "Customer" and t["emotion"] == "relieved":
        extras.append("Relief here is quiet, close to calm: never surprised or excited (no \"Wow\", \"Really?\" or exclamation marks).")
    if t.get("cut"):
        fmt["unfinished"] = "three to six words that start one more sentence, which gets cut off"
        extras.append("Get the main point out in \"text\", ending with a full stop; \"unfinished\" is the start of the next sentence about the SAME point (never an offer of help), and will be cut off.")
    tw = t.get("target_words", 20)
    user = "\n".join([
        "CALL", script["scene"], "",
        f"{rec['agent_name']} is the insurance policy assistant. {rec['customer_name']} is the customer; the assistant calls "
        f"{'him' if rec['customer_gender'] == 'male' else 'her'} \"{sir(rec)}\"; the customer calls the assistant "
        f"\"{agent_address(rec)}\" (the assistant is {'a man' if agent_address(rec) == 'sir' else 'a woman'}).", "",
        *(["POLICY WORDING (the only facts the assistant may state; for reference, never read out)", rec["excerpt"].strip(), ""]
          if t["speaker"] == "Agent" else ["POLICY WORDING (for reference; the customer has not read it)", rec["excerpt"].strip(), ""] if clarifies(t) else []),
        "CONVERSATION SO FAR", history(rec, T[:i], texts), "",
        f"NOW WRITE TURN {t['turn']}, spoken by {names[t['speaker']]} ({role}), who feels {t['emotion']} "
        + ("(show it only through the words; never say how you feel)." if t["speaker"] == "Customer" else "(never say how you feel)."),
        "What this turn does: " + beat,
        *extras,
        f"Length: up to about {tw} words in all; shorter is fine, never pad.",
        *(["", "Your previous try had these problems; fix them:", *("- " + f for f in feedback)] if feedback else []),
        "", "Return JSON only: " + json.dumps(fmt),
    ])
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def parse_turn(raw):
    raw = re.sub(r"^```(?:json)?|```$", "", (raw or "").strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", raw, re.S)
    try:
        d = json.loads(m.group(0) if m else raw)
    except (json.JSONDecodeError, AttributeError):
        return None
    return d if isinstance(d, dict) and isinstance(d.get("text"), str) else None


def clean(x, ending):
    x = G.normalize(x or "", ending).translate(G.PLAIN)
    x = re.sub(r"[\[\]{}*]", "", x)
    return re.sub(r"\s{2,}", " ", x).strip()


BROKEN = [(r"\bunder influence\b", "under the influence"), (r"\bif (fall|accident|injury|premium|claim)\b(?= (?:is|was|occurs|occurred|happens|happened|not))", r"if the \1"),
          (r"\b(inform|notify|tell) (insurer|company)\b", r"\1 the insurer"), (r"\bif emergency admission\b", "if it is an emergency admission"), (r"\bof fall\b", "of the fall"),
          (r"\b(so|and|but)? ?payment excluded(?=[.,])", "the payment is excluded"), (r"\binform claim\b", "report the claim"),
          (r"\b(?:but |so |and )?that's\.\s+", ""), (r"\bI can see this\. Is worrying", "I can see this is worrying"), (r"([.!?])\s+(?:Sir|Ma'am)\.(?=\s|$)", r"\1"),
          (r"\.\s+(Sir|Ma'am), (especially|after|given|since)\b", r", \1, \2"),
          (r"\bwhat(?: is|'s) (?:the )?(point|use)\?", r"what is the \1 of this policy?"),
          (r"\bwhat(?: is|'s) (point|use) of\b", r"what is the \1 of"),
          (r"(^|[.?!,]\s+)(?:please\s+)?(?:connect|let me speak(?: to)?|i want|call)?\s*(?:me\s+)?(?:to\s+)?(?:the\s+|a\s+)?senior(?:,? (sir|ma'am))?\s*\.", r"\1Please let me speak to someone senior."),
          (r"\bconnect (?:me )?to (?:a )?senior\b(?! )", "connect me to someone senior"),
          (r"\bspeak to senior\b(?! person)", "speak to someone senior"),
          (r"\bnot (?:your )?fault\b", "not your fault"), (r"^So,? confirm,", "So just to confirm,"), (r"\bwith insurer\b", "with the insurer"), (r"\bto insurer\b", "to the insurer")]


def mend(x):
    """10 Dec 2026: broken phrases gpt-oss keeps writing when it tries to be brief"""
    for a, b in BROKEN:
        x = re.sub(a, b, x, flags=re.I | re.M)
    return re.sub(r"((?<!\.\.)[.?!]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), x)


HOLD = ["{ack} But I have to go by what is written in the policy, {s}.", "{ack} I wish I could give you a different answer, {s}, but the policy makes no exception for this.",
        "{ack} It is just that the wording applies to everyone in the same way, {s}.", "{ack} But the policy does not leave me any room there, {s}."]
HOLD_ACK = ["I do see what you are saying.", "That is a fair thing to ask.", "I know that is hard to accept.", "I can tell how much this matters to you."]
HOLD_CUT = ["So what I can do", "And what that means is", "But there is still", "Let me just explain"]


def holds(t):
    return t["speaker"] == "Agent" and ("Holds to the clause" in t["what"] or "that the rule applies as written" in t["what"])


def assemble(rec, T, i, d, rng):
    """Model answer -> turn text with tags, lookup wrapper and {cut}; {bc} placed separately."""
    t, tags = T[i], T[i].get("tags") or []
    ending = rec["policy_ending_written"]
    body = cap(mend(clean(d.get("text"), ending)))
    if rec["scenario"] == "S01" and t["speaker"] == "Agent" and "how to report the injury" in t["what"] and not t.get("cut"):
        body = report_line(rec, rng) or body
    if body and body[-1] not in ".?!" and not t.get("cut"):
        body = body.rstrip(" ,;:") + ("?" if re.match(r"(what|why|how|when|where|which|who|is|are|do|does|did|can|could|will|so)\b", body, re.I) else ".")
    if t["speaker"] == "Customer" and body.endswith("."):          # a spoken question without its question mark
        last = re.split(r"(?<=[.?!])\s+", body)[-1]
        if asks_question(last) or (not listens(t) and re.match(r"(?:(?:um+|uh+|oh|okay|so|but|and|sir|ma'am)\b[\s,]*)*(?:does|do|did|can|could|will|would|is|are|what|how|when)\s", last, re.I)):
            body = body[:-1] + "?"
    if asks_more(t) and not t.get("cut"):             # 10 Dec 2026: the model shortened this to "Anything else." to save words
        body = (drop_more(body) or body) + " " + rng.choice(MORE_Q)
    if t.get("cut") and t["act"] == "C1" and wrong_topic(rec, t, rng):
        body = wrong_topic(rec, t, rng)
    elif t.get("cut"):
        unf = clean(d.get("unfinished", ""), ending).rstrip(" .,!?;:")
        unf = " ".join(unf.split()[:6]) or "and if"
        body = body.rstrip(" ,;:")
        if body and body[-1] not in ".?!":
            body += "."
        body = body + " " + cap(unf) + " {cut}"
    if t.get("lookup"):
        ask, after = lookup_wrap(rec, t, rng)
        # 10 Dec 2026: the model sometimes says "I have your policy here" again after the code's own line
        rest = re.sub(r"^(?:(?:sir|ma'am|okay|yes|one moment)[,. ]+)*I have (?:it|your|the|both)\b[^.]*\b(?:here|now|open)\b[^.]*\.\s*", "", body, flags=re.I)
        rest = re.sub(r"^(?:(?:sir|ma'am|okay|yes)[,. ]+)*(?:give me a (?:minute|moment)|one moment|let me check)\b[^.?!]*[.]\s*", "", rest, flags=re.I)
        body = cap(rest) if rest else body
        head = f"[{tags[0]}] {ask} {{pause}} {after}"
        return head + (f" [{tags[1]}] " if len(tags) == 2 else " ") + body
    if len(tags) == 2 and t.get("_ack") and t.get("_cap") and only_acknowledges(t):
        return f"[{tags[0]}] Of course. [{tags[1]}] {t['_ack']}"
    if len(tags) == 2 and t.get("_ack"):
        a0 = re.sub(r"[^a-z ]", "", t["_ack"].lower()).strip()
        sents = re.split(r"(?<=[.!])\s+", body)
        if len(sents) > 1 and (a0[:18] == re.sub(r"[^a-z ]", "", sents[0].lower()).strip()[:18] or re.match(r"(?:I|Yes, I) (?:understand|see|hear|know|realise|appreciate)\b[^,]{0,40}(?:,? (?:sir|ma'am))?\.$", sents[0])):
            body = cap(" ".join(sents[1:]))               # it acknowledged a second time
        k3 = lambda z: re.sub(r"[^a-z ]", "", z.lower().replace("'", "")).split()[:3]
        sents = re.split(r"(?<=[.!])\s+", body)
        if k3(sents[0]) == k3(t["_ack"]) and not re.search(r"senior|speak", sents[0], re.I):
            body = " ".join(sents[1:])
        body = re.sub(r"^(?:I understand(?: your (?:concern|frustration|worry))?|I (?:see|hear) your (?:concern|point|worry))(?:,? (?:sir|ma'am))?[,.;]\s*(?:but|however,?)?\s*", "", body)
        if re.search(r"senior", t["what"]) and re.search(r"\bsenior\b", G.plain(t.get("_heard", "")), re.I) and "senior" not in body.lower():
            body = (body + " " if body else "") + f"I know you would like to speak to someone senior, {sir(rec)}."
        return f"[{tags[0]}] {t['_ack']} [{tags[1]}] {cap(body)}" if body else f"[{tags[0]}] Of course. [{tags[1]}] {t['_ack']}"
    if len(tags) == 2:
        first = cap(clean(d.get("first", ""), ending))
        if first and first[-1] not in ".?!":             # 10 Dec 2026: is "first" a sentence of its own, or only the start of one?
            haah = re.match(r"haah[,. ]*", first, re.I)
            tail = (first[haah.end():] if haah else first).rstrip(" ,")
            lower = body[:1].lower() + body[1:] if not re.match(r"I\b|I'", body) else body
            carries_on = (re.match(r"(?:is|are|was|were|has|had|will|would|must|worrying|didn't|don't|can't|cannot|won't)\b(?! (?:that|this|it|there|the|my|i|we|you)\b)", body, re.I)
                          or re.match(r"(?:especially|after|given|since|because)\b", body, re.I)
                          or re.search(r"\b(?:is|are|was|the|a|an|my|your|to|why|how|of|for|and|but|because|if|hoping|means)$", tail, re.I))
            alone = re.fullmatch(r"(?:(?:oh|so|but|and|hmm|okay|um|uh|well)[, ]*)*(?:that's|that|it's|it|i'm|i|you|this|there|what|so|but|and)?", tail, re.I) and re.search(r"\b(?:that's|that|it's|it|i'm|i|you|this|there|what|so|but|and)$", tail, re.I)
            if alone and not carries_on and not re.search(r"what$", tail, re.I):                 # "That's" + "So I still wait?": drop the scrap
                first = "Haah, okay." if haah else rng.choice(FILL[t["speaker"]])
            elif tail and (carries_on or alone):         # "I can see this" + "is worrying you"
                whole = cap(tail + " " + lower)
                if whole.endswith("?") and "?" not in str(d.get("text", "")) and not asks_question(whole[:-1]):
                    whole = whole[:-1] + "."
                first, body = ("Haah, okay." if haah else rng.choice(FILL[t["speaker"]])), whole
            elif haah and not tail:
                first = "Haah, okay."
            else:                                        # two sentences
                first = first.rstrip(" ,") + "."
                body = cap(body)
        m0 = re.match(r"(sir|ma'am)[.,]?\s*(.*)$", body, re.I | re.S)
        if first and first[-1] == "." and m0:            # "That is understandable. Ma'am."
            left = m0.group(2).strip()
            if left and not re.match(r"(?:especially|feeling|after|given|since)\b", left, re.I):
                first, body = first[:-1] + ", " + m0.group(1).lower() + ".", cap(left)
            else:
                body, first = cap(first[:-1] + ", " + m0.group(1).lower() + (", " + left if left else ".")), rng.choice(FILL[t["speaker"]])
        first = first or rng.choice(["Oh.", "I see.", "Okay."])
        first = re.sub(r"[,\s]+(?:so|but|and|um|uh)[,.]?$", "", first, flags=re.I) or "Oh."      # "Oh, so." left hanging
        if first[-1] not in ".?!,":
            first += "."
        f0 = re.sub(r"[^a-z ]", "", first.lower()).strip()
        if f0 and re.sub(r"[^a-z ]", "", body.lower()).startswith(f0):      # the model repeated "first" in "text"
            body = cap(re.sub(r"^[\s,.!?]+((sir|ma'am)[\s,.!?]+)?", "", body[len(first.rstrip(".,!?")):], flags=re.I))
        if first[-1] == "," and not re.match(r"(?:I\b|I'|Sir\b|Ma'am\b)", body):
            body = body[:1].lower() + body[1:]
        return f"[{tags[0]}] {first} [{tags[1]}] {body}"
    return f"[{tags[0]}] {body}" if tags else body


def place_bcs(x, t, said=""):
    """Put the planned {bc} marks after complete sentences only, spread out; an echo repeats the figure in that sentence."""
    plan = t.get("bc") or []
    if not plan:
        return x
    head = ""
    if "{pause}" in x:                       # only in the answer after the lookup
        k = x.index("{pause}") + len("{pause}")
        head, x = x[:k], x[k:]
    tail = ""
    m = re.search(r"\s*\{cut\}\s*$", x)
    if m:
        tail, x = x[m.start():], x[:m.start()]
    spots = [mm.end() for mm in re.finditer(r"[.?!](?=\s+(?:\[[^\]]*\]\s*)?[A-Za-z])", x)
             if x[:mm.end()].count("[") == x[:mm.end()].count("]") and G.complete_thought(x[:mm.end()])]
    want = len(plan)
    echo = plan[-1]["text"] == "echo"
    chosen = []
    if echo:
        flat = lambda z: re.sub(r"[^a-z]+", " ", z.lower()).strip()
        # 10 Dec 2026: an echo ("Thirty days?") only at a figure the customer has not heard before
        figs = [(f.end(), f.group(0)) for f in FIGURE.finditer(x) if flat(f.group(0)) not in flat(said)]
        cand = [(p, fg) for p in spots for e, fg in figs if 0 <= p - e <= 40 and not re.search(r"[.?!]", x[e:p - 1])]
        if cand:
            p, fg = cand[-1]
            chosen.append((p, "{bc: " + fg.strip() + "?}"))
            spots = [s for s in spots if s != p]
            want -= 1
        # no figure said: the echo becomes a plain backchannel ("hmm")
    if spots and want > 0:
        L = len(x)
        for q in range(want):
            aim = L * (q + 1) / (want + 1)
            free = [s for s in spots if all(abs(s - c) > 8 for c, _ in chosen)]
            if not free:
                break
            s = min(free, key=lambda p: abs(p - aim))
            chosen.append((s, "{bc}"))
    for p, mk in sorted(chosen, reverse=True):
        x = x[:p] + " " + mk + x[p:]
    return head + x + tail


def turn_problems(script, rec, T, i, x, texts):
    t = T[i]
    p = []
    body = x.split("{pause}", 1)[1] if "{pause}" in x else x
    y = G.plain(body)
    if not y:
        return ["the turn is empty"]
    if re.search(r"[0-9₹%/#@]", y):
        p.append("digits or symbols: write every number in words")
    hw = set(re.findall(r"[a-z]+", y.lower())) & G.HINDI
    if hw:
        p.append(f"non-English words {sorted(hw)}")
    n = len(y.split())
    if t["speaker"] == "Agent":
        longest = max(len(G.plain(seg).split()) for seg in re.split(r"\{[^}]*\}", x))
        if t.get("bc") and longest > 22 and not (rec["scenario"] == "S01" and "how to report the injury" in t["what"]):            # only applies where a backchannel is planned (none since 8 Dec 2026)
            p.append(f"{longest} words in a row with no pause for the listener; say less, in short sentences (about fifteen words at most between pauses)")
    if n > t.get("max_words", G.MAX_WORDS):
        p.append(f"{n} words; keep it under {t.get('target_words', 20)}")
    if t["speaker"] == "Agent":
        said = " ".join(G.plain(z) for u, z in zip(T[:i], texts) if u["speaker"] == "Customer")
        odd = [v for v in G.spoken_numbers(y) if v not in G.allowed_numbers(script, rec, said)]
        if odd:
            p.append("a number that is not in the policy clauses of the brief (" + ", ".join(map(str, odd)) +
                     "); use only the figures the brief gives")
        beats = [b for ph in script["narrative_flow"].values() for b in ph["dialogue_beats"]]
        if SECTION.search(y) and not allowed_section(beats[i]):
            p.append("named a section or clause; just say what the policy says")
        elif SECTION.search(y):
            labs = section_labels(rec)
            for m in re.finditer(r"\b(?:section|clause)\s+((?:(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
                                 r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|point)[\s-]*)+)", y, re.I):
                v = said_label(m.group(1))
                if v and not any(l[:len(v)] == v for l in labs):
                    p.append(f"section \"{m.group(1).strip()}\" is not in the policy wording; name only a section printed there")
        if re.search(r"\b(check|confirm|contact|speak|ask)\b[^.?!]{0,25}\b(insurer|insurance company|company)\b", y, re.I) \
                and not re.search(r"insurer|which claim to file first", t["what"] + gap_beat(T, i, ""), re.I):      # 10 Dec 2026: allowed where the plan asks for it
            p.append("sends the customer to check with the insurer; answer from the policy wording instead")
        # 9 Dec 2026 (Priti): the customer's address must match the customer's gender in the script
        cust_addr = "ma'am" if rec.get("customer_gender") == "female" else "sir"
        wrong_c = "sir" if cust_addr == "ma'am" else "ma'am"
        if re.search(rf"\b{re.escape(wrong_c)}\b" + (r"|\bmadam\b" if cust_addr == "sir" else ""), y, re.I):
            who_c = "a woman" if cust_addr == "ma'am" else "a man"
            p.append(f"the customer is {who_c}: call them \"{cust_addr}\", not \"{wrong_c}\"")
        # 9 Dec 2026 (Priti): no random "sorry". Never tacked on after another phrase ("..., sir, sorry."), and outside
        # a beat that asks for an apology, never a second one in the call
        if re.search(r",\s*sorry\b", y, re.I):
            p.append("\"sorry\" tacked on after another phrase; if this turn apologises, start with it (\"I'm sorry, ...\"), "
                     "otherwise leave it out")
        elif re.search(r"\bsorry\b", y, re.I) and not re.search(r"apolog|sorry", beats[i], re.I):
            before = sum(len(re.findall(r"\bsorry\b", G.plain(texts[k]), re.I))
                         for k in range(i) if T[k]["speaker"] == "Agent" and texts[k])
            if before:
                p.append("said \"sorry\" again; the assistant has already apologised in this call and this turn does "
                         "not call for an apology, so leave it out")
        if "how to report the injury" in t["what"] and not re.search(r"\bstill\b[^.?!]*\breport|\breport\b[^.?!]*\bstill\b", y, re.I):
            p.append("does not first say that they can still report it and the insurer will decide once they have the details")
        own = re.search(r"\b(?:we|us|our|ours)\b", re.sub(r"\blet us\b", "", y, flags=re.I), re.I)
        if own:
            p.append(f"\"{own.group(0)}\" sounds like the insurance company speaking; the assistant is a separate policy line, so say \"the insurer\" or \"the policy\"")
        if only_acknowledges(t) and RULE_WORDS.search(y):
            p.append(f"mentions the policy (\"{RULE_WORDS.search(y).group(0)}\"); this turn only shows sympathy, in one warm full sentence, with no rule, figure or step")
        if t["act"] not in ("C1", "C2", "C3", "C4") and not KEEP_REPEAT.search(t["what"]) and not t.get("lookup") and not only_acknowledges(t):
            if copied(y, [G.plain(texts[k]) for k in range(i) if T[k]["speaker"] == "Agent" and texts[k]]) > 0.3:
                p.append("says almost the same words as an earlier turn; do not recite the rule again, answer only what the customer just said, in new words and fewer of them")
        hang = re.search(r"^\W*So,? confirm\b|\b(?:inform|notify|report|file|intimate|submit) (?:claim|injury|insurer|company)\b|\bof fall\b|\bwith insurer\b|\bto insurer\b|\bI (?:hear|can see|can understand)\.(?=\s|$)|\b(?:why|that) (?:upset|frustrating)\b|\b[Ii]f (?:the )?\w+ not \w+|\b(?:under|during) (?:influence|time)\b(?! of)", y)
        if hang:
            p.append(f"\"{hang.group(0)}\" is not a complete sentence")
        if holds(t) and (FIGURE.search(y) or copied(y, [G.plain(z) for z in texts if z]) > 0.2):
            p.append("recites the rule again: say only that the policy makes no exception for this, with no figure and no details")
        if re.search(r"\b(?:forward|escalate|arrange|transfer|pass on|put you through|connect you)\b", y, re.I) and not re.search(r"forward to", y, re.I):
            p.append("promises to do something (forward, escalate, connect); the assistant can only say it understands")
        if rec["scenario"] == "S01" and re.search(r"(?:will be|is|are|would be) denied|cannot be approved|no payout|will not be paid|won't be paid|any claim would be", y, re.I) and not re.search(r"\bif\b|unless", y, re.I):
            p.append("says the claim will be denied; only the insurer decides, so say what happens \"if\" the fall happened under the influence")
        if rec["scenario"] == "S12" and re.search(r"starts? after[^.?!]*(?:still|also) excluded", y, re.I):
            p.append("an illness that starts after the policy began is not pre-existing")
        iff = re.search(r"(?:^|[.!?]\s+)If [^,.?!]{5,90}\.(?=\s|$)", y)
        if iff and not re.search(r"\b(?:it|you|the \w+|they|that|this) (?:will|would|can|is|are|does|may)\b.*\b(?:will|would|can|is|are|does|may|pays?|covers?)\b", iff.group(0)):
            p.append(f"\"{iff.group(0).strip()}\" is only half a sentence; finish it")
        rb = ROBOTIC.search(y)
        if rb:
            p.append(f"\"{rb.group(0)}\" sounds like a notice, not a person; say it the way a kind person would on the phone")
        if (is_gap(t) or (confirms(t) and gap_call(T, i))) and NO_CLAIM.search(y):
            p.append("says it is not covered or not paid, but the policy wording simply does not mention it; say that it is not mentioned")
        if rec["plan"] in ("S11-P5", "S11-P8") and re.search(r"every year|paid for (?:\w+ )?years", y, re.I):
            p.append("talks about paying for years, but the customer bought this policy only days ago")
        if rec["plan"] == "S10-P8" and t.get("lookup") and not t["lookup"].get("fail"):
            nm = re.search(r"shows (?:his|her|their) [\w-]+, (\w+),? as the nominee", script["scene"])
            if nm and not re.search(rf"\b{nm.group(1)}\b", y):
                p.append(f"does not name the nominee on record ({nm.group(1)})")
        if rec["scenario"] == "S08" and GRACE_OVER.search(y):
            p.append("says the grace period is over or the policy is already cancelled; nobody knows that yet, say only what happens if the premium is not paid in time")
        if rec["scenario"] == "S08" and "cancel" not in rec["excerpt"].lower() and re.search(r"\bcancel", y, re.I):
            p.append("says the policy is cancelled; the wording does not say that, so say only what it says happens")
        if rec["scenario"] == "S08" and re.search(r"(?:\bno|isn't (?:a|any)|without (?:a|any)) late fee", y, re.I) and not re.search(r"mention|not say|doesn't say|specif", y, re.I) and "late fee" not in rec["excerpt"].lower():
            p.append("says there is no late fee; the wording only does not mention one, so say that")
        if rec["scenario"] == "S01" and re.search(r"\bfall at home (?:does |would )?(?:qualif(?:y|ies)|counts?|is (?:considered )?an accident|is covered)|\b(?:accident|qualif\w+) because it (?:is|meets)", y, re.I) and not re.search(r"\bif\b|when it|provided", y, re.I):
            p.append("says every fall at home is an accident; it is one only if it meets the definition, so say \"if\"")
        if rec["scenario"] == "S05" and re.search(r"\bno (?:other|further|more|additional) (?:deadline|time limit)", y, re.I):
            p.append("says there is no other deadline; leave that out")
        if rec["scenario"] == "S06" and t["act"] != "C1" and rec["_acc_pays"] and not re.search(r"\b(?:if|unless|beyond|more than|above)\b", y, re.I) and re.search(
                r"accident policy[^.?!]*\b(?:does not|doesn't|will not|won't|cannot)\b[^.?!]*\b(?:cover|pay)|(?:not|n't) (?:be )?(?:covered|paid) (?:by|under) (?:the|your) accident policy|accident policy[^.?!]*(?:not|n't) (?:cover|pay)", y, re.I):
            p.append("says the accident policy does not cover this, but its wording does pay medical expenses after an accident, up to a limit")
        if rec["scenario"] == "S05" and re.search(r"accident is (?:indeed )?covered", y, re.I):
            p.append("says the accident is covered; the wording only says how to claim, so say that they can make a claim")
    else:
        if waits(rec) and TENURE.search(y):
            p.append("says the customer has paid for several years, but then the waiting period would be over; say one year, or another fact (they declared it, they paid on time)")
        if rec["plan"] in ("S11-P5", "S11-P8") and re.search(r"\byears?\b|every year", y, re.I):
            p.append("talks about years, but the customer bought this policy only days ago; say that instead")
        if i == 1 and "a drink or two" in t["what"] and not re.search(r"\bdr[iau]nk|alcohol", y, re.I):
            p.append("does not mention the drink or two")
        nm = re.search(r"shows (?:his|her|their) [\w-]+, (\w+),? as the nominee", script["scene"])
        if i == 1 and nm and re.search(rf"\b{nm.group(1)}\b", y):
            p.append("names the nominee; the customer is asking who it is")
        if sums_up(t) and gap_call(T, i) and NO_CLAIM.search(y):
            p.append("sums up that it is not covered or not paid; the assistant can only say the wording does not mention it")
        wrong = "ma'am" if agent_address(rec) == "sir" else "sir"
        if re.search(rf"\b{re.escape(wrong)}\b", y, re.I):
            who = "a man" if agent_address(rec) == "sir" else "a woman"
            p.append(f"the assistant is {who}: call them \"{agent_address(rec)}\", not \"{wrong}\"")
        hang = re.search(r"\bwhat is (?:the )?use(?=\?)|\bto (?:a )?senior(?=[.,?!])(?<!a senior)|\bto senior\b|^\W*So,? confirm\b|\bto insurer\b", y, re.I)
        if hang:
            p.append(f"\"{hang.group(0)}\" is broken English; say it in a full, natural sentence (\"What is the use of this policy?\", \"Please let me speak to someone senior.\")")
        if any(re.search(r"\bsenior\b", c, re.I) and len(c.split()) < 5 for c in re.split(r"[.?!]", y)):
            p.append("asks for a senior in broken words; say a full polite sentence, for example \"Please let me speak to a senior person.\"")
        if listens(t) and asks_question(y):
            p.append("asked a question; the customer only listens in this turn: a short statement, no question")
        if listens(t) and re.search(r"\b(?:I (?:really |still )?need (?:help|treatment|the|my|some)|help me|please (?:help|tell|explain|check))\b", y, re.I):
            p.append("asks for help; the customer only reacts in this turn, in one short statement")
        if re.search(r"thank you for calling|good (morning|afternoon|evening)", y, re.I):
            p.append("greeted or thanked for calling; this is the middle of the call")
    if rec["scenario"] == "S08":
        for q in re.split(r"(?<=[.?!])\s+", y):
            if (re.search(r"until (?:the |your |this )?grace period (?:ends|is over|finishes|has ended)", q, re.I) and re.search(r"\b(?:not?|never|won't|isn't)\b", q, re.I)
                    or re.search(r"\b(?:pay\w*|renew\w*)\b[^.?!]*\bnow\b[^.?!]*\b(?:no (?:cover|claim)|not (?:be )?(?:available|payable|paid|covered|active)|(?:won't|isn't) (?:be )?(?:available|payable|paid|covered|active))", q, re.I)
                    and not re.search(r"\b(?:before|between|gap|till|days already|until (?:you|the premium|it|I|they))\b", q, re.I)):
                p.append("sounds as if paying now still leaves no cover; what is not covered is only the days before the premium is received")
                break
    nv = NO_VERB.search(y)
    if nv:
        p.append(f"\"{nv.group(0)}\" is clipped, like a note; say it as a complete sentence with every small word (\"the disease is excluded\", \"it pays the lower of\")")
    nf = G.named_feelings(body, t.get("tags") or []) if t["speaker"] == "Customer" else []
    if nf:
        p.append(f"said the feeling out loud ({', '.join(nf)}); never name a feeling, show it only through the words "
                 "(for example \"Forty-eight months? That is far too long.\" instead of \"I'm frustrated.\")")
    if t["speaker"] == "Agent":                    # 9 Dec 2026: acknowledgements never repeat in a call
        rep = G.repeated_ack(body, [texts[k] for k in range(i) if T[k]["speaker"] == "Agent" and texts[k]])
        if rep:
            p.append(rep)
    hw = G.heated_words(body) if t["speaker"] == "Customer" else []
    if hw:
        p.append(f"used judgement words ({', '.join(hw)}); repeat the fact instead (\"Five years I have paid, sir.\")")
    _, need = planned_beat(T, i, texts, "")
    if need:
        kind, phrase = need
        flat = " ".join(re.sub(r"[^a-z ]", " ", y.lower().replace("-", " ")).split())
        if " ".join(phrase.replace("-", " ").split()) not in flat:
            p.append(f"the planned figure is missing: say \"{phrase}\"" +
                     (" (the one figure the customer gets wrong)" if kind == "summary" else " (the right figure)"))
    for e in t.get("digits_spoken") or []:
        if " ".join(e.split()) not in " ".join(re.sub(r"[^a-z ]", " ", y.lower()).split()):
            p.append(f"the last four digits must be said digit by digit as \"{e}\"")
    return p


# ---------------------------------------------------------------- language check (10 Dec 2026, review of 100 calls)
POLISH_SYSTEM = ("You are a dialogue editor. You make drafts of phone calls between an insurance policy assistant and a customer in India sound like two real, "
                 "educated Indian English speakers talking. Return JSON only.")
POLISH_RULES = """The numbered lines above were written one at a time and many are stiff or clipped. Edit the call so that it reads as one natural conversation.
Rewrite every line that has any of these, and leave a line alone if it already sounds natural:
- missing small words (the, a, is, of, will, I, you, it), missing verbs or subjects, note-like or form-like wording ("Refund after deducting costs.", "Submit claim form, bills, report.",
  "So confirm, ...", "pay surgery claim next month", "to senior", "confirm with insurer", "what is use"): write full, flowing spoken sentences
- short choppy sentences in a row: join them with and, but, so, because, which
- stiff or legal wording ("You must notify", "The policy wording does not specify", "effective after endorsement"): say it the way a helpful person would ("You need to tell them", "The policy does not say")
- the assistant saying again what it has already said, or sir/ma'am more than once in a line, or a sentence starting "Sir, especially ..."
- the assistant not answering what the customer just asked, when the policy wording does answer it
- a customer line that does not follow from what was just said
Limits: the assistant says only what the policy wording says; add no fact, step, figure or promise. Do not change the meaning, any figure, or any correct sir/ma'am; a figure the customer gets wrong
on purpose stays wrong. A customer's lines stay short and human; hesitations (um, uh), "Haah," and short replies ("Okay.", "Two hours?") stay. Nobody names their own feeling. No Hindi.
A line may grow by about half, not more. Keep every [tag] and {mark} exactly as it is, in the same order; a {mark} stays right after a complete sentence. Words just before {cut} stay unfinished, without
a full stop. Commas, not dashes; no digits.
Return JSON only: {"fixes": [{"turn": 1, "text": "the whole rewritten line, with its tags and marks"}]}."""
MARKSEQ = re.compile(r"\[[^\]]*\]|\{[^}]*\}")


def polish_messages(rec, T, texts, mine):
    who = {"Customer": "Customer", "Agent": "Assistant"}
    lines = [f"{i + 1}. {who[t['speaker']]}: {x}" + ("" if i in mine else "   (fixed, do not change)") for i, (t, x) in enumerate(zip(T, texts))]
    word = ["POLICY WORDING (the only facts the assistant may state)", rec["excerpt"].strip(), ""]
    note = ["Careful: " + rec["_note"], ""] if rec.get("_note") else []
    return [{"role": "system", "content": POLISH_SYSTEM}, {"role": "user", "content": "\n".join([*word, *note, "THE CALL", *lines, "", POLISH_RULES])}]


def polish_apply(script, rec, T, texts, mine, raw):
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        fixes = json.loads(m.group(0))["fixes"] if m else []
    except (json.JSONDecodeError, KeyError, TypeError):
        return 0
    n = 0
    for f in fixes if isinstance(fixes, list) else []:
        i = f.get("turn", 0) - 1 if isinstance(f, dict) and isinstance(f.get("turn"), int) else -1
        new = re.sub(r"^(?:Customer|Assistant):\s*", "", f.get("text", "").strip()).translate(G.PLAIN) if i in mine and isinstance(f.get("text"), str) else ""
        if i in mine and (rec["scenario"] == "S01" and "how to report the injury" in T[i]["what"] or T[i].get("_cap") and only_acknowledges(T[i]) or T[i].get("cut") and T[i]["act"] == "C1" and wrong_topic(rec, T[i], random.Random(0))):      # written by code
            continue
        new = mend(new)
        old = texts[i] if i in mine else ""
        if (not new or new == old or MARKSEQ.findall(new) != MARKSEQ.findall(old) or sorted(G.spoken_numbers(G.plain(new))) != sorted(G.spoken_numbers(G.plain(old)))
                or len(new.split()) > 1.6 * len(old.split()) + 8 or re.search(r"[.!]\s*\{cut\}", new)):
            continue
        was = set(turn_problems(script, rec, T, i, old, texts[:i]))
        now = set(turn_problems(script, rec, T, i, new, texts[:i])) - was
        if G.plain(new).split().__len__() <= T[i].get("max_words", G.MAX_WORDS) + 12:      # natural sentences may run a little over the length
            now = {q for q in now if not re.match(r"\d+ words; keep", q)}
        if now:
            continue
        if any(not G.complete_thought(new[:k.start()]) for k in re.finditer(r"\{\s*bc", new)):
            continue
        texts[i] = new
        n += 1
    return n


def dedupe_acks(rec, T, texts, mine):
    """10 Dec 2026 (after run8): the whole-call rewrite can add a second "I understand", which failed the whole call. Swap the repeat for an unused line."""
    n = 0
    for i in sorted(mine):
        if T[i]["speaker"] != "Agent" or not texts[i]:
            continue
        x, earlier = texts[i], [texts[k] for k in range(i) if T[k]["speaker"] == "Agent" and texts[k]]
        for _ in range(3):
            if not G.repeated_ack(x, earlier):
                break
            parts = [q for q in re.split(r"(?<=[.!?])\s+|(?<=[\]}])\s+", x) if q]
            bad = next((q for q in parts if G.repeated_ack(q, earlier)), None)
            if bad is None:
                break
            new = None
            if len(bad.split()) <= 14 and "?" not in bad and bad[-1] in ".!" and not re.search(r"[\[{]|senior|speak", bad) and not RULE_WORDS.search(bad):
                k0 = T[i].get("_kind")
                pool = [a.format(s=sir(rec)) for a in ACKS[k0 if k0 in ACKS else "worry"]]
                new = next((a for a in pool if not G.repeated_ack(a, earlier) and a not in x), None)
            if new is None:
                for w in ("I can see", "I know", "I do see", "I realise"):
                    new = re.sub(r"\bI understand(?=[.,]| sir| ma'am)", "I see", bad)
                    new = re.sub(r"\bI understand\b", w, new)
                    if not G.repeated_ack(new, earlier):
                        break
            x = x.replace(bad, new, 1)
        seen = [0]
        def soft(m):
            seen[0] += 1
            return m.group(0) if seen[0] == 1 else "I can see"
        x = re.sub(r"\bI understand\b(?!\s*[.,])", soft, x)
        if x != texts[i]:
            texts[i] = x
            n += 1
    return n


# ---------------------------------------------------------------- backend wrapper
class SplitBackend:
    def __init__(self, inner, a):
        self.inner, self.a = inner, a
        self.mock = type(inner).__name__ == "MockBackend"   # G is a second copy of the module when run as __main__

    def _ask(self, jobs, seed, effort):
        if self.mock:
            out = []
            for j in jobs:
                t = j["rec"]["turns"][j["i"]]
                d = {"text": "This is a placeholder line, with a short phrase, and another one, and a last bit."}
                if t.get("digits_spoken"):
                    d["text"] = "It is " + " and ".join(t["digits_spoken"]) + "."
                if len(t.get("tags") or []) == 2:
                    d["first"] = "Oh, I see."
                if t.get("cut"):
                    d["unfinished"] = "and the next part is"
                out.append(json.dumps(d))
            return out
        return self.inner.generate(jobs, seed, effort=effort, structured=False)

    def generate(self, jobs, seed, effort=None, temperature=None, structured=True):
        if not jobs or "script" not in jobs[0]:          # the judge: straight to the model
            return self.inner.generate(jobs, seed, effort=effort, temperature=temperature, structured=structured)
        S = []
        for j in jobs:
            T = j["rec"]["turns"]
            S.append({"j": j, "T": T, "beats": [b for ph in j["script"]["narrative_flow"].values() for b in ph["dialogue_beats"]],
                      "texts": [], "mine": set(), "rng": random.Random(f"{seed}|{j['rec']['id']}"), "notes": []})
        for i in range(max(len(s["T"]) for s in S)):
            todo = []
            for s in S:
                if i >= len(s["T"]):
                    continue
                x = fixed_turn(s["j"]["rec"], s["T"], i, s["rng"])
                if x is not None:
                    s["texts"].append(place_bcs(x, s["T"][i], " ".join(s["texts"])))
                else:
                    todo.append(s)
                    s["mine"].add(i)
            fb = {id(s): None for s in todo}
            last = {}
            for k in range(self.a.turn_retries + 1):
                if not todo:
                    break
                reqs = [{"file": s["j"]["file"], "rec": s["j"]["rec"], "i": i,
                         "messages": turn_request(s["j"]["script"], s["j"]["rec"], s["T"], i, s["texts"], s["beats"], fb[id(s)])}
                        for s in todo]
                spk = [s["T"][i]["speaker"] for s in todo]
                # the assistant's answers get more thinking than the customer's reactions
                raws = []
                for who, eff in (("Agent", self.a.agent_effort), ("Customer", self.a.reasoning_effort)):
                    idx = [n for n, w in enumerate(spk) if w == who]
                    if idx:
                        got = self._ask([reqs[n] for n in idx], seed + 7919 * (i + 1) + 104729 * k, eff)
                        raws += list(zip(idx, got))
                raws = [r for _, r in sorted(raws)]
                nxt = []
                for s, raw in zip(todo, raws):
                    d = parse_turn(G.final_answer(raw) if not self.mock else raw)
                    if d is None:
                        fb[id(s)] = ["the answer was not JSON with a \"text\" field"]
                        last.setdefault(id(s), None)
                        nxt.append(s)
                        continue
                    x = place_bcs(assemble(s["j"]["rec"], s["T"], i, d, s["rng"]), s["T"][i], " ".join(s["texts"]))
                    probs = turn_problems(s["j"]["script"], s["j"]["rec"], s["T"], i, x, s["texts"])
                    if k == self.a.turn_retries and any("\"I understand\" was already said" in q for q in probs):   # 10 Dec 2026: was a whole failed call
                        x = re.sub(r"\bI understand(?=[,.]| sir| ma'am)", "I hear you", x)
                        x = re.sub(r"\bI understand\b", "I can see", x)
                    if k == self.a.turn_retries and any("recites the rule again" in q for q in probs):      # three tries failed: a plain refusal from the list
                        t9, r9 = s["T"][i], s["rng"]
                        said9 = " ".join(s["texts"])
                        acks = [a for a in HOLD_ACK if a[:20] not in said9] or HOLD_ACK
                        line = r9.choice(HOLD).format(ack=r9.choice(acks), s=sir(s["j"]["rec"]))
                        x = place_bcs(f"[{(t9.get('tags') or ['calm'])[-1 if len(t9.get('tags') or []) == 1 else 0]}] {line}" + (" " + r9.choice(HOLD_CUT) + " {cut}" if t9.get("cut") else ""), t9, said9) if len(t9.get("tags") or []) < 2 else x
                    last[id(s)] = x
                    if probs and k < self.a.turn_retries:
                        fb[id(s)] = probs
                        nxt.append(s)
                    else:
                        s["texts"].append(x)
                todo = nxt
            for s in todo:                                   # out of tries: keep the last version; the checks decide
                s["texts"].append(last.get(id(s)) or f"[{(s['T'][i].get('tags') or ['calm'])[0]}] ")
            print(f"  turn {i + 1}: done", flush=True)
        if not self.mock:
            raws = self._ask([{"file": s["j"]["file"], "rec": s["j"]["rec"], "i": 0,
                               "messages": polish_messages(s["j"]["rec"], s["T"], s["texts"], s["mine"])} for s in S], seed + 31337, "medium")
            got = [polish_apply(s["j"]["script"], s["j"]["rec"], s["T"], s["texts"], s["mine"], G.final_answer(r)) for s, r in zip(S, raws)]
            print(f"  language check: {sum(got)} lines corrected in {sum(g > 0 for g in got)} calls", flush=True)
            for s in S:
                dedupe_acks(s["j"]["rec"], s["T"], s["texts"], s["mine"])
        return [json.dumps({"turns": [{"turn": t["turn"], "text": x} for t, x in zip(s["T"], s["texts"])]}, ensure_ascii=False)
                for s in S]
