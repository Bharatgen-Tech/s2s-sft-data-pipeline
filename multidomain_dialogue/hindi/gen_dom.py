"""All-domain Indian-English dialogue writer, v1 (samples).
Card sampler -> cause by Verbalized Sampling -> director (private cards + fact sheet + beats) -> turn-by-turn writer that sees only the
current speaker's card -> code cut-ins + backchannel events -> rule checks -> expert review -> rewrite flagged turns -> scorecard.
Usage: python gen_dom.py OUT_DIR --url http://127.0.0.1:8000/v1/chat/completions --domains Telecom,Healthcare --per 3 [--seed 1]"""
import zlib, json, os, re, sys, random, argparse, glob, urllib.request, collections, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, "/nvme/dhruv.patil_personas/pylib")
from pools import NAMES, HINDI_SENTENCE_WORDS, DISCOURSE
from review import review
import pyarrow.parquet as pq

ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--url", required=True)
ap.add_argument("--domains", default="Telecom,Healthcare,BFSI,Government services,Agriculture,Legal"); ap.add_argument("--per", type=int, default=3)
ap.add_argument("--scenarios", default=""); ap.add_argument("--judge-url", default=""); ap.add_argument("--compose", action="store_true"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--start", type=int, default=0); ap.add_argument("--repair", action="store_true"); ap.add_argument("--workers", type=int, default=6)
a = ap.parse_args(); R = random.Random(a.seed); os.makedirs(a.out, exist_ok=True)
SIT = json.load(open(f"{HERE}/situations.json")); PARENT = {}
if os.path.exists(f"{HERE}/situations_v2.json"):   # fine-grained situations (expand_situations.py + research); [sub, emo_start, emo_end, parent]
    _v = json.load(open(f"{HERE}/situations_v2.json"))
    for _d, _L in _v.items():
        if len(_L) > len(SIT.get(_d, [])): SIT[_d] = [x[:3] + x[4:6] for x in _L]; PARENT.update({(_d, x[0]): x[3] for x in _L if len(x) > 3})
VET = json.load(open(f"{HERE}/vetted_facts.json"))
GROUND = json.load(open(f"{HERE}/grounding.json")) if os.path.exists(f"{HERE}/grounding.json") else {}   # cited research findings per domain (27 Dec)

# ---------------- sampling tables (rubric targets; Mirage-informed outcome/behaviour weights) ----------------
def pick(d): k = list(d); return R.choices(k, weights=[d[x] for x in k])[0]
LENGTH = {"short": (2, 3, .12), "medium": (4, 8, .38), "long": (9, 15, .38), "very long": (16, 20, .12)}  # short trimmed: duplex needs >=2 turns
CTX = {"none": .6, "single switch: a second question this caller would really ask this same agent": .2, "return to earlier topic": .1, "abrupt new topic, still one this agent handles (another connection, a family member's number, a different service)": .1}
ABST = {"none": .8, "out of scope": .06, "unsafe request": .04, "unknown fact": .05, "ambiguous, agent must clarify": .05}
OUTCOME = {"resolved": .45, "partly resolved": .2, "not resolved, next step given": .15, "escalated or callback": .12, "caller gives up": .08}
HI = os.environ.get("HINDI") == "1"
CODE = {"Everyday Hindi": .7, "Hindi mixed with English": .3} if HI else {"Pure English": .5, "English with Indian terms": .5}
BARGE = {"none": .15, "caller cuts in once": .25, "caller cuts in twice": .3, "agent cuts in to clarify": .18, "agent keeps talking over caller briefly": .12}
BC = {"none": .1, "sparse": .3, "natural": .5, "heavy": .1}
OPENING = {"agent greets and asks how they can help; the caller explains before anything else": .28,
           "agent greets and asks who is calling; caller gives their name, then the problem": .14,
           "caller speaks first: hello, checks they reached the right place, then the problem": .2,
           "caller speaks first and starts with the problem right away, a bit rushed": .12,
           "caller cuts into the agent's greeting with the problem": .08,
           "agent calls the customer back about an earlier complaint and first confirms they are speaking to the right person": .1,
           "caller was transferred or is calling again; starts by saying what happened on the last call": .08}
VERIFY = {"none: this question needs no account access": .4, "agent confirms the caller's name once the problem is clear": .18,
          "agent confirms the name on the account or booking, or an alternate contact, after the problem is explained": .16,
          "agent asks for the date or amount of the transaction, visit or booking to find it": .12, "agent asks for the ending of the relevant ID, order, booking or ticket number, after the problem is explained": .14}
PEER_OPEN = {"one friend calls the other with news or a question, a quick hello first": .3, "they are already talking in person; starts mid-topic": .2,
             "one calls back about something they discussed earlier": .15, "one asks for advice right after a short catch-up": .2, "one rings in a rush, straight to the point": .15}
BEHAVIOUR = {"cooperative and brief": .2, "confused, needs things repeated": .12, "impatient, in a hurry": .14, "digressive, adds one short side story tied to the problem, then comes back to it": .1,
             "angry, escalates": .1, "speaks in half sentences, corrects self": .12, "over-explains the background": .1, "sceptical, doubts the answer": .12}
AGENT_STYLE = {"experienced and understated": .3, "hurried, a bit mechanical": .15, "new on the job, checks things": .15, "warm and patient": .25, "firm, sticks to rules": .15}
ITYPE = {"BFSI": {"task-oriented": .55, "multi-turn QnA": .3, "negotiation": .15}, "Telecom": {"task-oriented": .45, "multi-turn QnA": .25, "negotiation": .3},
         "Healthcare": {"multi-turn QnA": .55, "task-oriented": .35, "persona role-play": .1}, "Government services": {"task-oriented": .55, "multi-turn QnA": .45},
         "Agriculture": {"multi-turn QnA": .7, "task-oriented": .3}, "Legal": {"multi-turn QnA": .65, "task-oriented": .2, "negotiation": .15}}
AGENT = {"BFSI": ["bank customer care agent", "insurance helpline agent", "bank branch officer on the phone"],
         "Telecom": ["telecom customer care agent", "broadband support engineer", "telecom store executive on a call"],
         "Healthcare": ["general physician on a teleconsultation", "hospital help desk staff", "Ayushman Bharat helpline agent", "nurse at a district hospital", "counsellor at a mental health helpline"],
         "Government services": ["citizen helpline agent", "EPFO helpdesk officer", "municipal office clerk on the phone", "Aadhaar seva kendra operator"],
         "Agriculture": ["Kisan Call Centre farm expert", "district agriculture officer", "veterinary doctor at the block hospital", "crop insurance helpline agent"],
         "Legal": ["lawyer at a legal aid clinic", "advocate on a phone consultation", "District Legal Services Authority helpline", "paralegal volunteer"]}
AGENT.update({"Travel & hospitality": ["airline customer care agent", "railway enquiry and complaint helpline agent", "hotel front desk manager", "travel agent", "bus operator helpline"],
              "Retail & e-commerce": ["online shopping customer care agent", "electronics store service desk", "courier delivery support agent", "seller support executive"],
              "Education": ["college admissions office staff", "school class teacher", "scholarship helpline agent", "coaching centre counsellor", "university exam section clerk"],
              "QnA education": ["school teacher", "college lecturer", "private tutor", "elder cousin who studied the subject"],
              "News & current affairs": ["friend", "colleague", "neighbour", "family member"],
              "Daily life & household": ["electricity board helpline agent", "gas agency staff", "plumber or electrician", "housing society secretary", "friend", "family member", "neighbour"],
              "Food & cooking": ["food delivery app support agent", "restaurant manager", "friend", "family member", "home cook neighbour"],
              "Entertainment & sports": ["friend", "colleague", "cousin", "sports academy coach", "ticket booking support agent"]})
ITYPE.update({"Travel & hospitality": {"task-oriented": .55, "multi-turn QnA": .25, "negotiation": .2}, "Retail & e-commerce": {"task-oriented": .6, "negotiation": .2, "multi-turn QnA": .2},
              "Education": {"multi-turn QnA": .5, "task-oriented": .4, "open chit-chat": .1}, "QnA education": {"multi-turn QnA": .7, "single-turn QnA": .3},
              "News & current affairs": {"open chit-chat": .7, "multi-turn QnA": .3}, "Daily life & household": {"task-oriented": .45, "open chit-chat": .35, "negotiation": .2},
              "Food & cooking": {"open chit-chat": .4, "task-oriented": .4, "multi-turn QnA": .2}, "Entertainment & sports": {"open chit-chat": .75, "task-oriented": .15, "multi-turn QnA": .1}})
PEER = {"friend", "colleague", "neighbour", "family member", "cousin", "elder cousin who studied the subject", "home cook neighbour"}
# 27 Dec: every domain also gets everyday talk about its topics between people who know each other (not only service calls)
PEER_ROLES = {"Healthcare": ["friend", "family member", "colleague", "neighbour who is a nurse"], "Government services": ["friend", "family member", "neighbour who knows the office process"],
              "Agriculture": ["fellow farmer", "family member", "neighbour farmer"], "Legal": ["friend", "family member", "cousin who is a law student"],
              "Telecom": ["friend", "family member", "colleague"], "Travel & hospitality": ["friend", "family member", "colleague who travels often"],
              "Retail & e-commerce": ["friend", "family member", "flatmate"], "Education": ["classmate", "friend", "parent", "senior from college"]}
for _d, _r in PEER_ROLES.items():
    AGENT[_d] = AGENT[_d] + _r; PEER |= set(_r)
    _t = ITYPE[_d]; _t = {k: v * .7 for k, v in _t.items() if k != "open chit-chat"}; _t["open chit-chat"] = .3; ITYPE[_d] = _t
# within-domain cause hints from regulator data (report: Indian duplex scenario sources and methods)
CAUSE_HINT = {"BFSI": "Real complaint mix (RBI Ombudsman FY25): loans/EMI/CIBIL 29%, credit cards 17%, mobile/net banking and UPI 17%, deposit accounts/KYC/charges 17%, ATM/debit 6%. Insurance (IRDAI FY25): claims dominate (cashless denial, partial deductions, pre-existing disease), then mis-selling and servicing.",
              "Telecom": "Real complaint mix: network/call drops 29%, spam 24%, data speed 13%, billing 10%, service 8%, VAS, SIM swap, porting about 5% each.",
              "Government services": "Real grievance mix (CPGRAMS 2024): EPFO (PF withdrawal, transfer, pension), banking, PM-KISAN instalments, income tax returns and PAN, railways, passports (delay, police verification), Aadhaar, ration cards.",
              "Agriculture": "Real Kisan Call Centre mix: weather and sowing time 25-30%, plant protection 15-25%, schemes (PM-KISAN, PMFBY, KCC loan) 10-15%, fertiliser 8-10%, market prices 5-7%, seeds, irrigation, livestock.",
              "Healthcare": "Real mix: PM-JAY card/e-KYC problems about a third of grievances, money demanded about a fifth; mental-health helpline calls: low mood 39%, anxiety 21%, stress 10%.",
              "Legal": "Real Lok Adalat and legal-aid case types: cheque bounce, motor accident claims, bank recovery, matrimonial and maintenance, labour and salary, electricity bills, land and property, consumer complaints, FIR problems."}
STATE_REGION = {**{s: "North" for s in ["Uttar Pradesh", "Delhi", "Haryana", "Rajasthan", "Madhya Pradesh", "Bihar", "Uttarakhand", "Himachal Pradesh", "Jharkhand", "Chhattisgarh", "Chandigarh", "Jammu & Kashmir"]},
                "Punjab": "Punjabi/Sikh", "Gujarat": "Gujarati/Marathi", "Maharashtra": "Gujarati/Marathi", "Dadra & Nagar Haveli": "Gujarati/Marathi", "Daman & Diu": "Gujarati/Marathi", "Goa": "Christian/Goan",
                "West Bengal": "Bengali/Odia/East", "Odisha": "Bengali/Odia/East", "Tripura": "Bengali/Odia/East", "Andaman & Nicobar Islands": "Bengali/Odia/East",
                "Tamil Nadu": "Tamil", "Puducherry": "Tamil", "Andhra Pradesh": "Telugu/Kannada", "Telangana": "Telugu/Kannada", "Karnataka": "Telugu/Kannada", "Kerala": "Malayali", "Lakshadweep": "Malayali",
                **{s: "Northeast" for s in ["Assam", "Meghalaya", "Manipur", "Mizoram", "Nagaland", "Arunachal Pradesh", "Sikkim"]}}
ENGLISH_OK = {"Matric/Secondary", "Higher Secondary/Intermediate Pre-University/Senior Secondary", "Graduate & above", "Technical diploma or certificate not equal to degree", "Non-technical diploma or certificate not equal to degree"}
COLS = ["persona", "professional_persona", "linguistic_persona", "cultural_background", "sex", "age", "marital_status", "education_level", "occupation", "first_language", "zone", "state", "district"]
P = [r for f in sorted(glob.glob("/nvme/dhruv.patil_personas/nemotron_india/data/*.parquet"))[:1] for r in pq.read_table(f, columns=COLS).to_pylist()
     if r["education_level"] in ENGLISH_OK and int(r["age"]) >= 18
     and (r["education_level"] != "Matric/Secondary" or (r["zone"] == "Urban" and int(r["age"]) < 45))
     and not (r["education_level"] != "Graduate & above" and re.search(r"labou?rer|cultivator|helper|sweeper|construction|daily wage|domestic", r["occupation"], re.I) and int(r["age"]) > 40)]   # Indian-English speaker must plausibly speak English
AGSTART = collections.Counter(); used_names = collections.Counter(); OPEN = collections.Counter(); TOD = ["early morning", "late morning", "afternoon", "evening", "late night"]

# 27 Dec (user): farmers and older rural people get the everyday village names they really carry (Ramesh, Ramu, Bholu...), not urban ones
RURAL = {"North": (["Kamla", "Shanti", "Savitri", "Sunita", "Geeta", "Rampyari", "Bimla", "Phoolwati", "Saroj", "Munni", "Rajkumari", "Dhanno"],
                   ["Ramesh", "Ramu", "Suresh", "Mahesh", "Bholu", "Raju", "Shyamlal", "Ramprasad", "Hariram", "Kallu", "Mangal", "Birju", "Jagdish", "Rameshwar", "Gopal", "Baldev"]),
         "Punjabi/Sikh": (["Gurmeet", "Jaswinder", "Paramjit", "Kulwant", "Balwinder"], ["Gurnam", "Jagtar", "Balbir", "Kulwant", "Sukhdev", "Mohinder", "Karnail"]),
         "Gujarati/Marathi": (["Sakhubai", "Kamal", "Lata", "Mangala", "Jayaben", "Shantaben", "Hiraben"], ["Ramdas", "Tukaram", "Bhikaji", "Dagdu", "Vitthal", "Maganbhai", "Bhimrao", "Somabhai", "Pandurang"]),
         "Bengali/Odia/East": (["Lakshmi", "Saraswati", "Basanti", "Malati", "Kanchan", "Sabitri"], ["Haru", "Gopal", "Nitai", "Bhola", "Shibu", "Sudhir", "Bijay", "Raghu", "Madan"]),
         "Tamil": (["Muniyamma", "Selvi", "Valli", "Pappathi", "Chinnaponnu", "Kaliyamma"], ["Muniyandi", "Murugan", "Raman", "Kandasamy", "Velu", "Chinnasamy", "Arumugam", "Perumal"]),
         "Telugu/Kannada": (["Lakshmamma", "Yellamma", "Gowramma", "Nagamma", "Sharadamma", "Venkatamma"], ["Ramaiah", "Venkatesh", "Narasimha", "Somu", "Basavaraj", "Mallesh", "Yadagiri", "Hanumanthu", "Rangappa"]),
         "Malayali": (["Kamalam", "Sarojini", "Ammini", "Kalyani", "Thankamma"], ["Kuttan", "Raghavan", "Gopalan", "Velayudhan", "Chandran", "Sankaran"]),
         "Muslim": (["Zubeda", "Rasheeda", "Shakila", "Noorjahan", "Hajra"], ["Rahim", "Kareem", "Yusuf", "Jamal", "Rafiq", "Sattar", "Nazir"]),
         "Christian/Goan": (["Mary", "Lucy", "Rosamma", "Philomena"], ["Joseph", "Thomas", "Anthony", "Varghese", "Pius"]),
         "Northeast": (["Bina", "Rina", "Lakhi", "Junu"], ["Bhupen", "Dilip", "Tarun", "Lakhi", "Haren"])}
if HI:   # 30 Dec: Hindi talks need people who speak Hindi with each other
    _HS = {"Uttar Pradesh", "Delhi", "Haryana", "Rajasthan", "Madhya Pradesh", "Bihar", "Uttarakhand", "Himachal Pradesh", "Jharkhand", "Chhattisgarh", "Chandigarh"}; _HM = {"Maharashtra", "Gujarat", "Punjab"}
    P = [p for p in P if p["state"] in _HS or (p["state"] in _HM and p["zone"] != "Rural" and zlib.crc32(str(p["persona"]).encode()) % 100 < 35)]
    print("Hindi speakers", len(P), flush=True)

def rural_person(p):
    if p.get("_agri") and p.get("zone") == "Rural": return True
    return p.get("zone") == "Rural" and (int(p.get("age", 30)) >= 35 or re.search(r"farm|cultivat|agri|labou?r|dairy|animal|fisher|herd", p.get("occupation", ""), re.I))
def name_for(p):
    reg = STATE_REGION.get(p["state"], "North"); cb = p["cultural_background"]
    if re.search(r"\bMuslim\b", cb): reg = "Muslim"
    elif re.search(r"\bChristian\b", cb): reg = "Christian/Goan"
    elif re.search(r"\bSikh\b", cb): reg = "Punjabi/Sikh"
    f, m = (RURAL if rural_person(p) and reg in RURAL else NAMES)[reg]; pool = f if p["sex"] == "Female" else m
    n = min(R.sample(pool, min(4, len(pool))), key=lambda x: used_names[x]); used_names[n] += 1; return n, reg

def caller_persona(dom):
    for _ in range(200):
        p = R.choice(P)
        if dom == "Agriculture" and not (p["zone"] == "Rural" or re.search(r"farm|crop|agri|cultivat|animal|dairy", p["occupation"], re.I)): continue
        if dom == "BFSI" and int(p["age"]) < 21: continue
        return p
    return R.choice(P)

# ---------------- LLM ----------------
URLS = None; R_URL = random.Random(); URL_T = [0]
def chat(msgs, effort="low", temp=0.95, max_tokens=4000):
    global URLS
    if URLS is None or time.time() - URL_T[0] > 300:
        src = open(a.url[1:]).read() if a.url.startswith("@") else a.url
        URLS = [u.strip() for u in src.replace("\n", ",").split(",") if u.strip()]; URL_T[0] = time.time()
    body = json.dumps(dict(model="openai/gpt-oss-120b", messages=msgs, reasoning_effort=effort, max_tokens=max_tokens, temperature=temp)).encode()
    for t in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(R_URL.choice(URLS), body, {"Content-Type": "application/json"}), timeout=600))["choices"][0]["message"]["content"] or ""
        except Exception as e: err = e; time.sleep(2)
    raise err
def jchat(msgs, **k):
    for t in range(3):
        try: return json.loads(re.search(r"\{.*\}", chat(msgs, **k), re.S).group(0))
        except Exception: pass
    raise ValueError("no JSON")

# ---------------- 1. cause by Verbalized Sampling ----------------
VS = """You list realistic CAUSES behind one everyday Indian situation, for writing varied phone conversations. Every cause must fit THIS exact situation (same product, service and topic; for a chat, debate or plan the cause is why it comes up today), never drift to a neighbouring problem. already_used_do_not_repeat lists causes used before: give different ones, still on this situation. Give 6 different causes, each a concrete one-line
story of why it happened to this person (who, what went wrong or what they need, one specific detail), with the probability that a random real caller in India has
that cause. Include some less common but real causes with low probability. Use the real complaint mix below for weighting. No brand or company names.
Return ONLY JSON: {"causes": [{"cause": str, "p": float}]}"""
USED_CAUSE = collections.defaultdict(lambda: collections.deque(maxlen=30)); UC_LOCK = __import__("threading").Lock()
def sample_cause(dom, sit, persona):
    with UC_LOCK: used = list(USED_CAUSE[(dom, sit)])
    C, o = _sample_cause(dom, sit, persona, used)
    ws = lambda t: set(re.findall(r"[a-z]{4,}", t.lower()))
    for _ in range(2):   # resample if too close to a cause already used for this situation
        if not any(len(ws(C) & ws(u)) / max(1, len(ws(C) | ws(u))) > .45 for u in used): break
        C, o = _sample_cause(dom, sit, persona, used)
    with UC_LOCK: USED_CAUSE[(dom, sit)].append(C)
    return C, o
def _sample_cause(dom, sit, persona, used):
    o = jchat([{"role": "system", "content": VS}, {"role": "user", "content": json.dumps(dict(domain=dom, situation=sit, real_mix=CAUSE_HINT.get(dom, ""), already_used_do_not_repeat=used[-15:],
              caller=f"{persona['age']}-year-old {persona['sex'].lower()}, {persona['occupation']}, {persona['zone'].lower()} {persona['district']}, {persona['state']}"))}], effort="low", temp=1.0)
    C = [c for c in o.get("causes", []) if c.get("cause")]
    tail = [c for c in C if float(c.get("p", 1)) < 0.12]
    return (R.choice(tail) if tail and R.random() < 0.5 else R.choices(C, weights=[max(.01, float(c.get("p", .1))) for c in C])[0])["cause"], C

# ---------------- 2. director ----------------
DIRECTOR = """You plan ONE realistic Indian phone or in-person conversation for speech data, from the CARD. Write:
- "agent_role": the person the caller would really talk to for this situation and cause (pick from AGENT_ROLE_OPTIONS or a close variant). If interaction_type is "open chit-chat", pick a friend, relative, neighbour or colleague: then S1 and S2 are two people who know each other, nobody is an agent, there is no verification, and the outcome is just how the chat ends.
- "setting": one sentence: where, when, why they talk.
- "facts": 3-7 facts the conversation may rely on. Only well-known, stable, certainly-true facts about India (which office handles it, which documents are usually asked, the general procedure, safe first steps). NO specific numbers you are not sure of: no income limits, interest rates, legal deadlines, fees, amounts, website addresses or medicine doses. Criminal law: the IPC, CrPC and Evidence Act were replaced on 1 July 2024 by the Bharatiya Nyaya Sanhita, Bharatiya Nagarik Suraksha Sanhita and Bharatiya Sakshya Adhiniyam; avoid section numbers. Where such a number matters, write the fact as "the exact <limit/rate/deadline> depends on <what>; the agent checks or tells the caller where to confirm it".
- "caller_card": what the caller knows, wants, worries about, one thing they forget or get wrong at first, and one personal detail. The caller does NOT know the facts.
- "agent_card": what the agent knows (the facts, procedure), what they cannot do or promise, and the card's "verification" (if it says none, the agent never asks for any ID or digits).
- The first two beats must follow the card's "opening". Verification, if any, never happens in the agent's first turn: the agent first greets, listens or asks who is calling.
- If interaction_type is "negotiation": the caller bargains (asks for a waiver, discount, refund, credit, better plan, or threatens to switch); the agent offers what policy allows, makes a counter-offer, or holds firm; at least two rounds of offer and counter-offer.
- "beats": the planned turns in order, exactly TURNS items, alternating speakers (S1 = caller, S2 = agent; first speaker as in the card). Each beat: {"spk": "S1"|"S2", "goal": what this turn does, in a few words}. Put the twist, context switch, abstention and outcome where they fit; the caller's problem comes out over several turns, not in the first line. The last beat ends the talk as the OUTCOME says.
Return ONLY JSON: {"agent_role": str, "setting": str, "facts": [str], "caller_card": str, "agent_card": str, "beats": [{"spk": str, "goal": str}]}"""
_REL = [(re.compile(r"never ask for OTP", re.I), re.compile(r"\b(otp|pin|password|cvv|fraud|scam|cheat|hack|phish|apk|fake|unauthori[sz]ed|sim swap|kyc)", re.I)),
        (re.compile(r"Real official channels", re.I), re.compile(r"\b(fake|fraud|scam|official|genuine|whatsapp (?:message|forward|number|link)|suspicious|agent asking|middleman|tout|bribe)", re.I)),
        (re.compile(r"^Cyber fraud", re.I), re.compile(r"\b(cyber|fraud|scam|hack|phish|digital arrest|stolen money|money (?:lost|gone|debited)|apk|upi)", re.I)),
        (re.compile(r"^Emergency numbers", re.I), re.compile(r"\b(emergency|ambulance|accident|unconscious|collapsed|bleeding|fire|chest pain|breathless|suicid|snake|drown|attack)", re.I))]
_STOPF = set("about after again their there these those which while would could should other every where when with from this that have been more than only into over also under call calls caller asks ask asking help india indian online person people family customer agent service number within without because before".split())
def rel_facts(card, dom):   # 30 Dec: all four general notes went into EVERY talk; a third of News chats warned about WhatsApp numbers, 6.7% of talks about OTPs. Only notes that match the situation now
    s = f"{card.get('situation', '')} {card.get('cause', '')}"; w = {x[:6] for x in re.findall(r"[a-z]{4,}", s.lower()) if x not in _STOPF}
    out = [f for f in VET["ALL"] if any(p.search(f) and q.search(s) for p, q in _REL)]
    sc = sorted(((len(w & {x[:6] for x in re.findall(r"[a-z]{4,}", f.lower()) if x not in _STOPF}), i, f) for i, f in enumerate(VET.get(dom, []))), key=lambda t: (-t[0], t[1]))
    return out + [f for n_, i, f in sc if n_ > 0][:4]
def direct(card):
    card = dict(card, VETTED_FACTS=rel_facts(card, card["domain"]))
    return jchat([{"role": "system", "content": DIRECTOR + "\nTake facts from VETTED_FACTS where they fit (reword them simply); add others only if they are general, stable procedure you are sure of."}, {"role": "user", "content": json.dumps(card, ensure_ascii=False)}], effort="medium", temp=0.9, max_tokens=6000)

# ---------------- 3. turn writer (sees only its own card) ----------------
WRITER = """You speak ONE turn of a phone or face-to-face conversation in India, as the person described below. Indian English, spoken, natural.
WHO YOU ARE: {who}
YOUR PRIVATE CARD (only you know this): {card}
YOUR SPEAKING STYLE: {style}
LANGUAGE: {lang}
IDENTIFIERS (only if this task needs one; agents ask for the ending only, never a full Aadhaar, PAN, card or account number, never an OTP; friends never verify anything): {ids}
Rules: {role_rule} Stay consistent with everything already said in the conversation: never ask again for a detail the other person already gave, never contradict what you said earlier, and keep to any promise you made. Answer or react to the other person's last line first, especially a direct question or request; say only what this person would know and say now; an agent states only the facts on their card and never invents a number, deadline, rate, fee, limit, website or dose: when unsure they say they will check, or where to confirm it; react to what was just said; do not repeat earlier lines; contractions and plain words; no lists, no stage
directions, no emojis; numbers, money and times in words ("two thousand rupees", "ending four three two"); no real brand, bank, company or hospital names.
{extra}
Return ONLY JSON: {{"text": str, "emotion": one of [neutral, calm, warm, happy, relieved, grateful, curious, confused, worried, anxious, sad, frustrated, annoyed, angry, impatient, apologetic, reassuring, surprised, sceptical]}}"""
LANG = {"Pure English": "Pure English: no Hindi or other Indian-language words at all.",
        "English with Indian terms": "English with at most one Indian word in some turns, only like 'achha', 'haan', 'na?', 'ji', 'matlab', 'theek hai' ('arre' or 'yaar' only between friends or family); never a Hindi sentence; most turns have none."}
def style_for(role, card):
    if role == "S1":
        return (f"{card['caller_behaviour']}; emotion moves {card['emotion_arc']} ({card['intensity']}); never names your own feeling like 'I am frustrated'; show the feeling in the words: when upset use short sharp sentences, rhetorical questions, repeating the point, 'arre', 'see', 'how many times'; when relieved, a breath of thanks; tell a side story at most once and never bring it up again")
    hon = "ma'am" if card["caller_gender"] == "female" else "sir"
    return f"{card['agent_style']}; professional; says {hon} to the caller only sometimes, never every turn; brief, spoken, no scripts like 'Is there anything else'"

BANNED = re.compile(r"\b(jio|airtel|vodafone|bsnl|sbi|hdfc|icici|axis bank|kotak|lic|apollo|fortis|aiims|paytm|phonepe|google pay|amazon|flipkart|zomato|swiggy)\b", re.I)
from scheme_check import bad_schemes   # 28 Dec
_ND = r"(?:zero|double|triple|one|two|three|four|five|six|seven|eight|nine)"
_RUN = re.compile(rf"\b{_ND}(?:[\s,-]+{_ND}){{3,}}\b", re.I)
_ASK = re.compile(r"\b(?:which|what|your|the|this same|ten digit) (?:\w+ ){0,3}number\b|\bnumber,? please\b|\b(mobile|phone|registered|contact) number\b|\bnumber (?:you|registered|linked)|\b(order|booking|consumer|application) (?:number|id)\b|\bnumber\b[^.?!]*\?", re.I)
if HI:
    _B, _E = r"(?<![\u0900-\u097F])", r"(?![\u0900-\u097F])"
    _ND = r"(?:शून्य|ज़ीरो|जीरो|डबल|एक|दो|तीन|चार|पाँच|पांच|छह|छः|छे|सात|आठ|नौ)"
    _RUN = re.compile(rf"{_B}{_ND}(?:[\s,-]+{_ND}){{3,}}{_E}"); _ASK = re.compile(r"नंबर|नम्बर|मोबाइल")
def new_mobile(r):   # realistic, never sequential or repeated; kept in card["mobile"] so it can be found and masked later
    while True:
        d = r.choice("6789") + "".join(r.choice("0123456789") for _ in range(9))
        if len(set(d)) >= 6 and not re.search(r"(\d)\1\1|0123|1234|2345|3456|4567|5678|6789|9876|8765|7654|6543|5432|4321", d): return " ".join(_DW[c] for c in d)
def fix_mobile(U, card):   # 29 Dec: an account call may ask for the registered mobile once; whatever digits the writer invents become this caller's number, also when read back
    m = card.get("mobile")
    if not m: return
    seen = {}; w = m.split()
    for i, u in enumerate(U):
        asked = u["spk"] == "S1" and any(_ASK.search(x["text"]) for x in U[max(0, i - 2):i] if x["spk"] == "S2")
        def sub(k):
            s = re.sub(r"[\s,-]+", " ", k.group(0).lower()); n = len(s.split())
            if s in seen: return seen[s]
            if asked and n >= 8: seen[s] = m; seen[" ".join(s.split()[-4:])] = " ".join(w[-4:]); return m
            if asked and n == 4: seen[s] = " ".join(w[-4:]); return seen[s]
            return k.group(0)
        u["text"] = _RUN.sub(sub, u["text"])
_DW = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine"}
if HI: _DW = {"0": "ज़ीरो", "1": "एक", "2": "दो", "3": "तीन", "4": "चार", "5": "पाँच", "6": "छह", "7": "सात", "8": "आठ", "9": "नौ"}
_HL = ["1930", "14555", "1098", "112", "108", "104", "102", "100", "101", "181", "1091", "1915", "14416", "139", "15100", "1064", "14567", "1947", "1551", "1950", "1906", "1912", "1033", "14447", "14461", "14434", "155260", "14566", "1800114477", "18001801551", "1962", "14599"]   # national helplines: cyber 1930, PM-JAY 14555, NALSA 15100, KCC 1551, UIDAI 1947, consumer 1915, Tele-MANAS 14416 ...
HL_RE = re.compile(r"\b(?:" + "|".join(sorted((" ".join(_DW[c] for c in h) for h in _HL), key=len, reverse=True)) + r")\b(?! (?:zero|one|two|three|four|five|six|seven|eight|nine)\b)", re.I)
if HI: HL_RE = re.compile(_B + "(?:" + "|".join(sorted((" ".join(_DW[c] for c in h) for h in _HL), key=len, reverse=True)) + ")" + rf"(?!\s*{_ND})" + _E)
def hi_errors(t, spk, card, U):
    e = []; t = HL_RE.sub("हेल्पलाइन", t)
    if re.search(r"[A-Za-z]{2,}", t): e.append("no Latin letters: write every word in Devanagari")
    if re.search(r"[0-9०-९₹%@/\[\]]", t): e.append("no digits or symbols: say numbers as spoken Hindi words")
    asked = any(_ASK.search(x["text"]) for x in U[-2:] if x["spk"] != spk); m = card.get("mobile") or "~"
    for k in _RUN.finditer(t):
        s = re.sub(r"[\s,-]+", " ", k.group(0))
        if len(s.split()) >= 4 and not (m != "~" and (s in m) and (asked or spk == "S2")) and not ("ending of the relevant" in card.get("verification", "") and asked and len(s.split()) <= 4): e.append("nobody asked for a number: do not say any ID, account, phone or order digits")
    if re.search(r"(?:हेतु|तत्पश्चात|धनराशि|कृपया प्रतीक्षा|असुविधा के लिए खेद|आपका दिन शुभ|सहायता कर सकत)", t): e.append("textbook or stock Hindi: say it the way people talk")
    if spk == "S2" and re.search(r"(?:ओटीपी|पिन|पासवर्ड|सीवीवी)", t) and re.search(r"(?:बताइए|बोलिए|दीजिए|शेयर कीजिए|भेजिए)", t) and not re.search(r"(?:मत|नहीं|न दें|ना दें|कभी)", t): e.append("an agent never asks for a PIN, OTP, password or CVV")
    return e
def rule_errors(t, spk, card, U):
    if HI: return hi_errors(t, spk, card, U)
    t = HL_RE.sub("the helpline", t)   # 29 Dec: "One nine three zero. Got it." was failed as an unasked ID
    if card.get("mobile") and not HI:   # this caller's own number: allowed for the caller right after being asked, and for the agent reading it back afterwards
        _m = card["mobile"]; _l = " ".join(_m.split()[-4:])
        if (spk == "S1" and any(_ASK.search(x["text"]) for x in U[-2:] if x["spk"] == "S2")) or (spk == "S2" and any(_l in x["text"].lower() for x in U if x["spk"] == "S1")): t = t.replace(_m, "my number").replace(_l, "my number")
    e = []; w = re.findall(r"[a-z']+", t.lower())
    for _b in bad_schemes(t): e.append(f"invented scheme name '{_b}': no such official scheme. Use a real named one from the facts, or say it plainly (the horticulture department subsidy, ask at the KVK / block office)")
    if re.search(r"\b(end|ending|ends|ticket|reference|number|id)\b[^.?!]{0,25}\b(thousand|hundred)\b", t, re.I): e.append("IDs, number endings and ticket numbers are said digit by digit ('ending two six three six'), never as 'two thousand…'")
    mine = [set(zip(*[re.findall(r"[a-z']+", u["text"].lower())[k:] for k in range(4)])) for u in U if u["spk"] == spk]
    g4 = set(zip(*[w[k:] for k in range(4)]))
    if g4 and any(len(g4 & m) >= 3 for m in mine): e.append("you are repeating what you already said; say something new or react to the last line")
    if spk == "S1" and re.match(rf"\s*{re.escape(card['caller']['name'].split()[0])}\s*[,.!]", t): e.append("do not start with your bare name; if you give your name, say it naturally ('Hi, this is …', 'I'm …'), or give it only when asked")
    cf = card["caller"]["name"].split()[0]
    if spk == "S2" and re.search(rf"\b{re.escape(cf)}\b", t) and not any(re.search(rf"\b{re.escape(cf)}\b", u["text"]) for u in U if u["spk"] == "S1") and not card.get("peer_known", False) and not card.get("opening", "").startswith("agent calls"):   # 27 Dec: on a call-back the agent knows the name
        e.append(f"you do not know the caller's name yet: they have not said it; do not use '{cf}' until they say it (use sir/ma'am or no name)")
    if spk == "S2" and re.search(r"\b(your|the) (full )?name\b[^.?!]{0,30}\b(verif|confirm|records?)\b|\bname for verification\b", t, re.I) and any(re.search(rf"\b{re.escape(cf)}\b", u["text"]) for u in U if u["spk"] == "S2"):
        e.append("you already used the caller's name; do not ask for their name now")
    if card.get("peer_known") and re.search(r"\b(sir|ma'?am|madam)\b|for verification|verify your|let me (check|pull) (that|this|it) (for you|in the system)|how (can|may) i (help|assist) you|thank you for calling|customer id|registered (mobile|number)", t, re.I):
        e.append("this is a talk between two people who know each other (friends, family, neighbours, colleagues), not a service call: no sir/ma'am, no verification, no 'how can I help you', no checking a system; talk like yourselves")
    if spk == "S2" and re.search(r"\b(pin|otp|password|cvv)\b", t, re.I) and not re.search(r"\b(never|don't|do not|won't|will not|no need|not needed)\b", t, re.I):
        e.append("an agent never mentions, reads out or hints at a customer's PIN, OTP, password or CVV")
    if spk == "S1" and re.search(r"\b(give|tell|share|send|provide|read)\b[^.?!]{0,15}\b(me|us)\b[^.?!]{0,20}\b(ticket|ending|number|id|reference|account|details)\b", t, re.I):
        e.append("you are the CALLER: you never ask the agent for your own ticket, number or ID; answer the agent's question or say you don't have it")
    if spk == "S2" and re.search(r"\b(i )?understand (this|that|how|your)\b[^.?!]{0,25}\bfrustrat", t, re.I): e.append("no stock empathy line ('I understand this is frustrating'); react to the actual problem in plain words")
    if t.strip() and not re.search(r"[.?!…—\"')]\s*$", t.strip()): e.append("finish your sentence; say less if needed")
    an = card["agent"]["name"].split()[0]
    if spk == "S1" and not card.get("peer_known") and re.search(rf"\b{re.escape(an)}\b", t) and not any(re.search(rf"\b{re.escape(an)}\b", u["text"]) for u in U if u["spk"] == "S2"):
        e.append("you are the caller: you do not know the agent's name unless they said it, and you never introduce yourself like an agent ('X speaking')")
    if re.search(r"\b(pulling a (tiny |little )?prank|playing hide.and.seek|doing a (little )?(dance|cameo)|like a quirky|throwing a tantrum|on vacation|taking a nap|having a party)\b", t, re.I):
        e.append("no cute metaphors or jokes about things (prank, hide-and-seek, cameo, tantrum); say it plainly")
    if U:   # no repeating yourself (judge audit: same advice said 2-3 times)
        _w = set(re.findall(r"[a-z']{3,}", t.lower()))
        for _u in U:
            if _u["spk"] == spk and len(_w) >= 6:
                _v = set(re.findall(r"[a-z']{3,}", _u["text"].lower()))
                if len(_w & _v) / len(_w) > .6: e.append("you already said nearly this; move on or say something new"); break
    if card.get("peer_known") and spk == "S2" and re.search(r"\b(step by step|kindly|assist you|much appreciated|for your (convenience|reference))\b", t, re.I):
        e.append("you are a friend/relative, not an agent: no service words (kindly, assist, much appreciated, step by step)")
    if spk == "S1" and re.search(r"\blast four\b|\b(?:ending|ends)(?: in| with)? (?:zero|double|one|two|three|four|five|six|seven|eight|nine) (?:zero|double|one|two|three|four|five|six|seven|eight|nine)\b|\b(zero|one|two|three|four|five|six|seven|eight|nine)( (zero|double|triple|one|two|three|four|five|six|seven|eight|nine)){3,}", t, re.I):
        _prev = [x["text"] for x in U if x["spk"] == "S2"][-1:]
        if not _prev or not re.search(r"\b(number|digits|id|reference|registration|aadhaar|account|pnr|booking|order|consumer|ticket|card|verify|verification|confirm)\b", _prev[0], re.I):
            e.append("nobody asked for a number: do not say any ID, account or order digits")
        if "ending of the relevant" not in card.get("verification", ""): e.append("this call needs no ID number at all")
    if card.get("peer_known") and re.search(r"who('?s| is) (this|speaking|calling)|kaun bol", t, re.I):
        e.append("you two know each other (saved number, known voice): never ask who this is")
    if card.get("medium") == "in person" and re.search(r"\b(calling|call you|on the phone|hello\?|can you hear me|who('?s| is) this)\b", t, re.I):
        e.append("you are talking face to face, not on the phone")
    if not card.get("peer_known") and re.search(r"\b(arre|yaar|bhai|abey|oye)\b", t, re.I):
        e.append("'arre', 'yaar', 'bhai' are only said to friends and family, never to an agent, officer, doctor or any stranger on a call; drop it")
    if re.search(r"\barre\b[.!?]?\s*$|,\s*arre\b", t, re.I): e.append("'arre' only opens an outburst ('Arre, how long…'), never at the end of a sentence")
    if spk == "S1" and "arre" in t.lower() and sum(u["text"].lower().count("arre") for u in U if u["spk"] == "S1") >= 1: e.append("you already said 'arre' once; show the feeling another way")
    if spk == "S1" and not U and len(re.findall(r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\\b", t)) >= 2 and not re.search(r"rupees|days?|hours?|months?|weeks?|GB", t): e.append("do not open with a number or ticket; give it only when the agent asks")
    if spk == "S1" and U and len(re.findall(r"\\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\\b", t)) >= 3 and not re.search(r"rupees|days?|hours?|months?|weeks?|times|GB", t) and not re.search(r"\b(number|ending|digits|id|ticket|reference|account|recharge|amount|date|code|request)\b", U[-1]["text"], re.I):
        e.append("callers give a number, ID, ending or ticket only when the agent has just asked for that number; answer only what was asked (e.g. just your name)")
    if spk == "S2" and not any(u["spk"] == "S2" for u in U) and re.search(r"last (four|4)|digits|verif|registered (mobile|number)|date of birth", t, re.I):
        e.append("this is your first turn: greet / listen / ask who is calling first, verification comes later if at all")
    if re.search(r"\b(pin|otp|one time password|password|cvv|upi pin|mpin)\b", t, re.I) and (spk == "S2" and re.search(r"\b(give|share|tell|provide|read|say|enter|confirm)\b", t, re.I) and not re.search(r"\b(never|don't|do not|won't|will not|nobody|no one)\b[^.?!]{0,40}\b(pin|otp|password|cvv)", t, re.I)):
        e.append("an agent never asks for a PIN, OTP, password or CVV; if one comes up, warn the customer never to share it")
    if spk == "S2" and card.get("verification", "").startswith("none") and re.search(r"last (four|4)|digits|verify|verification", t, re.I):
        e.append("this call needs no verification: do not ask for any digits or ID")
    cap = card.get("caller_cap", 20) if spk == "S1" else 26
    if len(t.split()) > cap * 1.35 + 3: e.append(f"too long: say it in at most {cap} words")
    if not t.strip(): return ["empty turn"]
    if BANNED.search(t): e.append("remove the real brand or company name")
    if re.search(r"\bone thousand nine hundred (nine|zero)\b|\bnineteen (oh|zero) nine\b", t, re.I): e.append("short codes and helplines are said digit by digit: 'one nine zero nine', 'one nine zero zero'")
    if re.search(r"[₹~≈]|\bRs\.?\b|\d", t): e.append("write numbers and money in words, no digits or symbols")
    if set(w) & HINDI_SENTENCE_WORDS: e.append("no Hindi sentence words")
    if card["code_switch"] == "Pure English" and set(w) & (DISCOURSE | {"theek"}): e.append("pure English: remove Indian words")
    if spk == "S2" and card["interaction_type"] != "open chit-chat":
        if card["caller_gender"] == "female" and re.search(r"\bsir\b", t, re.I): e.append("the caller is a woman: say ma'am, not sir")
        if card["caller_gender"] == "male" and re.search(r"\bma'?am\b|\bmadam\b", t, re.I): e.append("the caller is a man: say sir, not ma'am")
        if re.search(r"anything else (i|we) can|have a (great|nice|wonderful) day", t, re.I): e.append("no stock call-centre closing line")
    if spk == "S1" and card["agent"]["gender"] == "female" and re.search(r"\bsir\b", t, re.I): e.append("the agent is a woman: say ma'am, not sir")
    if spk == "S1" and card["agent"]["gender"] == "male" and re.search(r"\bma'?am\b|\bmadam\b", t, re.I): e.append("the agent is a man: say sir, not ma'am")
    if re.search(r"\b(one two three four|two three four five|nine eight seven six|zero zero zero zero|one one one one|xyz|abcde|a b c d e)\b", t, re.I): e.append("no placeholder or sequential numbers; use the identifiers given")
    if re.search(r"\S+@\S+\.\w+|\bat the rate\b", t): e.append("no email addresses; say 'the official grievance email on the portal'")
    if re.search(r"\b(IPC|CrPC|Cr\.P\.C|Indian Penal Code|Code of Criminal Procedure)\b", t): e.append("IPC and CrPC were replaced on 1 July 2024 by the BNS and BNSS; do not cite old sections (avoid section numbers unless certain)")
    DW = r"(zero|oh|one|two|three|four|five|six|seven|eight|nine|double \w+)"
    for m in re.finditer(rf"\b{DW}(?:[\s,-]+{DW}){{5,}}\b", t, re.I):
        e.append("do not say a phone or helpline number; say 'the toll-free number on the official portal'"); break
    if re.search(r"\[[^\]]{2,30}\]", t): e.append("no placeholders in square brackets; say the real thing")
    if re.search(r"https?://|www\.|\.gov\.in|\.com\b", t, re.I): e.append("no website addresses; say 'the official portal' instead")
    if re.search(r"\b(milligram|mg|ml|millilitre)s?\b", t, re.I): e.append("no medicine doses in milligrams or ml; say 'as per the dose on the label for the child's weight' or 'as the doctor prescribes'")
    if spk == "S1" and re.search(r"\bI('m| am) (so |really |very )?(frustrated|upset|angry|anxious|relieved|confused)\b", t, re.I): e.append("do not name your own feeling; show it")
    if U and t.strip().lower()[:25] == U[-1]["text"].strip().lower()[:25]: e.append("do not repeat the last line")
    return e

def write_turn(card, plan, U, i, beat, cut_in=None, fix=None):
    spk = beat["spk"]; me = card["caller"] if spk == "S1" else card["agent"]
    other_g = card["agent"]["gender"] if spk == "S1" else card["caller_gender"]
    who = (f"{me['name']}, {me['desc']}" + ((f", talking to {card['agent']['name']}, a {other_g} {card['agent']['role']}" if any(card['agent']['name'].split()[0] in u["text"] for u in U if u["spk"] == "S2") else f", calling a {card['agent']['role']} (you do not know their name yet)") if spk == "S1" else f", talking to {card['caller']['name']}, a {card['caller_gender']} caller")
           + f". The other person is a {'woman' if other_g == 'female' else 'man'}: if you say sir or ma'am, it is {'ma' + chr(39) + 'am' if other_g == 'female' else 'sir'}.")
    if card.get("relationship"): who += ". " + card["relationship"]
    who += f". This talk is {'IN PERSON (face to face): no phone openings, no hello?, no who is this, no calling' if card.get('medium') == 'in person' else 'on the PHONE'}"
    extra = [f"THIS TURN'S GOAL: {beat['goal']}.", f"Turn {i + 1} of {len(plan['beats'])}."]
    if beat.get("act") and not beat.get("hold"): extra.append(f"In this turn you {beat['act']} (fit it to the goal and the facts).")
    if beat.get("emo"): extra.append(f"EMOTION for this turn: {beat['emo']}. Let it show in the words and rhythm (what you say, how short or long, what you stress), not by naming the feeling. Return \"emotion\": \"{beat['emo']}\".")
    if i == 0:
        avoid = [k for k, v in OPEN.most_common(6) if v >= 2]
        extra.append(f"This is the first line ({card['time_of_day']}): a short opening fitting who you are, said your own way. Many real openings skip 'good morning' and just say who they are or why they called." + (f" Do NOT start with: {avoid}." if avoid else ""))
    if beat.get("hold") == "agent": extra.append("In this turn ONLY tell the caller you are checking or pulling something up in the system, in your own words (e.g. 'One moment, let me pull up your account.', 'Let me check that for you, please hold a second.'), at most ten words, and stop. Do not give any result yet.")
    if beat.get("hold") == "ack": extra.append("The agent is now checking the system. Reply with only a very short acknowledgement or filler, one to four words (e.g. 'Okay.', 'Sure, sure.', 'Hmm, okay.', 'Haan, please.').")
    if i and U and U[-1].get("hold") == "ack" and spk == "S2": extra.append("You have just finished checking: start with what you found, in your own words (not 'Right, so here'), then continue.")
    if i == len(plan["beats"]) - 1: extra.append(f"This is the last line; the talk ends: {card['outcome']}. End naturally, not with a stock goodbye.")
    if cut_in: extra.append(f"You CUT IN while the other person is still talking; they had just said: \"{cut_in}\". Pick up one specific word, number or claim from that unfinished line (repeat it as a question, object to it, correct it, or answer it early) and say your point in 3-12 words of clear, grammatical English, the way people talk over each other. Do not bring up a new topic.")
    if spk == "S1" and R.random() < card["disfluency_rate"]: extra.append("Include ONE natural hesitation or self-correction in this turn (for example 'uh', 'um', 'I mean', 'wait, no', a restarted phrase), placed where a real person would stumble.")
    if spk == "S2" and i:
        mine = sorted({" ".join(re.findall(r"[a-z']+", u["text"].lower())[:2]) for u in U if u["spk"] == "S2"} | {"i understand", "i'm sorry"})
        extra.append(f"Do not start this turn with any of: {mine}; real agents often start straight with the answer or a short reaction.")
    if spk == "S2" and i > 0:
        tot = sum(AGSTART.values()) or 1; av = [k for k, v in AGSTART.most_common(8) if v / tot > .05]
        if av: extra.append(f"Do not start this turn with any of: {av}; real agents often start straight with the answer or a short reaction.")
    cap = 4 if beat.get("hold") == "ack" else 12 if beat.get("hold") == "agent" else card["caller_cap"] if spk == "S1" else 26
    extra.append(f"Keep this turn under {cap} words, one or two short spoken sentences, at most one action or question; always finish the sentence.")
    if fix: extra.append("Your previous attempt had problems, fix them: " + "; ".join(fix))
    peer = card["agent"]["role"] in PEER or card["interaction_type"] == "open chit-chat"
    role_rule = ("You are talking with someone you know: first names or family words, no sir or ma'am, no customer-care talk; share opinions, small stories, tease or disagree a little." if peer else
                 "You are the CALLER: you ask, explain your situation, react and decide; you never check systems, look things up, or promise actions on the agent's behalf." if spk == "S1" else
                 "You are the AGENT: you help within your role. Verification for this call: " + card.get("verification", "") + ". Never ask for it in your first turn, never ask for 'last four digits' unless that is the verification, and phrase it your own way.")
    sysm = WRITER.format(role_rule=role_rule, ids=json.dumps(card["ids"]) if not card.get("verification", "").startswith("none") else "none needed in this conversation: never ask for or give any ID, digits or number", who=who, card=plan["caller_card"] if spk == "S1" else plan["agent_card"] + " FACTS YOU MAY USE: " + " | ".join(plan["facts"]),
                         style=style_for(spk, card), lang=LANG[card["code_switch"]], extra="\n".join(extra))
    hist = "\n".join(f"{card['caller']['name'] if u['spk'] == 'S1' else card['agent']['name']}: {u['text']}" for u in U) or "(nothing yet)"
    return jchat([{"role": "system", "content": sysm}, {"role": "user", "content": "CONVERSATION SO FAR:\n" + hist + "\n\nYour turn now."}], effort="medium" if spk == "S2" else "low", temp=0.95, max_tokens=4000)

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def n2w(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    if n < 1000: return ONES[n // 100] + " hundred" + (" " + n2w(n % 100) if n % 100 else "")
    for v, w in ((10 ** 7, "crore"), (10 ** 5, "lakh"), (1000, "thousand")):
        if n >= v: return n2w(n // v) + " " + w + (" " + n2w(n % v) if n % v else "")
def words(t):
    if HI: return re.sub(r"\s+", " ", t.replace("।", ".").replace("|", ".")).strip()
    t = re.sub(r"(₹|Rs\.?|INR)\s?([\d,]+)", lambda m: n2w(int(m.group(2).replace(",", ""))) + " rupees", t)
    t = re.sub(r"\b(\d{3,4})\b(?=\s*(helpline|number|toll))|\b(1800|104|108|112|1930|1098|1909|1900|198|199|121|1963|139|155260)\b|(?<=\bto )\d{3,6}\b|(?<=\bdial )\d{3,6}\b|(?<=\bcall )\d{3,6}\b|(?<=\bsend )\d{3,6}\b|(?<=\bSMS )\d{3,6}\b", lambda m: " ".join(ONES[int(c)] for c in m.group(0)), t)
    t = re.sub(r"(?i)\b(end(?:s|ing)?(?: with| in)?|ticket(?: number)?|reference(?: number)?|ref|ID|number|account|order|request|complaint(?: number)?|SR)\s*(?:is|number|no\.?|:)?\s*(\d{3,8})\b", lambda m: m.group(1) + " " + " ".join(ONES[int(c)] for c in m.group(2)), t)
    t = re.sub(r"(\d+)\.(\d+)", lambda m: n2w(int(m.group(1))) + " point " + " ".join(ONES[int(c)] for c in m.group(2)), t)
    t = re.sub(r"\d{5,}", lambda m: " ".join(ONES[int(c)] for c in m.group(0)), t)
    t = re.sub(r"(\d+)%", lambda m: n2w(int(m.group(1))) + " percent", t)
    return re.sub(r"\d[\d,]*", lambda m: n2w(int(m.group(0).replace(",", ""))), t)

def cut_line(t):
    w = t.split()
    if len(w) < 6: return None
    for k in range(int(len(w) * .7), 3, -1):
        if not re.search(r"^(um|uh|arre|ji|na|haan|achha|the|a|an|to|of|and|my|your)\W*$", w[k - 1], re.I): return " ".join(w[:k]).rstrip(",.?!") + "—"
    return None

BCP = {"Pure English": ["Mm.", "Okay.", "Right.", "Hmm.", "Yes.", "I see.", "Mm-hmm.", "Okay, okay.", "Yeah.", "Oh.", "Right, right."],
       "English with Indian terms": ["Mm.", "Haan.", "Achha.", "Okay.", "Ji.", "Hmm.", "Right.", "Haan, haan.", "Mm-hmm.", "Achha, achha.", "Oh."]}
if HI: BCP = {"Everyday Hindi": ["हूँ.", "हाँ.", "अच्छा.", "जी.", "ठीक है.", "हम्म.", "हाँ हाँ.", "सही है.", "अच्छा अच्छा.", "जी जी."], "Hindi mixed with English": ["हूँ.", "हाँ.", "अच्छा.", "ओके.", "राइट.", "हम्म.", "हाँ हाँ.", "सही है.", "ओह.", "या."]}
def est_dur(t, rate, pauses=None): return max(0.6, len(t.split()) / rate + 0.2 + (pauses if pauses is not None else 0.35 * len(re.findall(r"[.?!,]\s", t))))
GAP = [((0.2, 0.7), .5), ((0.05, 0.2), .25), ((-0.3, -0.05), .15), ((1.0, 1.8), .10)]   # rubric turn-taking bands: smooth, rapid, overlapped, long
def build_timeline(U, card):
    rate = {"S1": R.uniform(2.5, 3.3), "S2": R.uniform(2.6, 3.2)}; ev = []; last = None
    for i, u in enumerate(U):
        ps = round(sum(R.uniform(0.2, 0.6) for _ in re.findall(r"[.?!,]\s", u["text"])), 2); d = est_dur(u["text"], rate[u["spk"]], ps)
        if i == 0: st = 0.3
        elif u["interrupts"]: st = last["end"] - R.uniform(0.25, 0.6)          # talk over the cut-off line
        elif U[i - 1].get("hold") == "ack": st = last["end"] + R.uniform(2.0, 5.0)  # agent checking the system: real silence
        else:
            (lo, hi), _ = R.choices(GAP, weights=[w for _, w in GAP])[0]; st = last["end"] + R.uniform(lo, hi)
        if last: st = max(st, last["start"] + 0.5)
        last = dict(kind="turn", idx=i, spk=u["spk"], start=round(st, 2), end=round(st + d, 2), pause_s=ps); ev.append(last)
        for b in u.get("backchannels", []):
            bt = st + d * b["word_index"] / max(1, len(u["text"].split())) + R.uniform(0.1, 0.35)
            ev.append(dict(kind="backchannel", idx=i, spk=b["by"], text=b["text"], start=round(bt, 2), end=round(bt + 0.45, 2)))
    ev.sort(key=lambda e: e["start"]); return ev
def place_backchannels(U, card):
    per_min = {"none": 0, "sparse": 2.5, "natural": 5.5, "heavy": 8.0}[card["backchannel"]] * R.uniform(.8, 1.2)
    mins = sum(est_dur(u["text"], 2.9) for u in U) / 60; want = round(per_min * mins)
    slots = [(i, m.end()) for i, u in enumerate(U) if i >= 1 and not u.get("hold") and len(u["text"].split()) >= (5 if u["spk"] == "S1" else 6) for m in re.finditer(r"[.?!,—](\s)", u["text"])
             if len(u["text"][:m.end()].split()) >= (3 if u["spk"] == "S1" else 4) and len(u["text"][m.end():].split()) >= (2 if u["spk"] == "S1" else 3)]
    slots += [(i, m.start() + 1) for i, u in enumerate(U) if i >= 1 and not u.get("hold") and len(u["text"].split()) >= 11 for m in re.finditer(r"(?<=[a-z])\s(?=(?:and|but|because|so|since|otherwise) [a-z])", u["text"])
              if len(u["text"][:m.start()].split()) >= 5 and len(u["text"][m.start():].split()) >= 4 and not re.search(r"\b(?:um|uh|and|but|so|because|or|the|a|to|of|even|as|just)$", u["text"][:m.start()], re.I)]   # 30 Dec: long run-on turns have few commas; people say "hmm" at the clause joins (3.0 -> 2.0 per min since the rhythm change)
    slots += [x for x in slots if U[x[0]]["spk"] == "S1"]   # the agent listens out loud more while the caller explains
    slots = list(dict.fromkeys(slots)) if R.random() < .3 else slots
    for u in U: u["backchannels"] = []
    usedbc = collections.Counter()
    placed = 0
    for i, pos in R.sample(slots, len(slots)):
        if placed >= want: break
        u = U[i]; before = u["text"][:pos].split()
        if len(u["backchannels"]) >= (1 if len(u["text"].split()) < 18 else 2) or any(abs(len(before) - b["word_index"]) < 6 for b in u["backchannels"]) or re.search(r"\?\s*$", u["text"][:pos]) or (u["spk"] == "S2" and "?" in u["text"][pos:]) or i < 2: continue      # none right after a question
        pool = BCP[card["code_switch"]] if u["spk"] == "S2" else [x for x in BCP[card["code_switch"]] if HI or x.rstrip(".") in ("Mm", "Mm-hmm", "Okay", "Right", "I see", "Haan", "Ji", "Hmm", "Achha", "Right, right", "Haan, haan")]
        opts = sorted(pool, key=lambda x: usedbc[x] + R.random()); bt = opts[0]; usedbc[bt] += 1
        u["backchannels"].append(dict(by="S2" if u["spk"] == "S1" else "S1", text=bt, after_word=before[-1].strip(".?!,"), word_index=len(before))); placed += 1
def _old_place_backchannels(U, card):
    rate = {"none": 0, "sparse": .25, "natural": .55, "heavy": .9}[card["backchannel"]]
    usedbc = set()
    for i, u in enumerate(U):
        if i < 2: u["backchannels"] = []; continue
        sents = [m.end() for m in re.finditer(r"[.?!](\s|$)", u["text"])][:-1]
        u["backchannels"] = []
        if len(u["text"].split()) >= 14 and sents and R.random() < rate:
            pos = R.choice(sents); before = u["text"][:pos].split()
            opts = [x for x in BCP[card["code_switch"]] if x not in usedbc] or BCP[card["code_switch"]]; bt = R.choice(opts); usedbc.add(bt)
            u["backchannels"].append(dict(by="S2" if u["spk"] == "S1" else "S1", text=bt, after_word=before[-1].strip(".?!,"), word_index=len(before))); placed += 1

# ---------------- one dialogue ----------------
CLAIMS = """You check an Indian phone conversation for invented specifics. FACT SHEET (what the agent was allowed to rely on) and the conversation follow.
List only turns where the AGENT (the professional) states a GOVERNMENT, REGULATORY, LEGAL or MEDICAL specific that is NOT in the fact sheet AND is likely false, outdated or
unverifiable for India: an official fee, penalty, interest rate, eligibility limit, legal deadline, law or section number, phone number, email, website, scheme rule, or
medicine dose. Do NOT list: the company's or shop's own operational details (its own refund or delivery timelines, pickup slots, appointment times, offers, discounts, payment options,
menu, portions, ticket numbers); anything the caller says about their own life; identifiers; generic procedure ("visit the office with your ID", "a senior officer will call");
widely known true facts (for example fasting eight to twelve hours before a sugar test); hedged statements ("usually a few days", "depends on your plan").
Return ONLY JSON: {"claims": [{"turn": int, "claim": str, "fix": "how to say it without the invented specific"}]}"""
LISTEN = """You are a strict listener checking ONE Indian conversation (S1 = caller or first person, S2 = the agent/professional, or the other friend or relative in a chat between people who know each other) for things that make it sound fake. Flag a turn only for these:
Before judging, follow WHO KNOWS WHAT, turn by turn: a speaker knows only what was said in earlier turns, what their role would really see (an agent sees an account only after the caller gave an ID and the agent checked it), and what people who know each other already know (friends and family know each other's names). Like any listener, notice when someone knows something they could not know yet.
1. a speaker uses a name, number, detail or fact they could not know yet: agent says the caller's name before the caller said it or before looking up the account, caller says the agent's name before the agent said it; or someone asks for what they already know (asks the name after using it); or introduces themselves like an agent ("X speaking")
2. someone gives a number, ID, ending, ticket or amount nobody asked for, or more than was asked (asked for a name, also gives a number)
3. agent asks for, reads out or hints at a PIN, OTP, password or CVV; agent verifies in their very first line
4. a speaker repeats what they already said, or restates the whole problem again
5. a random side story or detail unrelated to the call (festivals, pets, family events) or brought up twice
6. roles mixed: caller talks like the agent, asks the agent for the caller's own ticket/number/ID, or checks systems; agent talks like a customer
7. a line does not follow from the line before it (ignores a question, answers something not asked, mind-reads the other person)
8. an agent line that crams several actions into one breath or ends unfinished; stock empathy ("I understand this is frustrating"); a filler or exclamation in the wrong place ("…, arre." at the end), robotic or written-style wording, stock phrases
9. a wrong process or fact for this domain in India (e.g. telecom porting uses a porting code from SMS to one nine zero zero, not an OTP)
10. the emotion in the words does not match the situation (polite words for an angry caller, cheerful agent at bad news)
11. familiar words ('arre', 'yaar', 'bhai') said to an agent, officer, doctor or stranger; or the talk does not match the situation and relationship: a chat between friends, family or neighbours written as a service call (sir/ma'am, verification, "how can I help"), or a service call where the agent chats like a friend; a verification step where nothing needs the caller's account
Return ONLY JSON: {"issues": [{"turn": int, "type": "listen", "issue": "short", "fix": "what this turn should say instead"}]} - empty list if the call sounds real."""
def listen_check(U, card):
    txt = f"Domain: {card['domain']}. Situation: {card['situation']}. S1 {card['caller']['name']}, S2 {card['agent']['name']} ({card['agent']['role']}).\n" + "\n".join(f"{i}. {u['spk']} {u['speaker']}: {u['text']}" for i, u in enumerate(U))
    o = jchat([{"role": "system", "content": LISTEN}, {"role": "user", "content": txt}], effort="medium", temp=0.2, max_tokens=6000)
    return [dict(turn=c.get("turn"), type="listen", issue=c.get("issue"), fix=c.get("fix")) for c in o.get("issues", []) if isinstance(c, dict)]
POLISH = """You turn ONE written Indian conversation into how it is really SPOKEN (phone or in person). If S2 is a friend, relative or colleague, both talk like people who know each other (no sir/ma'am, no service script) and ignore the agent rules below. Same speakers, same number of lines, same order, same facts, numbers, names and decisions. Only change wording and rhythm. Each line keeps exactly what it does: never add or remove a question, request, verification, offer or piece of information.
Agent (call-centre style, Indian English): short spoken lines; light real script where it fits (e.g. "okay sir", "sure ma'am", "one sec", "let me just check", "I'll just note that"); one brief, plain apology in a complaint call, not more; near the end sometimes "anything else I can help with?"; no stock lines like "I understand your frustration"; no lists; honorific matches the caller's gender.
Caller: spontaneous speech: fragments, small restarts, "see", "actually", "basically", "I mean", "only" (Indian use), repeating a key word when upset; answers only what was asked.
Language: keep the CODE-SWITCH setting: if "Pure English", no Hindi words at all; if "English with Indian terms", at most one or two common words in the whole call (na, haan, achha, arre at the start of an outburst, ji).
Keep: every line ending with — stays unfinished and ends with —; a line that starts right after a cut keeps reacting to the cut words; short hold lines stay short; acknowledgement lines ("Okay.") stay 1-4 words; numbers stay in words, IDs digit by digit; no brands, no new facts, no PIN/OTP requests.
Vary wording: do not start most agent lines the same way.
Return ONLY JSON: {"lines": ["line 0 text", "line 1 text", ...]} with exactly the same number of lines."""
def polish(U, card):
    txt = f"S2 IS: {card['agent']['role']}. CODE-SWITCH: {card['code_switch']}. Caller {card['caller']['name']} ({card['caller']['gender']}), agent {card['agent']['name']} ({card['agent']['gender']}), {card['situation']}.\n" + "\n".join(f"{i}. {u['spk']} {'(cuts in) ' if u['interrupts'] else ''}{u['speaker']}: {u['text']}" for i, u in enumerate(U))
    try: o = jchat([{"role": "system", "content": POLISH}, {"role": "user", "content": txt}], effort="medium", temp=0.7, max_tokens=8000)
    except Exception: return 0
    L = o.get("lines", []); n = 0
    if len(L) != len(U): return 0
    for i, (u, t) in enumerate(zip(U, L)):
        t = words(str(t)).strip()
        if not t or t == u["text"]: continue
        if u.get("cut_off") and not t.endswith(("—", "-")): continue
        if u.get("hold") == "ack" and len(t.split()) > 5: continue
        if rule_errors(t, u["spk"], card, U[:i]): continue
        if t.count("?") != u["text"].count("?") or re.search(r"verif|last (four|4)|digits", t, re.I) and not re.search(r"verif|last (four|4)|digits", u["text"], re.I): continue
        NW = r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty|hundred|thousand|lakh)\b"
        if sorted(re.findall(NW, t.lower())) != sorted(re.findall(NW, u["text"].lower())): continue
        if abs(len(t.split()) - len(u["text"].split())) > max(6, len(u["text"].split()) // 2): continue
        u["orig_text"] = u["text"]; u["text"] = t; n += 1
    return n
def claim_check(U, plan):
    txt = "FACT SHEET (verified true; never list these): " + " | ".join(plan["facts"] + plan.get("vetted", [])) + "\n" + "\n".join(f"{i}. {u['speaker']}: {u['text']}" for i, u in enumerate(U))
    o = jchat([{"role": "system", "content": CLAIMS}, {"role": "user", "content": txt}], effort="medium", temp=0.2, max_tokens=6000)
    return [dict(turn=c.get("turn"), type="invented_specific", issue=c.get("claim"), fix=c.get("fix")) for c in o.get("claims", []) if isinstance(c, dict)]

# 27 Dec (judge audit): persona must fit the role in the situation ("college friends" are not a 50-year-old director; an aunt is older than her nephew)
AGE_OF = [(r"grand(mother|father|ma|pa)|dadi|nani|dada|nana|retired|pensioner|senior citizen|elderly", (60, 85)),
          (r"\b(mother|father|mom|dad|parent|aunt|uncle|mami|mausi|bua|chacha|mama|in-law)\b", (40, 68)),
          (r"school (student|kid|child)|class \d+|teen", (16, 17)), (r"college|student|hostel|fresher|undergrad|nephew|niece|son|daughter|youth", (18, 25)),
          (r"newly ?wed|young couple|first job|intern", (22, 30)), (r"colleague|co-?worker|office|manager|employee", (24, 55))]
def age_range(role):
    for rx, rg in AGE_OF:
        if re.search(rx, role or "", re.I): return rg
    return None
IN_PERSON = r"in person|over (lunch|tea|chai|dinner|breakfast)|lunch break|at the (shop|counter|desk|clinic|office|market|temple|canteen|gate|stall|mandi)|meeting|visit|walk|canteen|class|staff ?room|at home|kitchen|sitting together|face to face|across the"

MIX = collections.Counter()
SVC_T = {"News & current affairs": 0.1, "Entertainment & sports": 0.12, "Food & cooking": 0.25, "Daily life & household": 0.35, "Legal": 0.75, "Healthcare": 0.75, "Retail & e-commerce": 0.65, "Telecom": 0.65, "Travel & hospitality": 0.65}   # 28 Dec 13:50: fewer service calls where they pass 15-18%, more where 35-55%; overall share ~53%
SVC_ROLE = r"customer care|care agent|helpline|help desk|helpdesk|officer|clerk|executive|support agent|call centre|call center|front desk|receptionist|pharmacist|doctor|nurse|counsellor at|advocate|lawyer|agent\b|engineer|technician|store (executive|staff|manager)|shopkeeper|seller|dealer|mechanic|teacher at|principal|warden|conductor|delivery partner"
PEER_WORD = r"\b(friends?|family member|family|neighbours?|cousins?|colleagues?|relatives?|sisters?|brothers?|siblings?|mother|father|parents?|grandparents?|grandmother|grandfather|son|daughter|uncle|aunt|spouse|wife|husband|in-laws?|partner|fianc[eé]e?|girlfriend|boyfriend|classmates?|roommates?|flatmates?)\b"   # 28 Dec: + siblings/parents/in-laws etc
def one(job):
    n, dom = job; t0 = time.time()
    if os.path.exists(f"{a.out}/dom1_{n:07d}.json"): return dict(json.load(open(f"{a.out}/dom1_{n:07d}.json")), _old=True)
    SR = SC[(n - a.start) % len(SC)] if SC else None
    if SR:
        sit = SIT_BY[dom].get(SR["situation"]) or [SR["situation"], SR["emotion_start"].title(), SR["emotion_end"].title()]
        if len(sit) < 5 and re.search(r"\s[–—-]\s|\w[–—]\w", SR.get("who") or "") and "->" not in SR["who"]:   # 29 Dec: situations_v3 rows name who talks to whom; it was dropped here and a random office answered (86% of Legal service calls went to the DLSA)
            sit = list(sit[:3]) + [SR["who"], SR.get("conv_type") or ""]
        rp = random.Random(SR["persona_seed"])
        _w = sit[3] if len(sit) >= 5 else (SR.get("who") or "")
        _side = [x.strip() for x in re.split(r"\s*[–—-]\s*|\s+to\s+|/", _w, maxsplit=1)] if _w else [""]
        _ar = age_range(_side[0]) or (age_range(_w) if re.search(r"friends|classmates|colleagues|hostel mates|batchmates", _w, re.I) else None)
        if not _ar: _ar = age_range(re.split(r"[,;(]| who | tries | asks | wants | gets ", SR["situation"])[0])   # 27 Dec: "Student tries a discount code" got a 45-year-old caller: the situation's subject sets the age too
        for _ in range(300):
            p = rp.choice(P)
            if _ar and not (_ar[0] <= int(p["age"]) <= _ar[1]) and not (_ar[1] < 18 and int(p["age"]) <= 20): continue
            if _ar and _ar[1] <= 25 and re.search(r"director|manager|retired|supervisor|officer", p["occupation"], re.I): continue
            if SR["caller_gender"] and p["sex"].lower() != SR["caller_gender"]: continue
            if dom == "Agriculture" and not (p["zone"] == "Rural" or re.search(r"farm|crop|agri|cultivat|animal|dairy", p["occupation"], re.I)): continue
            break
    else:
        sit = SIT_ORDER[dom][n % len(SIT[dom])]; p = caller_persona(dom)
    cname, reg = name_for(dict(p, _agri=dom == "Agriculture")); g = "female" if p["sex"] == "Female" else "male"
    pname = p["persona"].split(",")[0].strip()
    for k in ("persona",): p = dict(p, persona=p[k].replace(pname, cname).replace(pname.split()[0], cname))
    ag = R.choice(AGENT[dom]); agg = (SR or {}).get("other_gender") or R.choice(["female", "male"]); aname, _ = name_for({"state": p["state"] if dom == "Agriculture" or R.random() < 0.75 else R.choice(list(STATE_REGION)), "cultural_background": "", "sex": agg.title(), "zone": "Rural" if dom == "Agriculture" and re.search(r"farmer|family|neighbour|villager", ag, re.I) else "", "age": p["age"], "occupation": "farmer" if dom == "Agriculture" else ""})
    lo, hi, _ = LENGTH[(lb := R.choices(list(LENGTH), weights=[v[2] for v in LENGTH.values()])[0])]
    if SR: lo = hi = SR["turns"]
    arc = sit[1:3] if len(sit) > 2 else sit[1:] * 2
    who, ct = (sit[3], sit[4]) if len(sit) >= 5 else ("", "")   # research rows: who talks to whom + conversation type
    if who:
        side = [x.strip() for x in re.split(r"\s*[–—-]\s*|\s+to\s+|/", who, maxsplit=1)]
        if len(side) == 2 and side[1]: ag = re.sub(r"\s*\d[\d-]{5,}", "", side[1]).strip()
        peerish = SR["peer"] if SR else not re.search(r"agent|helpline|officer|desk|doctor|care|support|clerk|lawyer|advocate|expert|staff|executive|engineer|operator|counsel|seller|manager|authority|kcc|fta|bank|company|office|centre|center|pharmacist|nurse|teacher|vet", ag.lower())
        if peerish: PEER.add(ag)
    it = pick(ITYPE[dom])
    if SR and not who: it = "open chit-chat" if SR["peer"] else (it if it != "open chit-chat" else "multi-turn QnA")
    if SR and SR["peer"] and ag not in PEER: ag = R.choice([x for x in AGENT[dom] if x in PEER] or ["friend"])
    if SR and not SR["peer"] and not who and (ag in PEER or re.search(r"friend|family|neighbour|cousin|colleague|relative|fellow", ag, re.I)):   # 27 Dec: service rows got peer roles -> 90% chats
        ag = R.choice([x for x in AGENT[dom] if x not in PEER and not re.search(r"friend|family|neighbour|cousin|colleague|relative|fellow", x, re.I)] or AGENT[dom])
    if who:
        it = "open chit-chat" if peerish and not re.search(r"complaint|service|query", ct) else "negotiation" if "negotiat" in ct else "task-oriented" if re.search(r"complaint|service", ct) else "multi-turn QnA" if not peerish else "open chit-chat"
    card = dict(domain=dom, situation=sit[0] + (f" ({who}; {ct})" if who else ""), interaction_type=it, length_band=lb, turns=R.randint(lo, hi),
                emotion_arc=(f"{SR['emotion_start']} -> {SR['emotion_end']}" if SR else f"{arc[0]} -> {arc[-1]}"), intensity=R.choice(["mild", "strong"]), outcome=pick(OUTCOME), context_switch=pick(CTX), abstention=pick(ABST),
                code_switch=pick(CODE), barge_in=pick(BARGE), backchannel=pick(BC), caller_behaviour=pick(BEHAVIOUR), agent_style=pick(AGENT_STYLE), caller_gender=g,
                caller=dict(name=cname, gender=g, age=int(p["age"]), region=reg, desc=f"{p['age']}-year-old {p['sex'].lower()}, {p['occupation']}, from {p['district']}, {p['state']} ({p['zone'].lower()}), first language {p['first_language']}, {p['education_level']}. {p['persona']}"),
                agent=dict(name=aname, gender=agg, role=ag, desc=f"{ag}, {agg}"), first_speaker="S2", time_of_day=R.choice(TOD), opening=pick(OPENING), verification=pick(VERIFY))
    card["first_speaker"] = "S1" if card["opening"].startswith("caller speaks first") else "S2"
    if who:
        _o = age_range(ag) or (age_range(who) if re.search(r"friends|classmates|colleagues|hostel mates|batchmates", who, re.I) else None)
        ca = card["caller"]["age"]
        if re.search(r"nephew|niece|son|daughter|grandchild|grandson|granddaughter", ag, re.I): _o = (max(16, ca - 40), max(17, ca - 15))
        elif re.search(r"aunt|uncle|mother|father|parent|grand", ag, re.I): _o = (ca + 18, min(88, ca + 50)) if not re.search(r"grand", ag, re.I) else (max(60, ca + 40), 88)
        elif re.search(r"friend|classmate|colleague|neighbour|cousin|mate", ag, re.I): _o = (max(16, ca - 5), ca + 5)
        card["agent"]["age"] = R.randint(*_o) if _o and _o[0] <= _o[1] else None
        card["relationship"] = f"S1 {card['caller']['name']} is the {side[0] if len(side) == 2 else 'caller'}; S2 {card['agent']['name']} is the {ag}" + (f" (about {card['agent']['age']})" if card["agent"].get("age") else "") + ". Address each other the way an Indian {0} would (first name, or the right kinship word for the elder, e.g. a nephew says Mausi/Bua/Chachi/Aunty, an aunt uses the nephew's name).".format(side[0] if len(side) == 2 else "person")
    if not card.get("relationship") and (card["interaction_type"] == "open chit-chat" or ag in PEER):
        ca = card["caller"]["age"]; fam = re.search(r"family|relative|cousin", ag, re.I)
        card["agent"]["age"] = R.randint(max(18, ca - 6), ca + 6) if not fam else R.choice([R.randint(max(18, ca - 6), ca + 6), R.randint(ca + 20, min(85, ca + 32)) if ca < 50 else R.randint(max(18, ca - 32), ca - 22)])
        rel = (("older relative (parent, aunt or uncle)" if card["agent"]["age"] > ca + 15 else "younger relative (son, daughter, niece or nephew)" if card["agent"]["age"] < ca - 15 else "sibling or cousin") if fam else ag)
        card["relationship"] = f"S1 {card['caller']['name']} ({ca}) and S2 {card['agent']['name']} ({card['agent']['age']}, {rel}) know each other well. Address each other as Indians in this relationship do (first name or the right kinship word for the elder)."
    if card.get("peer_known"):
        card["relationship"] = card.get("relationship", "") + (" S2 is NOT an expert or official: reacts, asks, shares own experience or what they heard, gives an opinion or at most one practical tip;"
                                                               " never step-by-step procedures, helpline numbers, official statements or promises; no customer-service words (assist, kindly, appreciate, clear steps, sorted).")
    card["medium"] = "in person" if re.search(IN_PERSON, (card["situation"] + " " + ct), re.I) else "phone"
    if card["medium"] == "phone" and SR and SR["peer"] and re.search(PEER_WORD, ag, re.I) and not re.search(r"\bcall|phone|text|message|whatsapp|online|abroad|another city|away\b", card["situation"], re.I) and R.random() < 0.2:
        card["medium"] = "in person"   # 27 Dec: in-person talk was 3% of the pool (target ~10% of chats); friends/family/neighbours often talk face to face
    if ((SR["peer"] and not re.search(SVC_ROLE, ag, re.I)) or bool(re.search(PEER_WORD, ag, re.I)) or bool(re.search(PEER_WORD + r"|\b(friends|flatmates|batchmates|classmates|hostel mates|colleagues|cousins|debate)\b", card["situation"], re.I))) if SR else (card["interaction_type"] == "open chit-chat" or ag in PEER):   # 27 Dec: scenario row decides, but a who-row naming friends/family stays a chat
        card["peer_known"] = True
        card["verification"] = "none: this question needs no account access"; card["opening"] = (("they are already talking in person; starts mid-topic" if R.random() < .5 else "they meet in person; a quick greeting, then straight to the topic") if card.get("medium") == "in person" else pick({k: v for k, v in PEER_OPEN.items() if "in person" not in k}))
        card["first_speaker"] = "S1"   # the person with the news/problem (the scenario's caller) opens; on a phone the other picks up and already knows who it is (saved number / voice)
    if not card.get("peer_known") and "know each other" in card.get("relationship", ""): card.pop("relationship")
    if not card.get("peer_known") and not re.search(r"doctor|advocate|lawyer|officer|principal|counsellor|secretary|manager|expert", ag, re.I) and (card["agent"].get("age") or 99) > 45:
        card["agent"]["age"] = R.randint(22, 42)   # 28 Dec: call-centre / front-desk staff are young; ages copied from the caller (chat logic) gave 60+ helpline agents   # 28 Dec: service call must not carry a friends/family relationship text
    _t = SVC_T.get(dom, 0.7); _n = MIX["chat"] + MIX["svc"]   # 28 Dec: per-domain service share (chat-like domains are mostly everyday talk); overall ~58% service
    if SR and _n >= 5 and ((card.get("peer_known") and MIX["chat"] > (1 - _t) * _n) or (not card.get("peer_known") and MIX["svc"] > _t * _n)) and (abs((MIX["chat"] / _n) - (1 - _t)) > 0.08 or zlib.crc32(f"mix{n}".encode()) % 100 < 85): return None   # 28 Dec: far over target -> skip all (no restart bursts); slightly over -> 85%   # 28 Dec: skip 85%, not all (an all-or-nothing skip starved News once its service rows were used)   # 28 Dec: skip AFTER the card decides chat vs service; balances passes ~60/40
    if card["turns"] < 4: card["barge_in"] = "none"
    # 28 Dec: cut-ins vary with the situation (was a flat none/once/twice -> every domain 74%, never 3+)
    _hot = re.search(r"angry|furious|frustrat|irritat|impatient|annoyed|upset|heated|excited|panic|desperate|argu", " ".join(str(card.get(k, "")) for k in ("emotion_arc", "caller_behaviour", "situation")), re.I)
    _calm = (card["caller"].get("age") or 0) >= 60 or re.search(r"calm|polite|patient|relieved|grateful|content", str(card.get("emotion_arc", "")), re.I)
    _d = {0: .05, 1: .2, 2: .3, 3: .25, 4: .15, 5: .05} if _hot else {0: .45, 1: .4, 2: .15} if _calm else {0: .2, 1: .35, 2: .3, 3: .15}
    _n = 0 if card["turns"] < 4 else R.choices(list(_d), list(_d.values()))[0]
    _ca = sum(R.random() < (.5 if card.get("peer_known") else .72) for _ in range(_n))   # how many by the caller (S1); rest by S2
    card["cuts"] = {"S1": _ca, "S2": _n - _ca}
    _w = lambda n: "once" if n == 1 else "twice" if n == 2 else f"{n} times"
    card["barge_in"] = "none" if not _n else ", ".join(x for x in ((f"caller cuts in {_w(_ca)}" if _ca else ""), (f"{'the other person' if card.get('peer_known') else 'agent'} cuts in {_w(_n - _ca)}" if _n - _ca else "")) if x)
    cb = card["caller_behaviour"]
    card["disfluency_rate"] = {"speaks in half sentences, corrects self": .45, "confused, needs things repeated": .35, "angry, escalates": .25, "over-explains the background": .25}.get(cb, .18)
    card["caller_cap"] = {"cooperative and brief": 12, "impatient, in a hurry": 12, "over-explains the background": 32, "digressive, adds one short side story tied to the problem, then comes back to it": 30}.get(cb, 20)
    if SR: cause, causes = SR["cause"], []; card["scenario"] = dict(n=SR["n"], pattern=SR["pattern"], pattern_name=SR["pattern_name"])
    else: cause, causes = sample_cause(dom, sit[0], p)
    card["cause"] = cause
    dg = lambda k: " ".join(R.choice("zero one two three four five six seven eight nine".split()) for _ in range(k))
    IDK = {"BFSI": ["account_or_card_ending", "complaint_reference_ending"], "Telecom": ["mobile_number_ending", "ticket_ending"],
           "Healthcare": ["hospital_registration_or_card_ending"], "Government services": ["application_reference_ending", "aadhaar_last_four"],
           "Agriculture": ["registration_or_application_ending", "mobile_number_ending"], "Legal": ["complaint_or_case_reference_ending"],
           "Travel & hospitality": ["booking_or_PNR_ending"], "Retail & e-commerce": ["order_number_ending"], "Food & cooking": ["order_number_ending"],
           "Education": ["application_or_roll_number_ending"], "Daily life & household": ["consumer_number_ending"], "Entertainment & sports": ["booking_reference_ending"]}
    card["ids"] = {} if card["interaction_type"] == "open chit-chat" else {k: dg(4) for k in IDK.get(dom, [])}
    plan = direct({k: v for k, v in card.items() if k not in ("caller", "agent")} | dict(caller=f"{cname} ({g}), {card['caller']['desc']}", agent=f"{aname} ({agg})", AGENT_ROLE_OPTIONS=[ag] if who else AGENT[dom], REAL_INDIAN_FACTS=GROUND.get(dom, "")[:3000],
                  ADAPT_RULE="Adapt the CAUSE to these two people (their age, job, place, family): drop or change any detail that does not fit them (a 63-year-old does not have a wife due to deliver).",
                  KNOWLEDGE_RULE="The caller knows only what they lived through (symptoms, what they saw, what they did); a cause hidden inside a company, system or office is found by the agent over the call, not stated by the caller at the start. Nobody uses a name, number or detail before it was said. A phone call has no 'see?' or 'look'.",
                  REAL_CALL_SHAPE="Real calls take several exchanges: clarify, check, explain, offer, reaction. In about a quarter of calls include one small repair (a mishearing, a corrected number, a misunderstanding cleared up). The caller pushes back at least once when the answer is unwelcome. Bad news comes with a short hedge and a reason. Not every problem is solved: some end with a ticket number, a timeline or an honest no.",
                  VERIFY_RULE="Keep the card's verification only if the agent really must open THIS caller's own account, booking, order or record to help; for general questions, offers, rules or an expired coupon, the agent never asks for name or ID. Set beats accordingly.",
                  FACT_RULE="Every fact, rule, scheme, number or procedure in the setting and facts must be true in India today (use REAL_INDIAN_FACTS and ordinary knowledge); never invent one; if unsure, keep it general.")
                  | (dict(S2_ACTS_IN_ORDER=[x["act"] for x in SR["plan"] if x["spk"] == "S2"], S1_EMOTIONS_IN_ORDER=[x["emotion"] for x in SR["plan"] if x["spk"] == "S1"],
                          NOTE="Plan the beats so S2's turns do these acts in this order and S1's feelings follow them; the twist comes from the cause.") if SR else {}))
    ag0 = ag; ag = plan.get("agent_role") or ag; plan["vetted"] = rel_facts(card, dom)
    pk = bool(card.get("peer_known"))   # 28 Dec: keep the planner's fitting role; only undo it if it contradicts chat vs service (was: random domain role -> "railway helpline for a hotel booking")
    if (pk and re.search(SVC_ROLE, ag, re.I) and not re.search(PEER_WORD, ag, re.I)) or (not pk and re.search(PEER_WORD, ag, re.I) and not re.search(SVC_ROLE, ag, re.I)): ag = ag0
    if pk and re.search(SVC_ROLE, ag, re.I) and not re.search(PEER_WORD, ag, re.I):   # 28 Dec: a chat situation must not keep a support agent
        m = re.search(PEER_WORD, card["situation"], re.I); ag = m.group(1) if m else R.choice([x for x in AGENT[dom] if re.search(PEER_WORD, x, re.I)] or ["friend"])
    card["agent"].update(role=ag, desc=f"{ag}, {agg}")
    B = plan["beats"][:card["turns"] + 2]
    for k, b in enumerate(B):  # force alternation from the first speaker
        b["spk"] = card["first_speaker"] if k % 2 == 0 else ("S1" if card["first_speaker"] == "S2" else "S2")
    plan["beats"] = B
    if card["interaction_type"] == "negotiation":
        plan["beats"].insert(max(1, len(plan["beats"]) // 2), dict(spk="S1", goal="push back: ask for a waiver, discount, refund, better option or compensation, or say they will go elsewhere"))
        if len(plan["beats"]) >= 8: plan["beats"].insert(len(plan["beats"]) * 3 // 4, dict(spk="S1", goal="bargain again: reject or question the agent's offer and ask for more, or name a competitor's better deal"))
        B = plan["beats"] = plan["beats"][:card["turns"] + 2]
        for k, b in enumerate(B): b["spk"] = card["first_speaker"] if k % 2 == 0 else ("S1" if card["first_speaker"] == "S2" else "S2")
    sys_role = re.search(r"agent|helpline|care|support|desk|executive|operator|clerk|kendra|enquiry|booking|customer service|front desk|insurance|bank|tpa|kcc|call cent", card["agent"]["role"], re.I) and not re.search(r"lawyer|advocate|doctor|physician|nurse|vet|teacher|lecturer|tutor|counsel|coach|engineer|plumber|electrician|lineman|guard|police|judge", card["agent"]["role"], re.I)
    if card["interaction_type"] != "open chit-chat" and card["agent"]["role"] not in PEER and sys_role:   # holds only for roles that really look something up in a system (audit 27 Dec: lawyer saying "please hold")
        nh = R.choices([0, 1, 2], weights=[.25, .55, .2])[0]
        for _ in range(nh):
            ks = [k for k in range(2, len(B) - 1) if B[k]["spk"] == "S2" and not B[k].get("hold") and not B[k - 1].get("hold")]
            if not ks: break
            k = R.choice(ks)
            B[k:k] = [dict(spk="S2", goal="say briefly that you will check the thing just asked about (the ticket, the plan options, coverage, the transaction) in the system now", hold="agent"), dict(spk="S1", goal="short acknowledgement while the agent checks", hold="ack")]
        plan["beats"] = B
    ncut = {"caller cuts in once": 1, "caller cuts in twice": 2, "agent cuts in to clarify": 1, "agent keeps talking over caller briefly": 1}.get(card["barge_in"], 0)
    cutter = "S2" if card["barge_in"].startswith("agent") else "S1"
    slots = [k for k in range(2, len(B)) if B[k]["spk"] == cutter and not B[k].get("hold") and not B[k - 1].get("hold")]; left = ncut
    if SR:   # planned turn-by-turn emotion: caller emotions in order on S1 beats, the other side's act + tone on S2 beats; hold beats keep the emotion
        e1 = [x["emotion"] for x in SR["plan"] if x["spk"] == "S1"]; a2 = [x for x in SR["plan"] if x["spk"] == "S2"]; k1 = k2 = 0; last1 = e1[0] if e1 else "neutral"
        for b in B:
            if b.get("hold"): b["emo"] = last1 if b["spk"] == "S1" else "calm"; continue
            if b["spk"] == "S1": b["emo"] = last1 = e1[min(k1, len(e1) - 1)] if e1 else "neutral"; k1 += 1
            else:
                x = a2[min(k2, len(a2) - 1)] if a2 else dict(act="", emotion="calm"); b["emo"] = x["emotion"]; b["act"] = x.get("act", ""); k2 += 1
    U, log = [], []
    if a.compose:   # 27 Dec: Qwen writes the whole talk with reasoning (turn-by-turn gpt-oss drafts failed the judge ~100%)
        import judge as J
        if os.environ.get("MOBILE") == "1" and not card.get("peer_known") and card.get("medium") != "in person" and not card.get("verification", "none").startswith("none") and dom in ("Telecom", "Retail & e-commerce", "Travel & hospitality", "Government services", "Healthcare", "Education", "Food & cooking", "Entertainment & sports"):
            _mr = random.Random(f"mob{n}")
            if _mr.random() < .7: card["mobile"] = new_mobile(_mr); card["verification"] = "agent asks once for the registered mobile number, after hearing the problem"
        card["_facts"] = list(plan.get("facts") or []) + list(plan.get("vetted") or [])
        if card.get("peer_known"):   # 29 Dec: this note went into every talk, primed ID questions and made friends warn each other about passwords (7% of chats)
            card["_facts"] = [x for x in card["_facts"] if not re.search(r"never ask for .{0,30}(OTP|Aadhaar)|last four digits", str(x), re.I)]
        J.TOK.log = []
        U = J.compose2(card, SR or {}, plan["setting"], a.judge_url)
        card.pop("_facts", None)
        for u in U: u["text"] = words(u["text"])
        for k in range(1, len(U)):   # mark cut-ins the writer wrote (turn ends with a dash)
            if U[k - 1]["text"].rstrip().endswith(("—", "--")): U[k - 1]["cut_off"] = True; U[k]["interrupts"] = True
        for _who, _need in (card.get("cuts") or {}).items():   # fallback per side: cut a long turn of the other speaker
            _have = sum(1 for u in U if u.get("interrupts") and u["spk"] == _who)
            if _have >= _need: continue
            _vic = "S2" if _who == "S1" else "S1"
            cand = [k for k in range(1, len(U) - 2) if U[k]["spk"] == _vic and not U[k].get("cut_off") and not U[k + 1].get("interrupts") and len(U[k]["text"].split()) >= 9 and U[k + 1]["spk"] == _who]
            for k in R.sample(cand, min(len(cand), _need - _have)):
                c = cut_line(U[k]["text"])
                if c: U[k]["text"] = c; U[k]["cut_off"] = True; U[k + 1]["interrupts"] = True
        B = [dict(spk=u["spk"], emo=u["emotion"]) for u in U]
    for i, b in enumerate(B if not a.compose else []):
        cut_in = None
        rest = len([k for k in slots if k >= i])
        if left and i in slots and U and len(U[-1]["text"].split()) >= 9 and (R.random() < left / max(1, rest) + .4):
            c = cut_line(U[-1]["text"])
            if c: U[-1]["text"] = c; U[-1]["cut_off"] = True; cut_in = c; left -= 1
        fix = None
        for t in range(3):
            o = write_turn(card, plan, U, i, b, cut_in=cut_in, fix=fix); o["text"] = words(o.get("text", "")); e = rule_errors(o.get("text", ""), b["spk"], card, U)
            if not e: break
            fix = e; log.append(dict(turn=i, try_=t, problems=e))
        if b["spk"] == "S2" and i > 0: AGSTART[" ".join(re.findall(r"[a-z']+", o.get("text", "").lower())[:2])] += 1
        if i == 0: OPEN[" ".join(re.findall(r"[a-z']+", o.get("text", "").lower())[:2])] += 1
        U.append(dict(spk=b["spk"], speaker=cname if b["spk"] == "S1" else aname, text=o.get("text", "").strip(), emotion=b.get("emo") or o.get("emotion", "neutral"), interrupts=bool(cut_in), problems=e, hold=b.get("hold")))
    npol = polish(U, card) if not a.compose else 0
    rev, rounds = review_fix(card, plan, U, B, dom, cname, aname) if not a.judge_url else ([], 0)
    left_rules = [u["problems"] for i, u in enumerate(U) if rule_errors(u["text"], u["spk"], card, U[:i])]
    jres = None
    if a.judge_url:   # 27 Dec: Qwen3.5-397B rewrites the whole talk, then judges it (with reasoning); up to 2 rounds; pass = no major issue
        import judge as J
        HARD = re.compile(r"no Latin letters|no digits or symbols|textbook or stock Hindi|never asks for a PIN|invented scheme name|nobody asked for a number|no ID number at all|phone or helpline number|caller's name yet|agent's name unless|only said to friends and family|never ask who this is|face to face|cute metaphors|placeholder or sequential")
        for jr in range(int(os.environ.get("JROUNDS", "2"))):
            try:
                U2 = J.rewrite(dict(card=dict(card, judge=jres), utterances=U), a.judge_url) if not (a.compose and jr == 0) else None
                if U2:
                    for u in U2: u["text"] = words(u["text"])
                    U = U2; B = B + [dict(spk=u["spk"]) for u in U[len(B):]]
                fix_mobile(U, card)
                _hr0 = [(i, e) for i, u in enumerate(U) for e in rule_errors(u["text"], u["spk"], card, U[:i]) if HARD.search(e)]   # 28 Dec: free code check BEFORE the judge; a hard-rule break goes straight to rewrite (saves a ~12k-token judge call)
                if _hr0: jres = dict(verdict="fail", scores={}, issues=[dict(turn=i, rule="hard", axis="rules", severity="major", quote=U[i]["text"][:80], issue=e, fix="rewrite this turn to obey the rule") for i, e in _hr0[:8]] + [dict(turn=i - 1, rule="hard", axis="rules", severity="major", quote=U[i - 1]["text"][:80], issue="this turn asks for a number that the talk does not need, which forces the wrong answer after it", fix="ask for something else that moves the matter on (the place, since when, what happened, the date) and change the answer in the next turn to match, with no digits of any ID or phone") for i, e in _hr0[:8] if i > 0 and re.search(r"no ID number|phone or helpline|placeholder or seq", e) and re.search(r"number|digits|\bID\b|reference|registered", U[i - 1]["text"], re.I)][:3], summary="hard rules (code check before judge)")
                else: jres = J.judge(dict(card=card, utterances=U), a.judge_url)
            except Exception as x: jres = dict(verdict="error", scores={}, issues=[], summary=repr(x)[:150])
            if jres["verdict"] == "pass":
                hr = [(i, e) for i, u in enumerate(U) for e in rule_errors(u["text"], u["spk"], card, U[:i]) if HARD.search(e)]
                _ci = [k for k in range(1, len(U)) if U[k - 1]["text"].rstrip().endswith(("—", "--"))]; _cp = sum((card.get("cuts") or {}).values())   # 28 Dec: writer overshot (8 written vs 5 planned)
                if card.get("cuts") is not None and len(_ci) > _cp + 2: hr.append((_ci[-1], f"too many cut-ins: {len(_ci)} turns break off with a dash but the plan has {_cp}; keep at most {_cp}, let the others finish their sentences"))
                if not hr or jr == int(os.environ.get("JROUNDS", "2")) - 1: break
                jres = dict(jres, verdict="fail", issues=[dict(turn=i, rule="hard", axis="rules", severity="major", quote=U[i]["text"][:80], issue=e, fix="rewrite this turn to obey the rule") for i, e in hr[:6]])   # 27 Dec: 17% of judge passes died on code rules -> fix them instead
        left_rules = [h for i, u in enumerate(U) if (h := [e for e in rule_errors(u["text"], u["spk"], card, U[:i]) if HARD.search(e)])]   # compose mode: only hard rules block; style is the judge's job
        rev = [] if jres["verdict"] == "pass" else [dict(type="judge", issue=jres.get("summary", ""), scores=jres.get("scores"))]
        card["left_rules"] = left_rules
    if jres.get("verdict") == "error": raise RuntimeError("judge unreachable: " + str(jres.get("summary"))[:80])   # 28 Dec: no file -> row is redone on the next pass instead of being saved as a false fail
    card["judge"] = jres
    if a.judge_url: card["judge_round"] = jr; card["tokens"] = list(getattr(J.TOK, "log", [])); J.TOK.log = []   # 27 Dec: per-stage token ledger for speed work
    place_backchannels(U, card); timeline = build_timeline(U, card)
    return finish(n, card, causes, plan, U, timeline, rev, rounds, left_rules, log, t0, cname, aname, ag)

def review_fix(card, plan, U, B, dom, cname, aname, max_rounds=3):
    rev, rounds = [], 0
    try:
      for rounds in range(1, max_rounds + 1):
        rev = review([dict(speaker=u["speaker"], emotion=u["emotion"], text=u["text"]) for u in U], dom, plan["setting"] + "\nVERIFIED FACTS (checked and true for India; do not flag statements that match them): " + " | ".join(plan["facts"] + plan["vetted"]), lambda m: chat(m, effort="medium", temp=0.3, max_tokens=6000)) + claim_check(U, plan) + listen_check(U, card)
        for r in rev:   # rewrite only the flagged turns, once
            k = r.get("turn")
            if isinstance(k, int) and 0 <= k < len(U) and not U[k]["interrupts"]:
                o = write_turn(card, plan, U[:k], k, B[k], fix=[f"{r.get('issue')} -> {r.get('fix')}"])
                o["text"] = words(o.get("text", ""))
                if U[k].get("cut_off") and o.get("text"): o["text"] = cut_line(o["text"]) or o["text"]
                if not rule_errors(o.get("text", ""), B[k]["spk"], card, U[:k]): U[k]["text"] = o["text"].strip(); U[k]["emotion"] = o.get("emotion", U[k]["emotion"]); U[k]["rewritten"] = r.get("type")
        if not rev or rounds == max_rounds: break
    except Exception as x: rev = [dict(type="review_failed", issue=repr(x)[:120])]
    return rev, rounds

_QM = re.compile(r"((?:^|[.!?]\s+)(?:(?:can|could|may|will|would|is|are|was|were|have|has|should|shall|does)\s+|(?:do|did)\s+(?!it\b|this\b|that\b|so\b)(?:i|you|he|she|it|we|they|there|this|that|my|your|his|her|our|their|anyone|someone|anybody)\b|(?:what|which|when|where|why|who)\s+(?:is|are|was|were|do|does|did|can|could|will|would|should|if|about|else|next|happened|time|number|kind|type)\b|how\s+(?:much|many|long|far|old|is|are|was|do|does|did|can|could|will|to)\b)[^.!?—]{0,120})\.(?=\s|$)", re.I)
def fix_qmarks(t):   # 28 Dec: 2.3% of turns were questions ending in "." (also makes Drama 3 voice them flat)
    return _QM.sub(lambda m: m.group(1) + "?", t)

def finish(n, card, causes, plan, U, timeline, rev, rounds, left_rules, log, t0, cname, aname, ag):
    import repair_pass as RP
    for u in U: u["text"] = u["text"] if HI else RP.qmarks(u["text"])   # 29 Dec: fix_qmarks turned "Have a nice day." into a question
    import emotion_fix; HI or emotion_fix.fix_emotions(U)   # 29 Dec: sad news sounds sad, the first reply concerned
    sysprompt = (f"You are {aname}, {ag}. You are speaking with {cname}, {card['caller']['desc'].split('.')[0]}. Situation: {plan['setting']} "
                 f"Behave as a {card['agent_style']} {ag.split(' on ')[0]}; speak Indian English ({card['code_switch'].lower()}).")
    d = dict(id=f"dom1_{n:07d}", card=card, cause_candidates=causes, plan=plan, system_prompt=sysprompt, utterances=U, timeline=timeline, est_seconds=round(max(e["end"] for e in timeline), 1), review=rev, review_rounds=rounds, status="pass" if not rev and not left_rules else "fail", rule_log=log, secs=round(time.time() - t0))
    json.dump(d, open(f"{a.out}/{d['id']}.json", "w"), indent=1, ensure_ascii=False)
    return d

def repair(f):
    d = json.load(open(f))
    if d.get("status") == "pass" or d.get("repaired"): return None
    card, plan, U = d["card"], d["plan"], d["utterances"]; dom = card["domain"]; B = plan["beats"]
    for u in U: u.pop("backchannels", None)
    rev, rounds = review_fix(card, plan, U, B, dom, card["caller"]["name"], card["agent"]["name"], max_rounds=3)
    left = [1 for i, u in enumerate(U) if rule_errors(u["text"], u["spk"], card, U[:i])]
    place_backchannels(U, card); d["timeline"] = build_timeline(U, card); d["est_seconds"] = round(max(e["end"] for e in d["timeline"]), 1)
    d.update(review=rev, review_rounds=d.get("review_rounds", 0) + rounds, status="pass" if not rev and not left else "fail", repaired=True)
    json.dump(d, open(f, "w"), indent=1, ensure_ascii=False); return d["status"]
if a.repair:
    fs = sorted(glob.glob(f"{a.out}/*.json"))
    with ThreadPoolExecutor(a.workers) as ex:
        print(collections.Counter(ex.map(lambda f: (lambda: repair(f))() , fs)), flush=True)
    sys.exit(0)
SIT_ORDER = {d: R.sample(v, len(v)) for d, v in SIT.items()}
SC = [json.loads(l) for l in open(a.scenarios)] if a.scenarios else None   # scenario step rows (generate_scenarios.py): one dialogue per row
SIT_BY = {d: {x[0]: x for x in v} for d, v in SIT.items()}
for _f in glob.glob(a.out + "/dom1_*.json"):   # 28 Dec: seed the 60/40 balance from the pool already written (each restart revisited skipped chat rows with an empty counter)
    try:
        _d = json.load(open(_f))
        if _d.get("status") == "pass": MIX["chat" if _d["card"].get("peer_known") else "svc"] += 1
    except Exception: pass
print(json.dumps(dict(seed_mix=dict(MIX))), flush=True)
jobs = [(a.start + k * 100000 + j, dom) for k, dom in enumerate(a.domains.split(",")) for j in range(a.per)]
with ThreadPoolExecutor(a.workers) as ex:
    def safe(j):
        try: return one(j)
        except Exception as x: import traceback; return dict(err=repr(x)[:200], tb=traceback.format_exc()[-600:], job=j)
    for d in ex.map(safe, jobs):
        if d is None: continue
        if d.get("status") == "pass" and not d.get("_old"): MIX["chat" if d["card"].get("peer_known") else "svc"] += 1   # 27 Dec: balance PASSES ~60/40 (service calls pass about half as often)
        if "err" in d: print(json.dumps(d), flush=True); continue
        c = d["card"]; print(json.dumps(dict(id=d["id"], dom=c["domain"], sit=c["situation"], turns=len(d["utterances"]), status=d["status"], review=[r.get("type") for r in d["review"]], secs=d["secs"]), ensure_ascii=False), flush=True)
