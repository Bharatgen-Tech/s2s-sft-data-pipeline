"""Pre-plan the Indian replacements for each Behavior-SD dialogue (python + spaCy NER), before any LLM call.
Usage: PYTHONPATH=<spacy dir> python3 plan.py <out plans.jsonl> --n 200 --seed 1"""
import sys, json, glob, random, re, collections, argparse, spacy
sys.path.insert(0, __import__("os").path.dirname(__file__)); from pools import *
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--n", type=int, default=200); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--root", default="/nvme/dhruv.patil_domains/open_dialog/behavior_sd_json"); a = ap.parse_args()
F = sorted(glob.glob(f"{a.root}/*/*/*.json")); random.Random(a.seed).shuffle(F); F = F[:a.n]
nlp = spacy.load("en_core_web_sm"); R = random.Random(a.seed + 7)
used = collections.Counter(); city_used = collections.Counter(); bc_used = collections.Counter(); loc_used = collections.Counter()
FAMILY = re.compile(r"\b(sister|brother|mom|mother|dad|father|husband|wife|son|daughter|cousin|aunt|uncle|grandma|grandmother|grandpa|grandfather|family|parents?|sibling)\b", re.I)
NOTNAME = set("hmm mmm glad nah kinda cafe café perfect assistance graphs instagram twitter tiktok scrabble okay yeah wow hey oh".split())
def least(pool, ctr):  # least-used name/city, random among ties
    m = min(ctr[x] for x in pool); c = R.choice([x for x in pool if ctr[x] == m]); ctr[c] += 1; return c
def region(): return R.choices(list(REGION_W), weights=list(REGION_W.values()))[0]
def name_pair(reg): f, m = NAMES[reg]; return dict(if_female=least(f, used), if_male=least(m, used), region=reg)
def wchoice(opts, cap, local):
    ok = [(t, w) for t, w in opts if local[t] < cap] or opts
    t = R.choices([t for t, _ in ok], weights=[w / (1 + bc_used[t] / 50) for t, w in ok])[0]; local[t] += 1; bc_used[t] += 1; return t
def job(t):
    t = t.lower()
    if "laugh" in t: return "laugh"
    w = re.findall(r"[a-z'-]+\??", t)
    for j in ["sympathy", "admire", "interest"]:
        if any(x.rstrip("?") in JOB_OF[j] or x in JOB_OF[j] for x in w): return j
    if t.strip().endswith("?"): return "interest"
    return "agree"
with open(a.out, "w") as out:
    for i, f in enumerate(F):
        j = json.load(open(f)); sp = j["speakers"]; full = j["narrative"] + "\n" + "\n".join(u["tts_text"] for u in j["utterances"])
        cs = CODE_SWITCH[i % 2]; r1 = region(); r2 = r1 if FAMILY.search(full) or R.random() < 0.6 else region()
        plan = dict(code_switch=cs, speakers={sp[0]: name_pair(r1), sp[1]: name_pair(r2)}, setting_city=least(REGION_CITIES[r1], city_used))
        doc = nlp(full); others = {}; places = {}; money = []
        for e in doc.ents:
            t = e.text.strip()
            if e.label_ == "PERSON":
                for w in t.split():
                    if w[:1].isupper() and w.isalpha() and len(w) > 2 and w.lower() not in NOTNAME and w not in sp and w not in others: others[w] = name_pair(R.choice([r1, r2]))
            elif e.label_ in ("GPE", "LOC") and t.lower() not in WORLD:  # tagger mistake: unusual first name tagged as a place
                for w in t.split():
                    if w[:1].isupper() and w.isalpha() and len(w) > 2 and w.lower() not in NOTNAME and w not in sp and w not in others: others[w] = name_pair(R.choice([r1, r2]))
            elif e.label_ in ("GPE", "LOC", "FAC") and t not in places and t[:1].isupper() and t not in sp:
                if t.lower() in US_PLACES or t.lower() in {'america','united states','usa','the us','u.s.','hollywood','new jersey','michigan','ohio','oregon','utah','nevada','arizona','florida','texas','california','colorado','hawaii','alaska','georgia','washington','chicago','boston','seattle','miami','las vegas','los angeles','san francisco','new york'} or e.label_ == "FAC": places[t] = R.choice(TRIPS + REGION_CITIES[r1]) if e.label_ != "FAC" else R.choice(["MG Road", "Station Road", "Linking Road", "Park Street", "the main market"])
                else: places[t] = t if R.random() < 0.5 else R.choice(FOREIGN)
            elif e.label_ == "MONEY": money.append(t)
        for m in re.finditer(r"\b(?:hey|hi|thanks|bye),? ([A-Z][a-z]{2,})\b", full):  # names in address the tagger missed
            w = m.group(1)
            if w not in sp and w not in others and w.lower() not in NOTNAME: others[w] = name_pair(R.choice([r1, r2]))
        swaps = {}
        for pat, opts in SWAPS.items():
            m = re.search(rf"\b({pat})\b", full, re.I)
            if m: swaps[m.group(1)] = R.choice(opts)
        local = collections.Counter(); bcs = []
        for u in j["utterances"]:
            row = []
            for b in u["backchannels"]:
                jb = job(b["tts_text"]); eng, ind = BC[jb]; opts = eng + (ind if cs != "Pure English" else [])
                row.append(dict(original=b["tts_text"], job=jb, text=wchoice(opts, LIMITS["same_backchannel_max"], local), emotion="laughing" if jb == "laugh" else ""))
            bcs.append(row)
        loc_used.update([]); plan.update(local_details=[least(LOCAL, loc_used) for _ in range(R.choice([1, 2]))], other_people=others, places=places, money=money, swaps=swaps, backchannels=bcs)
        out.write(json.dumps(dict(file=f, plan=plan), ensure_ascii=False) + "\n")
print("planned", len(F), "| distinct speaker names used:", sum(1 for v in used.values() if v), "| cities:", len(city_used), "| top backchannels:", bc_used.most_common(8))
