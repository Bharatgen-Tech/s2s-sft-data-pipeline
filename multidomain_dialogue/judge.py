"""Final judge (27 Dec 2026): a stronger, different model (Qwen3.5-397B-A17B) reads the WHOLE dialogue like a listener and scores
everything at once. Used by gen_dom.py as the last gate (judge(...) -> verdict, scores, per-turn issues with fixes), and standalone:
    python judge.py URLS_FILE DIR_OR_JSONL [N]      score N passing dialogues, print a summary (for testing / auditing a pool)"""
import json, re, random, sys, urllib.request, time, glob, os, collections

JUDGE = """You are the final quality judge for a dataset of realistic Indian two-person conversations (Indian English, phone or in person),
used to train a duplex speech model. Read the whole conversation as a careful Indian listener would and judge it strictly.

DATASET CONVENTION (not a flaw): every conversation is in Indian English, as many Indians speak on calls and with friends, with at most a few
common Hindi or regional words. Do not penalise the use of English itself; do judge whether this speaker's English (simple or fluent, formal
or casual) fits their age, education and region. The "Background" is what the caller lived through; friends may or may not already know it.
Score generously when the talk is plausible; flag only what a careful Indian listener would actually find wrong.

First, follow WHO KNOWS WHAT turn by turn: a speaker knows only what was said earlier, what their role would really see (an agent sees an
account only after the caller gave an ID and the agent checked it), and what people who know each other already know (friends and family
know each other's names). Then score each axis 1-10 (10 = indistinguishable from a real Indian conversation of this kind):
- naturalness: sounds spoken, not written; real rhythm, short turns where people are short, no stock phrases, no robotic agent, no over-politeness
- facts: every fact, rule, scheme, process, price level, medicine, law or technology claim is correct for India today (score 10 if no claims)
- logic: each line follows from the last; nobody knows what they could not know yet; no repeats; questions get answered; the ending fits
- roles: each speaker stays in role; the relationship fits the situation (friends talk like friends, an agent like an agent); register fits
  (no 'arre/yaar/bhai' to a stranger or agent; no 'sir/ma'am' between friends); verification only when the agent must open the caller's account
- indian_realism: people, places, money, institutions, habits and words are what Indians in this situation really say and do; no foreign defaults
- emotion: the feelings fit the situation and move for a reason (what the other person just said); not flat, not random jumps
- situation_fit: it is really about the given situation and cause, specific and concrete, not generic filler
Also check every rule in RULES below (CC = customer-care/service call, EV = everyday talk between people who know each other, HL = helpline/doctor/officer).
List every concrete problem: the turn number, the rule id, the exact quoted words, and a fix (what that turn should say instead, same function, natural).
Do not invent problems: quote the words or leave it out.
Scale: 9-10 = could be a real recording; 7-8 = good, only small flaws a listener would forgive; 5-6 = noticeably scripted or one real error;
3-4 = several errors; 1-2 = broken. Judge only this one conversation (rules about the whole corpus, like how often calls stay unresolved, do not apply).
Only flag real problems a careful Indian listener would notice; do not flag the transcript format or the annotations.
Severity is strict about real breaks and lenient about style. NOT major: a turn that breaks off with an em dash (—) because the other person cuts in (that is intended); anything about how much Hindi is used (the language setting decides it), addressing someone by first name,
a slightly blunt or informal line, a plausible procedure detail, one dummy-looking number, a missing company name, a slightly formal or casual opening,
a stock phrase, one emotion label that is a bit off, a turn that could be shorter, a minor procedure step skipped. Major (examples): a caller says an ID, account, order or card number (or its last digits) that nobody asked for;
an agent asks for an ID when nothing in the call needs the caller's own record;
a speaker changes their own number or fact without reason; knows a ticket number or detail before it was given; a friend or relative
talks with an official's authority; a wrong fact; a line that makes no sense after the previous one; wrong name or kinship word;
'arre/yaar' to a stranger; a literary or jokey metaphor no Indian would say in this situation; the premise is absurd.
Old definition, for reference: "major" = a listener would stop believing it (a speaker knows what they could not, a wrong fact, wrong person or role, a line that
makes no sense, wrong register to a stranger, the premise is absurd); "minor" = could be better but a real person might say it.
Before calling something a knowledge slip, check whether the speaker could plausibly know it (friends share news; the caller lived it).
Verdict "pass" if there is no major issue (minor issues are fine). (Scores are for reporting only.)
Ignore: verdict "pass" only if every axis is at least 7 and there is no factual error, no knowledge slip and no role or register error.
Return ONLY JSON: {"scores": {"naturalness": n, "facts": n, "logic": n, "roles": n, "indian_realism": n, "emotion": n, "situation_fit": n},
"issues": [{"turn": int, "rule": str, "axis": str, "severity": "major"|"minor", "quote": str, "issue": str, "fix": str}], "verdict": "pass"|"fail", "summary": "one sentence"}"""
JUDGE += "\nRULES:\n" + open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "checklist_rules.txt")).read().replace("**", "")
AXES = ["naturalness", "facts", "logic", "roles", "indian_realism", "emotion", "situation_fit"]

_U = {"t": 0, "u": []}
def _urls(src):
    if not src.startswith("@"): return [u for u in src.split(",") if u.strip()]
    if time.time() - _U["t"] > 300:
        try: _U["u"] = [u.strip() for u in open(src[1:]).read().replace("\n", ",").split(",") if u.strip()] or _U["u"]
        except Exception: pass
        _U["t"] = time.time()
    return _U["u"]

def render(d):
    c = d["card"]; lines, meta = [], []
    for i, u in enumerate(d["utterances"]):
        bc = " ".join(str(b.get("text", b) if isinstance(b, dict) else b) for b in (u.get("backchannels") or []))
        lines.append(f"{i}. {u['speaker']}: {u['text']}")
        meta.append(f"{i}: {u.get('emotion', '')}{', cuts in' if u.get('interrupts') else ''}{', listener backchannels: ' + bc if bc else ''}")
    head = (f"Domain: {c['domain']}. Situation: {c['situation']}.\n"
            f"Language setting for this talk (follow it, do not ask for more or less Hindi): {c.get('code_switch', '')}. Medium: {c.get('medium', 'phone')}. {c.get('relationship', '')}\n"
            f"Speakers: {c['caller']['name']} ({c['caller']['gender']}, {c['caller'].get('desc', '')}) and {c['agent']['name']} ({c['agent']['gender']}, {c['agent']['role']}).\n"
            f"Scenario seed (a generic story; names, jobs or places in it may differ from these speakers, that is fine): {c.get('cause', '')}")
    return (head + "\n\nTRANSCRIPT (spoken words only):\n" + "\n".join(lines) +
            "\n\nANNOTATIONS (metadata for you, NOT spoken, never flag them as meta-text): per-turn emotion the line is voiced with, cut-ins, backchannels\n" + "\n".join(meta))

def judge(d, url_src, model="judge", timeout=600):
    extra = dict(chat_template_kwargs={"enable_thinking": os.environ.get("JTHINK") == "1"}) if "gpt-oss" not in model else dict(reasoning_effort="medium")
    b = json.dumps(dict(model=model, messages=[{"role": "system", "content": JUDGE}, {"role": "user", "content": render(d)}], temperature=0.1, max_tokens=int(os.environ.get("JMAX", "6000")), **extra)).encode()
    for _ in range(3):
        try:
            U = _urls(url_src)
            t = json.load(urllib.request.urlopen(urllib.request.Request(random.choice(U), b, {"Content-Type": "application/json"}), timeout=timeout))["choices"][0]["message"]["content"]
            t = t.split("</think>")[-1]; i = t.rfind('{"scores"'); i = i if i >= 0 else t.find("{")
            o = json.loads(t[i:t.rindex("}") + 1])
            sc = {k: float(o.get("scores", {}).get(k, 0)) for k in AXES}
            iss = [i for i in o.get("issues", []) if isinstance(i, dict)]
            ok = not any(str(i.get("severity", "")).lower() == "major" for i in iss)
            return dict(verdict="pass" if ok else "fail", scores=sc, issues=iss, summary=o.get("summary", ""))
        except Exception as e:
            err = str(e)
    return dict(verdict="error", scores={}, issues=[], summary=err[:200])

RW = """You rewrite ONE Indian conversation so it sounds like a real recording of these two people, fixing every listed problem.
Keep: the same turns (you may add at most 2 short closing turns at the end so it ends naturally), the same speaker for each turn, each turn's emotion (show it in the words), the situation and the cause
(adapted to these people), any digits/IDs already in the draft. Change anything else: wording, what is asked, what is known when.
Rules: Indian English as these people really speak it (age, education, region, relationship); short spoken turns, fragments, small
disfluencies where natural; nobody knows what they could not know yet; no repeats; a friend or relative is not an expert or agent;
service agents sound like real Indian call-centre staff, not robots; no stock empathy; no cute metaphors; facts must be true for India;
a call ends naturally. Return ONLY JSON {"turns": [{"spk": "S1"|"S2", "text": str}]} with the same turns (plus at most 2 closing turns)."""
LANG = {"Pure English": "pure English only: not a single Hindi or regional word (no haan, achha, ji, na, arre, yaar)",
        "English with Indian terms": "English with at most one or two common Indian words in the whole talk (haan, achha, ji, na); never a Hindi phrase or sentence"}
def rewrite(d, url_src, timeout=900):
    c = d["card"]; iss = (c.get("judge") or {}).get("issues") or []
    probs = "\n".join(f"- turn {i.get('turn')}: {i.get('issue')} -> {i.get('fix')}" for i in iss) or "- (none listed; make it natural)"
    b = json.dumps(dict(model="judge", messages=[{"role": "system", "content": RW}, {"role": "user", "content": f"{render(d)}\n\nRelationship: {c.get('relationship', '')}\nMedium: {c.get('medium', 'phone')}\nLANGUAGE (must follow): {LANG.get(c.get('code_switch', ''), c.get('code_switch', ''))}\nNUMBERS: write every number, amount, date and digit in words (two hundred rupees, nine eight four five), never digits or symbols.\n\nPROBLEMS:\n{probs}"}],
                        temperature=0.7, max_tokens=6000, chat_template_kwargs={"enable_thinking": False})).encode()
    t = json.load(urllib.request.urlopen(urllib.request.Request(random.choice(_urls(url_src)), b, {"Content-Type": "application/json"}), timeout=timeout))["choices"][0]["message"]["content"]
    T = json.loads(re.search(r"\{.*\}", t, re.S).group(0))["turns"]; n0 = len(d["utterances"])
    if not (n0 <= len(T) <= n0 + 2): return None
    U = json.loads(json.dumps(d["utterances"]))
    for u, x in zip(U, T): u["text"] = str(x.get("text", u["text"])).strip()
    names = {d["card"]["caller"]["name"].split()[0].lower(): "S1", d["card"]["agent"]["name"].split()[0].lower(): "S2"}
    for x in T:
        s = str(x.get("spk", "")).strip()
        x["spk"] = s if s in ("S1", "S2") else names.get(s.split()[0].lower() if s else "", None)
    for x in T[n0:]:
        if x["spk"] is None: x["spk"] = "S2" if U[-1]["spk"] == "S1" else "S1"
        last = [u for u in U if u["spk"] == x.get("spk")] or U
        U.append(dict(spk=x.get("spk", "S1"), speaker=last[-1]["speaker"], text=str(x.get("text", "")).strip(), emotion=last[-1].get("emotion", "neutral"), interrupts=False, problems=[], hold=None, added="closing"))
    return U

if __name__ == "__main__":
    import concurrent.futures as cf
    src, path = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    F = glob.glob(f"{path}/**/*.json", recursive=True) if os.path.isdir(path) else []
    D = []
    for f in random.Random(0).sample(F, min(len(F), N * 4)):
        try:
            d = json.load(open(f))
            if d.get("status") == "pass": D.append(d)
        except Exception: pass
        if len(D) >= N: break
    with cf.ThreadPoolExecutor(64) as ex: R = list(ex.map(lambda d: judge(d, "@" + src if not src.startswith("@") else src, model=os.environ.get("JMODEL", "judge")), D))
    v = collections.Counter(r["verdict"] for r in R); print("verdicts", dict(v))
    for k in AXES: print(f"  {k:15s} mean {sum(r['scores'].get(k, 0) for r in R) / max(1, len(R)):.2f}")
    ax = collections.Counter(i.get("axis") for r in R for i in r["issues"]); print("issues by axis", dict(ax))
    out = path.rstrip("/") + "_judge.jsonl"
    with open(out, "w") as f:
        for d, r in zip(D, R): f.write(json.dumps(dict(id=d["id"], domain=d["card"]["domain"], **r), ensure_ascii=False) + "\n")
    print("wrote", out)

COMPOSE = """You write ONE realistic Indian conversation for a speech dataset: it must sound like a real recording of these two people.
Think first about who they are, what each knows at each moment, how they really talk (age, education, region, relationship, mood), and what
would actually happen. Then write it. Follow the PLAN's turns: same number of turns (you may add up to 2 short closing turns), same speaker
order, each turn's act and emotion (show emotion in the words, never name it). Short spoken turns, fragments, small natural disfluencies,
interruptions marked by ending a cut-off turn with an em dash. The judge will check every rule below; obey all of them.
""" + JUDGE[JUDGE.index("RULES:"):] + """
Return ONLY JSON {"turns": [{"spk": "S1"|"S2", "text": str}]}."""
def compose(card, beats, setting, url_src, timeout=1200):
    plan = "\n".join(f"{k}. {b['spk']}: {b.get('goal') or b.get('act') or ''} (emotion: {b.get('emo') or b.get('emotion', '')})" for k, b in enumerate(beats))
    c = card
    user = (f"Domain: {c['domain']}. Situation: {c['situation']}. Cause (adapt to these people): {c.get('cause', '')}\nSetting: {setting}\n"
            f"S1 {c['caller']['name']} ({c['caller']['gender']}, {c['caller'].get('desc', '')})\nS2 {c['agent']['name']} ({c['agent']['gender']}, {c['agent']['role']})\n"
            f"Relationship: {c.get('relationship', 'caller and service staff, strangers')}\nMedium: {c.get('medium', 'phone')}\n"
            f"LANGUAGE (must follow): {LANG.get(c.get('code_switch', ''), c.get('code_switch', ''))}\nNUMBERS: every number, amount, date and digit in words.\n"
            f"IDs the caller may give if asked: {json.dumps(c.get('ids', {}))}\n\nPLAN (turns):\n{plan}")
    b = json.dumps(dict(model="judge", messages=[{"role": "system", "content": COMPOSE}, {"role": "user", "content": user}], temperature=0.8, max_tokens=24000,
                        chat_template_kwargs={"enable_thinking": True})).encode()
    t = json.load(urllib.request.urlopen(urllib.request.Request(random.choice(_urls(url_src)), b, {"Content-Type": "application/json"}), timeout=timeout))["choices"][0]["message"]["content"]
    t = t.split("</think>")[-1]; i = t.rfind('{"turns"'); i = i if i >= 0 else t.find("{")
    T = json.loads(t[i:t.rindex("}") + 1])["turns"]
    names = {c["caller"]["name"].split()[0].lower(): "S1", c["agent"]["name"].split()[0].lower(): "S2"}
    U = []
    for k, x in enumerate(T):
        s = str(x.get("spk", "")).strip(); s = s if s in ("S1", "S2") else names.get(s.split()[0].lower() if s else "", "S1" if k % 2 == 0 else "S2")
        bb = beats[k] if k < len(beats) else {}
        U.append(dict(spk=s, speaker=c["caller"]["name"] if s == "S1" else c["agent"]["name"], text=str(x.get("text", "")).strip(), emotion=bb.get("emo") or bb.get("emotion") or (U[-2]["emotion"] if len(U) > 1 else "neutral"),
                      interrupts=False, problems=[], hold=bb.get("hold")))
    return U

COMPOSE2 = """You write ONE realistic Indian conversation for a speech dataset: it must sound like a real recording of these two people.
Think first: who they are, what each knows at each moment, how they really talk (age, education, region, relationship, mood), and what
would actually happen in India. Then write it like real speech: contractions (it's, don't, I'll); mostly simple full sentences, with an occasional fragment
("Since when?", "Yesterday only.") but never a telegraphic run like "Twins born. Name missing."; turn lengths vary; small natural
disfluencies (um, uh, I mean, a restart) where they fit; sometimes a turn cut off with an em dash when the other cuts in.
Feelings change only for a reason (what the other just said or did); most lines are ordinary; nobody snaps without cause.
Use real Indian brand and company names where people would really say them (Airtel, Jio, SBI, HDFC, Flipkart, Swiggy, Apollo, IRCTC...);
an agent names their own company in the greeting; what you say about a real brand must be plausible and not defamatory.
Label each turn with the emotion its voice should carry (one word: neutral, warm, calm, curious, worried, anxious, frustrated, angry,
annoyed, sad, relieved, happy, excited, grateful, confused, surprised, doubtful, apologetic, reassuring).
The judge will check every rule below; obey all of them.
""" + JUDGE[JUDGE.index("RULES:"):] + """
Return ONLY JSON {"turns": [{"spk": "S1"|"S2", "text": str, "emotion": str}]}."""
CUTS = {"caller cuts in once": "CUT-IN (must include): once, while S2 is mid-sentence, S1 cuts in. Write S2's turn so it breaks off mid-word or mid-sentence ending with an em dash (—); S1's next turn reacts at once (\"Wait—\", \"No no, I mean\", \"Haan but\", or answers what they guessed).\n",
        "caller cuts in twice": "CUT-INS (must include): twice, while S2 is mid-sentence, S1 cuts in. Each time write S2's turn so it breaks off ending with an em dash (—); S1's next turn reacts at once (impatience, a guess, a correction).\n",
        "agent cuts in to clarify": "CUT-IN (must include): once, while S1 is rambling or reading something wrong, S2 cuts in to clarify; S1's turn breaks off ending with an em dash (—).\n",
        "agent keeps talking over caller briefly": "CUT-IN (must include): once S1 starts to object while S2 is still talking; S2's turn breaks off ending with an em dash (—) and S1 jumps in.\n"}
FEEL = {"Agriculture": "farmers' feelings are real and earthy: worry about rain, pests, prices or a loan; hope when advice makes sense; relief and pride at a good crop or a fair price; warmth, teasing and blessings between fellow farmers and family; frustration with middlemen or delays. Show it in plain words and village life, not speeches."}
def compose2(card, sr, setting, url_src, timeout=1200):
    c = card; n = len(sr.get("plan") or []) or c.get("turns", 10)
    user = (f"Domain: {c['domain']}. Situation: {c['situation']}. What happened (adapt to these people): {c.get('cause', '')}\nSetting: {setting}\n"
            f"S1 {c['caller']['name']} ({c['caller']['gender']}, {c['caller'].get('desc', '')})\nS2 {c['agent']['name']} ({c['agent']['gender']}, {c['agent']['role']})\n"
            f"Relationship: {c.get('relationship', 'caller and service staff, strangers')}\nMedium: {c.get('medium', 'phone')}\n"
            + ("" if c.get("peer_known") else f"WHO KNOWS WHICH NAME: they are strangers. {c['agent']['name'].split()[0]} does not know the caller's name until the caller says it; {c['caller']['name'].split()[0]} does not know the agent's name until the agent says it in the greeting. Never use a name before it was said.\n")
            + (f"VERIFIED FACTS (true for India; any rule, scheme, process, timeline or number the agent states must come from these; if something is not covered, the agent says what they will check or gives only general, safe guidance): {' | '.join((c.get('_facts') or [])[:14])}\n" if c.get('_facts') else "") +
            (f"FEELINGS: {FEEL[c['domain']]}\n" if c['domain'] in FEEL else "") +
            f"LANGUAGE (must follow): {LANG.get(c.get('code_switch', ''), c.get('code_switch', ''))}\nNUMBERS: every number, amount, date and digit in words.\n"
            + (f"ACCOUNT CHECK: the agent must open this caller's own record, so at a natural point the agent asks for ONE identifier and the caller gives it then (never before being asked): {json.dumps(c.get('ids', {}))}\n"
               if c.get("ids") and "ending of the relevant" in c.get("verification", "") else "NO ID NUMBERS in this talk: nobody asks for or says any account, order, card, booking or ID number or its last digits.\n") +
            CUTS.get(c.get("barge_in", "none"), "") +
            f"SHAPE: {sr.get('pattern_name', '')}; S1 starts {sr.get('emotion_start', '')} and ends {sr.get('emotion_end', '')}; about {max(12, n)} to {max(12, n) + 8} turns (a full real conversation, not a summary); {c.get('first_speaker', 'S1')} speaks first.")
    b = json.dumps(dict(model="judge", messages=[{"role": "system", "content": COMPOSE2}, {"role": "user", "content": user}], temperature=0.8, max_tokens=24000,
                        chat_template_kwargs={"enable_thinking": True})).encode()
    t = json.load(urllib.request.urlopen(urllib.request.Request(random.choice(_urls(url_src)), b, {"Content-Type": "application/json"}), timeout=timeout))["choices"][0]["message"]["content"]
    t = t.split("</think>")[-1]; i = t.rfind('{"turns"'); i = i if i >= 0 else t.find("{")
    T = json.loads(t[i:t.rindex("}") + 1])["turns"]
    names = {c["caller"]["name"].split()[0].lower(): "S1", c["agent"]["name"].split()[0].lower(): "S2"}; U = []
    for k, x in enumerate(T):
        s = str(x.get("spk", "")).strip(); s = s if s in ("S1", "S2") else names.get(s.split()[0].lower() if s else "", "S1" if k % 2 == 0 else "S2")
        tx = str(x.get("text", "")).strip()
        U.append(dict(spk=s, speaker=c["caller"]["name"] if s == "S1" else c["agent"]["name"], text=tx, emotion=str(x.get("emotion", "neutral")).lower(),
                      interrupts=bool(U and U[-1]["text"].endswith("—")), problems=[], hold=None))
    return U
