"""Final judge (27 Dec 2026): a stronger, different model (Qwen3.5-397B-A17B) reads the WHOLE dialogue like a listener and scores
everything at once. Used by gen_dom.py as the last gate (judge(...) -> verdict, scores, per-turn issues with fixes), and standalone:
    python judge.py URLS_FILE DIR_OR_JSONL [N]      score N passing dialogues, print a summary (for testing / auditing a pool)"""
import threading, time
import json, re, random, sys, urllib.request, time, glob, os, collections, threading, inspect
TOK = threading.local()   # per-thread token ledger: TOK.log = [(stage, prompt_tokens, completion_tokens, seconds)]
HI = os.environ.get("HINDI") == "1"
_TSCH = {"type": "object", "properties": {"turns": {"type": "array", "items": {"type": "object", "properties": {"spk": {"type": "string", "enum": ["S1", "S2"]}, "len": {"type": "string", "enum": ["S", "M", "L"]}, "text": {"type": "string"}, "emotion": {"type": "string"}}, "required": ["spk", "text"]}}}, "required": ["turns"]}
HI_WRITE = """

LANGUAGE OVERRIDE (stronger than anything above about English): these two people speak HINDI with each other. Write every "text" directly in natural spoken Hindi (Hindustani) in Devanagari, thought in Hindi from the start, never translated from English: how a real person of that age, town, education and relationship talks. %s No textbook or office-letter words (हेतु, कृपया, धनराशि, तत्पश्चात), no Latin letters, no digits: numbers as spoken Hindi words. आप to strangers, customers, elders and officers; तुम or तू only between people who would; the same all through for each pair. Verb endings match each speaker's own gender. Hindi fillers (अ..., मतलब, वो..., देखो ना) instead of um, uh, I mean. End sentences with a full stop (.), questions with "?". Emotion labels stay in English. Turn lengths and cut-ins as asked above. An office or company answers the way it really does in Hindi, in the agent's own words and different from call to call. Everything the agent says must be true for India today."""
HI_MIX = {"Everyday Hindi": "English words only where Indians really use them in Hindi talk (मोबाइल, बिल, डॉक्टर, रिचार्ज, फॉर्म), in Devanagari.",
          "Hindi mixed with English": "These two are city people who mix a lot of English words and short phrases into Hindi sentences the way young office-goers and students do (यार मेरा प्लान कैंसल हो गया, एक्चुअली बात ये है), all in Devanagari; the grammar stays Hindi."}
HI_JUDGE = """

THIS CONVERSATION IS IN HINDI (Devanagari). Judge it as a native Hindi speaker from the speakers' region would, with everything above, and also flag as major: word-for-word translation from English; textbook or Sanskritised words nobody says aloud; a verb ending that does not match the speaker's gender; mixing आप and तुम to the same person; wrong or missing postposition; Latin letters or digits. English words Indians really use inside Hindi are fine. Write "issue" in English and "fix" in Hindi."""
def _post(url, b, timeout, stage=None):
    _bud = os.environ.get("JBUD" if stage == "judge" else "CBUD")   # 29 Dec: hard cap on reasoning tokens (server needs --reasoning-parser qwen3 --reasoning-config). Judge capped at 3000 agreed with two full judgings 122/160 each; the two full ones agree 120/160
    if _bud and int(_bud) > 0:
        _o = json.loads(b)
        if (_o.get("chat_template_kwargs") or {}).get("enable_thinking"): _o["thinking_token_budget"] = int(_bud); b = json.dumps(_o).encode()
    if HI:
        _o = json.loads(b); _s = _o["messages"][0]["content"]; _mix = HI_MIX.get(getattr(TOK, "mix", ""), HI_MIX["Everyday Hindi"])
        if stage == "judge": _o["messages"][0]["content"] = _s + HI_JUDGE
        else:
            _o["messages"][0]["content"] = _s + HI_WRITE % _mix; _o["messages"][1]["content"] += HI_WRITE % _mix; _o["max_tokens"] = max(_o.get("max_tokens", 0), 9000)
            _o["response_format"] = {"type": "json_schema", "json_schema": {"name": "turns", "schema": _TSCH}}   # 12% of Hindi answers in the pilot were broken JSON
        b = json.dumps(_o).encode()
    t0 = time.time(); r = json.load(urllib.request.urlopen(urllib.request.Request(url, b, {"Content-Type": "application/json"}), timeout=timeout)); u = r.get("usage") or {}
    if not hasattr(TOK, "log"): TOK.log = []
    TOK.log.append((stage or inspect.stack()[1].function, u.get("prompt_tokens", 0), u.get("completion_tokens", 0), round(time.time() - t0, 1)))
    return r["choices"][0]["message"]["content"]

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
_LOAD = {}; _LOAD_T = [0.0]; _LOAD_LOCK = threading.Lock()
def _pick(U):   # 28 Dec: least-loaded judge (running + waiting from vLLM metrics, refreshed every 15 s) instead of random; random queues left restarted/faster judges idle while others had 300 waiting
    import urllib.request, re as _re
    with _LOAD_LOCK:
        if time.time() - _LOAD_T[0] > 15:
            _LOAD_T[0] = time.time()
            for u in U:
                try:
                    m = urllib.request.urlopen(u.split("/v1/")[0] + "/metrics", timeout=3).read().decode()
                    _LOAD[u] = sum(float(x) for x in _re.findall(r"^vllm:num_requests_(?:running|waiting)\{[^}]*\} ([0-9.]+)", m, _re.M))
                except Exception: _LOAD[u] = 1e9
        c = sorted(U, key=lambda u: (_LOAD.get(u, 0), random.random()))[:2]
        u = random.choice(c); _LOAD[u] = _LOAD.get(u, 0) + 1
    return u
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
    b = json.dumps(dict(model=model, messages=[{"role": "system", "content": JUDGE + ("\n\nThink efficiently: check the rules against the transcript in at most ~400 words of reasoning, then output the JSON." if os.environ.get("JBRIEF") == "1" else "")}, {"role": "user", "content": render(d)}], temperature=0.1, max_tokens=int(os.environ.get("JMAX", "6000")), **extra)).encode()
    for _ in range(3):
        try:
            U = _urls(url_src)
            t = _post(_pick(U), b, timeout, "judge")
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
Keep: the same turns (you may add at most 2 short closing turns at the end so it ends naturally), each turn's length (a long turn stays long, a two-word turn stays two words, unless the length is the problem), the same speaker for each turn, each turn's emotion (show it in the words), the situation and the cause
(adapted to these people), any digits/IDs already in the draft. Change anything else: wording, what is asked, what is known when.
Rules: Indian English as these people really speak it (age, education, region, relationship); short spoken turns, fragments, small
disfluencies where natural; nobody knows what they could not know yet; no repeats; a friend or relative is not an expert or agent;
service agents sound like real Indian call-centre staff, not robots; no stock empathy; no cute metaphors; facts must be true for India;
a call ends naturally. Return ONLY JSON {"turns": [{"spk": "S1"|"S2", "text": str}]} with the same turns (plus at most 2 closing turns)."""
LANG = {"Pure English": "pure English only: not a single Hindi or regional word (no haan, achha, ji, na, arre, yaar)",
        "English with Indian terms": "English with at most one or two common Indian words in the whole talk (haan, achha, ji, na); never a Hindi phrase or sentence"}
def rewrite(d, url_src, timeout=900):
    TOK.mix = d["card"].get("code_switch", "")
    c = d["card"]; iss = (c.get("judge") or {}).get("issues") or []
    probs = "\n".join(f"- turn {i.get('turn')}: {i.get('issue')} -> {i.get('fix')}" for i in iss) or "- (none listed; make it natural)"
    b = json.dumps(dict(model="judge", messages=[{"role": "system", "content": RW}, {"role": "user", "content": f"{render(d)}\n\nRelationship: {c.get('relationship', '')}\nMedium: {c.get('medium', 'phone')}\nLANGUAGE (must follow): {LANG.get(c.get('code_switch', ''), c.get('code_switch', ''))}\nNUMBERS: write every number, amount, date and digit in words (two hundred rupees, nine eight four five), never digits or symbols.\nDO NOT USE: Thank you for calling; How may I help you; I understand; Have a good day; on the line; last four digits; I will wait for; May I have your (ask in other words).\n\nPROBLEMS:\n{probs}"}],
                        temperature=0.7, max_tokens=6000, chat_template_kwargs={"enable_thinking": False})).encode()
    t = _post(_pick(_urls(url_src)), b, timeout)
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
    t = _post(_pick(_urls(url_src)), b, timeout)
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
A longer call gets long through real content (a back-story, a misunderstanding cleared up, a side worry, the other person checking something,
a small digression), never through a chain of one-line question-answer pairs; vary turn length, and let the caller sometimes talk for three or four sentences.
Places must fit the scenario's state (a Gujarat farmer's village is in Gujarat); state facts must fit that state (Maharashtra's official language is Marathi).
Nobody adds "ji" to their own name. The calmer speaker's emotion still moves with what they hear (concerned, surprised, amused, warm, firm), not "calm" on every line.
Less-educated or rural speakers talk in simple FULL sentences with Indian English grammar ("Sir, the leaves are becoming yellow only", "I sprayed neem yesterday evening"),
never clipped note-style fragments ("Leaves turning yellow patches." "Mostly new growth, sudden.").
Advice and information lines with no customer account (Kisan Call Centre, citizen/info helplines, tele-medicine advice, legal aid advice) never "verify" the caller: no mobile number, ID or account checks; they just ask what is needed to give advice (crop, district, symptoms).
If the other person already greeted you by name, do not introduce yourself again ("It's Abhishek") on a call between people who know each other; friends also speak in full casual sentences, not telegram fragments.
Name a government scheme, programme, mission or portal ONLY if it is in the facts given or is a well-known national one (PM-KISAN, PMFBY, Kisan Credit Card, Ayushman Bharat, MIDH...). Never make up a scheme name: if unsure, describe it plainly ("the horticulture department gives a subsidy, ask at the KVK").
If the agent asks for something (order ID, registered mobile, address, date), the caller answers it in the very next turn (numbers spoken naturally, e.g. "it is nine eight four one, two two..."), or says they do not have it and the agent offers another way (name + pin code, the SMS link). Never leave a request unanswered, and the agent does account-specific actions only after getting what it asked for.
VERIFIED FACTS are background notes, not lines: use one only when the other person needs it, said the way this person would say it to them ("You can get a free lawyer from us, ma'am, if your income is low"), never read out word for word.
On a phone call to a company, office or helpline the caller never starts with the problem: if the caller speaks first it is only a "Hello?" or a check that someone is there, and the problem comes after the other side has answered.
"That is correct" is not an answer to a plan or a goodbye.
Avoid stock lines that appear in every dataset: no "I understand", "Do not worry"/"Don't worry", "Take care", "Is there anything else",
"Thank you for calling", "How may I help you" unless this exact moment truly needs it, and never more than once; show understanding through a concrete reply instead.
Agents greet the way real Indian call centres do, and vary it ("Airtel, Priya here, bataiye", "Hello, Apollo pharmacy", "Yes, City Hospital front desk").
Friends and family talk from feeling and half-knowledge ("I think", "someone told me", "no idea yaar"), never in official sentences
("There is no fixed deadline", "Each institution sets its own...", "The helpline only forwards complaints").
Experts answer like real Indian experts: a Kisan Call Centre expert names the standard chemical and the usual dose per litre or per acre,
a doctor or pharmacist says the usual medicine class and when to come in, a lawyer names the exact forum or section; they add a sensible caution,
but never hide behind "I cannot prescribe" or "follow the label" when a real expert would simply tell them. Use the agency's real name (Kisan Call Centre, not "Farmer Call Centre").
A good agent sounds like a person, not a policy: when the caller is upset or in trouble, show it in words at least once ("Oh, that's bad",
"I'm sorry, I know it's hard"), give one concrete next step they can do today, and never brush them off with "it is the protocol" or "as per guidelines".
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
GREETS = ["<Company>, <Name> here.", "Hello, <Company>, <Name> speaking, bataiye.", "<Company> helpline, good morning.", "Haan ji, <Company>.",
          "Hello, this is <Name> from <Company>.", "<Company>, yes, tell me.", "Good evening, <Company>, <Name>.", "Hello? <Company> support, <Name> on the line.",
          "Namaste, <Company>, <Name> speaking.", "Yes, hello, <Company> customer desk."]
def _cuts(c):   # 28 Dec: counts per side from the card (situation-dependent, 0-5)
    a, b = c["cuts"].get("S1", 0), c["cuts"].get("S2", 0)
    if not a + b: return "NO CUT-INS in this talk: people wait for each other to finish.\n"
    w = lambda n: "once" if n == 1 else "twice" if n == 2 else f"{n} times"
    s = []
    if a: s.append(f"S1 cuts in on S2 {w(a)} (impatience, a correction, jumping ahead, excitement)")
    if b: s.append(f"S2 cuts in on S1 {w(b)} (to clarify, stop a wrong step, or out of excitement)")
    return ("CUT-INS (must include, spread over the talk, not in a row): " + "; ".join(s) +
            ". Each time the interrupted turn breaks off mid-word or mid-sentence ending with an em dash (—) and the next turn reacts at once.\n")
BANNED = ["I understand", "How may I help you", "How can I help you", "Thank you for calling", "Is there anything else", "Do not worry", "Don't worry", "Take care", "Sorry to hear that", "I apologize for the inconvenience", "Hello, is this", "Let me check the", "You will get a", "Thank you for your patience"]   # 28 Dec 13:00 audit: openings 13% "Hello, is this"
def _style(c):
    r = random.Random(c.get("caller", {}).get("name", "") + c.get("situation", ""))
    _ALW = ("I understand", "Hello, is this", "Thank you for calling", "How may I help you", "on the line", "last four digits", "That is correct"); b = list(_ALW) + r.sample([x for x in BANNED if x not in _ALW], 7)   # 29 Dec: "X support, Name on the line" 7% and "last four digits" 11% of service calls   # 28 Dec audit: these 4 in 10-20% of talks, always banned
    if HI:
        gh = ["नमस्ते, <कंपनी> से <नाम>.", "हाँ जी, <कंपनी>, बताइए.", "<कंपनी> हेल्पलाइन, नमस्कार.", "जी, <कंपनी> से बोल रहा या रही हूँ.", "हैलो, <कंपनी>. जी बोलिए.", "नमस्कार, <नाम> बोल रहा या रही हूँ <कंपनी> से, कहिए.", "हैलो? जी, <कंपनी>.", "<कंपनी>, गुड मॉर्निंग या गुड ईवनिंग, बताइए क्या हुआ."]
        return ("" if c.get("peer_known") else f"AGENT GREETING (adapt, own words): {r.choice(gh)}\n") + "DO NOT USE THESE PHRASES: मैं आपकी क्या सहायता कर सकता हूँ; कृपया प्रतीक्षा करें; असुविधा के लिए खेद है; आपका दिन शुभ हो; चिंता मत कीजिए; आपकी बात समझ सकता हूँ; अंतिम चार अंक.\n"
    g = "" if c.get("peer_known") else f"AGENT GREETING (adapt, in your own words; English unless the language setting allows Hindi): {r.choice(GREETS)}\n"
    return g + f"DO NOT USE THESE PHRASES IN THIS TALK: {'; '.join(b)}.\n"

ASK_MOBILE_HI = ["आपका मोबाइल नंबर बताइए.", "किस नंबर पर है ये?", "जिस नंबर से ऑर्डर किया था वो बोलिए.", "नंबर बोल दीजिए ज़रा.", "यही नंबर है जिससे बात कर रहे हैं? एक बार बता दीजिए.", "कौन सा नंबर दिया था आपने?", "अपना दस अंकों वाला नंबर बताएँगे?", "नंबर बताइए, मैं देखता या देखती हूँ."]
ASK_MOBILE = ["Which number is this on?", "What is the mobile number, please?", "Tell me the number you used when you ordered.", "Can you give me the number linked to this?", "Okay, and your mobile number?", "Which phone number is the account under?", "Just tell me your ten digit number.", "Let me find it. What number did you register with?",
              "Is it under this same number you are calling from? Please read it to me once.", "Number please, sir or ma'am?", "I will need your phone number to open this.", "What number should I search with?", "Give me the mobile number in your name.", "Under which mobile number did you book?", "Please say your phone number slowly, I am typing.", "Your contact number, please."]
def _ask_mobile(c):   # 30 Dec: "your registered mobile number" was in 12% of talks an hour after the mobile fix
    return random.Random("ask" + str(c.get("mobile")) + c["caller"]["name"]).choice(ASK_MOBILE_HI if HI else ASK_MOBILE)
def _lenmap(c, nt):
    """29 Dec: per-turn word targets drawn in code. Corpus turns were too even (75% were 4-11 words, 0.4% over 20, 97% of talks had 5+ similar turns in a row);
    asking for "varied lengths" in the prompt changes nothing, models do not count over a whole talk. The writer repeats the target in "w" right before each text."""
    r = random.Random(str(c.get("cause", "")) + c["caller"]["name"] + str(nt)); talk = c.get("caller_cap", 20) >= 30; brief = c.get("caller_cap", 20) <= 12; first = c.get("first_speaker", "S1") == "S1"
    M = {}; body = list(range(3, nt - 1))   # 1-based turn numbers
    for k in r.sample(body, min(len(body), max(2, round(nt * r.uniform(.10, .17) * (1.3 if talk else .8 if brief else 1))))):
        if not (k - 1 in M or k + 1 in M): M[k] = "L"
    for k in list(M):
        if k + 1 < nt and r.random() < .55: M[k + 1] = "S"
    for k in r.sample(body, min(len(body), round(nt * r.uniform(.14, .24)))):
        if k not in M and not (M.get(k - 1) == "S" and M.get(k - 2) == "S"): M[k] = "S"
    cuts = c.get("cuts") or {}; free = [k for k in body if k not in M and k + 1 <= nt - 1]; r.shuffle(free); C = []
    for side in ["S1"] * cuts.get("S1", 0) + ["S2"] * cuts.get("S2", 0):   # the turn BEFORE the cutter's turn breaks off
        for k in free:
            nxt = "S1" if ((k + 1) % 2 == 1) == first else "S2"
            if nxt == side and not any(abs(k - q) < 2 for q in C): C.append(k); break
    um = sorted(r.sample([k for k in body if M.get(k) != "S"], min(r.randint(1, 4), sum(M.get(k) != "S" for k in body))))
    f = lambda t: ", ".join(str(k) for k in sorted(k for k in M if M[k] == t)) or "none"
    return ("\nRHYTHM MAP by turn number (real talk is uneven; keep these counts, but move a mark to a nearby turn whenever that reads more naturally):\n"
            f"- SHORT turns, 1 to 4 words: {f('S')}. Each is a complete natural answer, check or reaction (\"Since Monday.\", \"Yes, that one.\", \"How much is it?\", \"Oh no.\"), never broken grammar like \"What is name?\" or \"Where went?\". Bad news (a death, an accident, a big loss) never gets a bare \"Yes, sir\" or \"Okay\"; react like a person first.\n"
            f"- LONG turns, 20 to 40 words in two to four easy spoken sentences: {f('L')}. One person tells what happened, explains the steps or lets a worry out; no lecture, no list.\n"
            f"- All other turns are free, 5 to 16 words, not all alike.\n"
            + (f"- Turn{'s' if len(C) > 1 else ''} {', '.join(map(str, sorted(C)))} break{'' if len(C) > 1 else 's'} off mid-sentence with an em dash (—) and the other person cuts in at once; no other turn breaks off.\n" if C else "- No turn breaks off.\n")
            + f"- A small um, uh or I mean sits in the middle of turn{'s' if len(um) > 1 else ''} {', '.join(map(str, um))}.\n"
            "In the JSON put \"len\": \"S\", \"M\" or \"L\" in every turn just BEFORE its \"text\". Sense comes first: every line must follow from the last one, and nobody knows anything before it was said.")

def compose2(card, sr, setting, url_src, timeout=1200):
    for k in range(2):   # 28 Dec: retry once when the reasoning ran out of tokens and no JSON came back (1.6% of dialogues were lost)
        try: return _compose2(card, sr, setting, url_src, timeout)
        except (ValueError, KeyError) as x:
            if k: raise

def _compose2(card, sr, setting, url_src, timeout=1200):
    TOK.mix = card.get("code_switch", "")
    c = card; n = len(sr.get("plan") or []) or c.get("turns", 10)
    _tx = float(os.environ.get("TURNX", "1"))
    if os.environ.get("TMIX") == "1":   # 29 Dec: every talk was ~2 min. Mix of lengths; test on 160 cards: x1.5 12.3, x2.3 13.4, x3.2 16.0 approved words per 1k tokens, but x3.2 starts padding, so only 1 in 6
        _q = random.Random("len" + str(c.get("cause", "")) + c["caller"]["name"]); _z = _q.random(); _tx = _q.uniform(1.1, 1.7) if _z < .42 else _q.uniform(1.9, 2.6) if _z < .84 else _q.uniform(2.8, 3.3)
    user = (f"Domain: {c['domain']}. Situation: {c['situation']}. What happened (adapt to these people): {c.get('cause', '')}\nSetting: {setting}\n"
            f"S1 {c['caller']['name']} ({c['caller']['gender']}, {c['caller'].get('desc', '')})\nS2 {c['agent']['name']} ({c['agent']['gender']}, {c['agent']['role']})\n"
            f"Relationship: {c.get('relationship', 'caller and service staff, strangers')}\nMedium: {c.get('medium', 'phone')}\n"
            + ("" if c.get("peer_known") else f"WHO KNOWS WHICH NAME: they are strangers. {c['agent']['name'].split()[0]} does not know the caller's name until the caller says it; {c['caller']['name'].split()[0]} does not know the agent's name until the agent says it in the greeting. Never use a name before it was said.\n")
            + (f"VERIFIED FACTS (true for India; any rule, scheme, process, timeline or number the agent states must come from these; if something is not covered, the agent says what they will check or gives only general, safe guidance): {' | '.join((c.get('_facts') or [])[:14])}\n" if c.get('_facts') else "") +
            (f"FEELINGS: {FEEL[c['domain']]}\n" if c['domain'] in FEEL else "") +
            f"LANGUAGE (must follow): {LANG.get(c.get('code_switch', ''), c.get('code_switch', ''))}\nNUMBERS: every number, amount, date and digit in words.\n"
            + (f"ACCOUNT CHECK: the agent must open this caller's own record, so at a natural point the agent asks for ONE identifier and the caller gives it then (never before being asked): {json.dumps(c.get('ids', {}))}\n"
               if c.get("ids") and "ending of the relevant" in c.get("verification", "") else f"ACCOUNT CHECK: this is about the caller's own account or order. After hearing the problem (never in the greeting) the agent asks ONCE for the caller's mobile number, close to this wording: \"{_ask_mobile(c)}\" (not 'may I have your registered mobile number'); the caller says it only then: {c['mobile']}. Nobody asks for or says any other number, ID or reference number; the agent never reads out a ticket number (it comes by SMS).\n" if c.get("mobile") else "NO ID NUMBERS in this talk: nobody asks for or says any account, order, card, booking or ID number or its last digits.\n") +
            (_cuts(c) if c.get("cuts") else CUTS.get(c.get("barge_in", "none"), "")) +
            _style(c) +
            f"SHAPE: {sr.get('pattern_name', '')}; S1 starts {sr.get('emotion_start', '')} and ends {sr.get('emotion_end', '')}; about {int(max(12, n) * _tx)} to {int((max(12, n) + 8) * _tx)} turns (a full real conversation, not a summary; every turn adds something, no filler assurances, and stop when the matter is done); {c.get('first_speaker', 'S1')} speaks first.")
    if os.environ.get("CREM") == "1": user += _lenmap(c, int((max(12, n) + 4) * _tx))
    if os.environ.get("CREM") == "1" and not c.get("mobile") and not (c.get("ids") and "ending of the relevant" in c.get("verification", "")):   # 29 Dec: 9% of capped drafts broke the "no ID needed" code check and cost a rewrite
        user += "\nLast check: in this talk nobody asks for, reads out or promises any ID, account, order, booking, ticket, PNR, card or phone number. No warning about OTPs, passwords or sharing details unless fraud is what the talk is about."
    if os.environ.get("CREM") == "1": user += "\nEach person's feeling shifts a little as the talk goes on (worried, then relieved or annoyed); not the same emotion on nearly every turn."
    b = json.dumps(dict(model="judge", messages=[{"role": "system", "content": COMPOSE2 + ("\n\nThink efficiently: plan in at most ~300 words (who they are, what each knows, the arc, any fact to get right), then write." if os.environ.get("CBRIEF") == "1" else "")}, {"role": "user", "content": user}], temperature=0.8, max_tokens=24000,
                        chat_template_kwargs={"enable_thinking": os.environ.get("CTHINK", "1") == "1"})).encode()
    t = _post(_pick(_urls(url_src)), b, timeout)
    t = t.split("</think>")[-1]; i = t.rfind('{"turns"'); i = i if i >= 0 else t.find("{")
    T = json.loads(t[i:t.rindex("}") + 1])["turns"]
    names = {c["caller"]["name"].split()[0].lower(): "S1", c["agent"]["name"].split()[0].lower(): "S2"}; U = []
    for k, x in enumerate(T):
        s = str(x.get("spk", "")).strip(); s = s if s in ("S1", "S2") else names.get(s.split()[0].lower() if s else "", "S1" if k % 2 == 0 else "S2")
        tx = str(x.get("text", "")).strip()
        U.append(dict(spk=s, speaker=c["caller"]["name"] if s == "S1" else c["agent"]["name"], text=tx, emotion=str(x.get("emotion", "neutral")).lower(),
                      interrupts=bool(U and U[-1]["text"].endswith("—")), problems=[], hold=None))
    return _fix_swap(U, c)

def _fix_swap(U, c):
    """27 Dec: the writer sometimes labels the agent S1 (S1 must be the caller). Detect by self-introductions / a service greeting and swap."""
    cf, af = c["caller"]["name"].split()[0], c["agent"]["name"].split()[0]
    intro = lambda n: re.compile(rf"\b(this is|i am|i'm|my name is|it's|it is)\s+(dr\.?\s+|doctor\s+)?{re.escape(n)}\b|\b{re.escape(n)}\s+(here|speaking)\b", re.I)
    greet = re.compile(r"how (can|may) i (help|assist)|thank you for calling|helpline|customer care|speaking\b", re.I)
    bad = sum(bool(intro(af).search(u["text"])) for u in U if u["spk"] == "S1") + sum(bool(intro(cf).search(u["text"])) for u in U if u["spk"] == "S2")
    good = sum(bool(intro(af).search(u["text"])) for u in U if u["spk"] == "S2") + sum(bool(intro(cf).search(u["text"])) for u in U if u["spk"] == "S1")
    if not c.get("peer_known") and U and U[0]["spk"] == "S1" and greet.search(U[0]["text"]) and not good: bad += 1
    if bad > good:
        for u in U: u["spk"] = "S2" if u["spk"] == "S1" else "S1"; u["speaker"] = c["caller"]["name"] if u["spk"] == "S1" else c["agent"]["name"]
    return U
