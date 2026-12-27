"""Scenario step (27 Dec 2026), before dialogue generation, after the idea in Priti's BFSI pipeline (scenario scripts first,
then one dialogue per script). For each domain:
  1. cause bank: gpt-oss writes ~100 distinct concrete causes per situation (5 calls of 20, each told what it already has;
     near-duplicates dropped by word overlap). Saved in scenarios/causes_<slug>.json, resumable.
  2. scenario rows, all unique: situation x cause x pattern (emotion_map.json shares) x length x persona seed x opening seed;
     each row carries a turn-by-turn plan: the other speaker's act on each turn and the emotion it leaves the caller in,
     computed by the transition rules (no trigger no change; up one at once after an unwelcome fact or a mistake;
     a raised emotion holds two caller turns; down one per helpful turn, two for good news; agent tone never rises).
  Writes scenarios/<slug>.jsonl (N rows). gen_dom.py --scenarios uses row n-start for dialogue n.
Usage: python generate_scenarios.py URLS_FILE N [domains...]"""
import json, sys, re, random, os, time, collections, urllib.request, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = f"{HERE}/../scenarios"; os.makedirs(OUT, exist_ok=True)
U = [u.strip() for u in open(sys.argv[1]).read().replace("\n", ",").split(",") if u.strip()]; N = int(sys.argv[2])
V = json.load(open(f"{HERE}/situations_v2.json")); EM = json.load(open(f"{HERE}/emotion_map.json"))
DOMS = sys.argv[3:] or [d for d in V if d not in ("BFSI", "QnA education")]
slug = lambda d: re.sub(r"[^a-z0-9]+", "_", d.lower()).strip("_")
PEER_SHARE = {"News & current affairs": .75, "Entertainment & sports": .7, "Food & cooking": .45, "Daily life & household": .4, "Education": .25}
SERVICE_WORDS = r"agent|helpline|officer|desk|doctor|care|support|clerk|lawyer|advocate|expert|staff|executive|engineer|operator|counsel|seller|manager|authority|kcc|fta|bank|company|office|centre|center|pharmacist|nurse|teacher|vet|lineman|driver|delivery|shop|restaurant|hotel|airline|railway|police|court|school|college|hospital|clinic|insurer|tpa|portal|kendra|board|agency"
FEM = r"\b(mother|mom|maa|grandmother|nani|dadi|daughter|wife|sister|aunty|aunt|bhabhi|daughter-in-law|mother-in-law|woman|women|girl|she|her|homemaker|housewife|didi|niece)\b"
MAS = r"\b(father|dad|papa|grandfather|nana|dada|son|husband|brother|uncle|son-in-law|father-in-law|man|boy|he|his|bhaiya|nephew)\b"

_UT = [0]
def urls():   # re-read the URL file every 5 min, so new servers join without a restart
    global U
    if time.time() - _UT[0] > 300:
        try: U = [u.strip() for u in open(sys.argv[1]).read().replace("\n", ",").split(",") if u.strip()] or U
        except Exception: pass
        _UT[0] = time.time()
    return U
def chat(msgs, effort="low", max_tokens=6000, temp=1.0):
    b = json.dumps(dict(model="openai/gpt-oss-120b", messages=msgs, reasoning_effort=effort, max_tokens=max_tokens, temperature=temp)).encode()
    for _ in range(4):
        try:
            t = json.load(urllib.request.urlopen(urllib.request.Request(random.choice(urls()), b, {"Content-Type": "application/json"}), timeout=900))["choices"][0]["message"]["content"]
            return json.loads(re.search(r"\{.*\}", t, re.S).group(0))
        except Exception: pass
    return {}

GROUND = json.load(open(f"{HERE}/grounding.json"))
CP = """You write the CAUSE BANK for one situation in a dataset of realistic Indian conversations. A cause is the concrete reason behind this
exact conversation today: what happened, to whom, with one specific everyday detail (an object, place, time of year, family detail, an earlier step).
GROUNDING: real Indian data for this domain is given in real_facts (and, when present, real_queries: actual questions people asked). Base the causes on
these real patterns and on ordinary Indian life. Most real causes are mundane: a missed step, a misunderstood rule, a delay, cost, a document problem,
a family need, the season, a new life stage. Do NOT use coincidences, disasters, outbreaks, protests, crimes, deaths or freak accidents unless the situation
itself is about them. Do NOT invent schemes, rules, numbers, deadlines or medical, legal or technical claims; anything factual must be true in India today.
Write {n} causes, clearly different from each other and from already_have: vary the people, place (village, small town, metro), life stage, money level,
channel and season, not by inventing strange events. Every cause must fit THIS situation and the two people talking. No brand names. One sentence each, 12-30 words.
Return ONLY JSON: {{"causes": ["...", ...]}}"""
JP = """You check causes for a dataset of realistic Indian conversations. For each numbered cause, keep it only if ALL hold: (1) it commonly or plausibly happens
in India today, the kind of thing a helpline worker, doctor, officer, shopkeeper or friend would recognise; (2) every factual claim in it is correct (medicine,
law, rules, schemes, technology, agriculture, geography); (3) it is not a far-fetched coincidence or melodrama; (4) it fits the situation. Be strict.
Return ONLY JSON: {"keep": [numbers of the causes to keep]}"""
ws = lambda t: set(re.findall(r"[a-z]{4,}", t.lower()))
def near(a, L, th=.5): return any(len(ws(a) & ws(b)) / max(1, len(ws(a) | ws(b))) >= th for b in L)
KCC = None; KLOCK = __import__("threading").Lock()
def kcc_queries(sit, k=15):
    global KCC
    with KLOCK:
      if KCC is None:
        import pyarrow.parquet as pq
        t = pq.read_table("/nvme/dhruv.patil/dl_kcc/kcc.parquet", columns=["QueryText", "StateName", "Crop"]).to_pylist()
        KCC = [r for r in t if r["QueryText"] and 15 <= len(r["QueryText"]) <= 200]
    w = [x for x in ws(sit) if x not in {"farmer", "asks", "about", "what", "when", "which", "should", "with", "from", "their", "after", "field"}]
    hits = [r for r in KCC if sum(x in r["QueryText"].lower() for x in w) >= max(1, min(2, len(w)))]
    random.Random(sit).shuffle(hits)
    return [f"{r['QueryText']} ({r['StateName'].title() if r['StateName'] else ''})" for r in hits[:k]]
def bank_for(dom, row, want=45):
    have = []; base = dict(domain=dom, situation=row[0], who_talks=row[3] if len(row) > 3 else "", conversation_type=row[4] if len(row) > 4 else "",
                           emotion=f"{row[1]} -> {row[2]}", real_facts=GROUND.get(dom, ""))
    if dom == "Agriculture": base["real_queries"] = kcc_queries(row[0])
    for _ in range(5):
        if len(have) >= want: break
        o = chat([{"role": "system", "content": CP.format(n=20)}, {"role": "user", "content": json.dumps(base | dict(already_have=have[-60:]), ensure_ascii=False)}], effort="medium")
        cand = [str(c).strip() for c in o.get("causes", []) if 40 <= len(str(c).strip()) <= 260]
        cand = [c for c in cand if not near(c, have)]
        if not cand: continue
        j = chat([{"role": "system", "content": JP}, {"role": "user", "content": json.dumps(dict(domain=dom, situation=row[0], causes={i + 1: c for i, c in enumerate(cand)}), ensure_ascii=False)}], effort="medium", temp=0.2)
        keep = {int(x) for x in j.get("keep", []) if str(x).isdigit()}
        have += [c for i, c in enumerate(cand) if i + 1 in keep and not near(c, have)]
    return have

def is_peer(dom, row, rng):
    who, ct = (row[3], row[4]) if len(row) > 4 else ("", "")
    if who:
        other = re.split(r"\s*[–—-]\s*|\s+to\s+|/", who, maxsplit=1)[-1]
        return not re.search(SERVICE_WORDS, other.lower()) and not re.search(r"complaint|service", ct)
    return rng.random() < PEER_SHARE.get(dom, .3)

def plan_turns(pattern, acts, start, turns, rng, peer):
    """Expand the pattern's act shape to `turns` beats and walk the emotion ladder. Returns [{spk, act, code, emotion}]."""
    lad = EM["ladders"][EM["start_ladder"].get(start.lower(), "upset" if not peer else "joy")]
    pos = lad.index(start.lower()) if start.lower() in lad else lad.index("neutral")
    shape = list(pattern["shape"]); fill = ["F2", "A1"] if not peer else ["N2", "H1"]
    n_other = max(1, turns // 2)
    tw = [i for i, c in enumerate(shape) if acts[c]["group"] in ("unwelcome", "mistake")]
    while len(shape) < n_other:   # extra turns go after the last twist, so the talk has room to come down
        lo = (tw[-1] + 1) if tw else 1; shape.insert(rng.randint(lo, max(lo, len(shape) - 1)), rng.choice(fill))
    if len(shape) > n_other:   # short talk: keep opening, the twist(s) and the close
        keep = [0] + [i for i, c in enumerate(shape) if acts[c]["group"] in ("unwelcome", "mistake")][:2] + [len(shape) - 1]
        rest = [i for i in range(len(shape)) if i not in keep]; rng.shuffle(rest)
        shape = [shape[i] for i in sorted(set(keep + rest[:max(0, n_other - len(set(keep)))]))][:n_other]
    out, hold = [], 0
    for c in shape:
        a = acts[c]; mv = a["move"]
        out.append(dict(spk="S1", emotion=lad[pos]))
        out.append(dict(spk="S2", code=c, act=a["act"], emotion=a["agent_tone"]))
        if mv > 0: pos = min(len(lad) - 1, pos + mv); hold = 1   # holds for two caller turns
        elif mv < 0:
            if hold > 0: hold -= 1
            else: pos = max(0, pos + mv)
        elif hold > 0: hold -= 1
    out.append(dict(spk="S1", emotion=lad[pos]))
    return out[:max(2, turns)] if turns < len(out) else out

def main():
    # 1. cause banks for all domains in one pool (400 requests in flight across all servers); saved every 50 situations, resumable
    BANK = {}
    for dom in DOMS:
        bf = f"{OUT}/causes_{slug(dom)}.json"; BANK[dom] = json.load(open(bf)) if os.path.exists(bf) else {}
    todo = [(dom, r) for dom in DOMS for r in V[dom] if len(BANK[dom].get(r[0], [])) < 25]
    random.Random(0).shuffle(todo); print("situations to bank:", len(todo), flush=True)
    def save():
        for dom in DOMS: json.dump(BANK[dom], open(f"{OUT}/causes_{slug(dom)}.json", "w"), ensure_ascii=False, indent=0)
    with cf.ThreadPoolExecutor(400) as ex:
        fut = {ex.submit(bank_for, dom, r): (dom, r) for dom, r in todo}
        for k, f in enumerate(cf.as_completed(fut)):
            dom, r = fut[f]
            try: BANK[dom][r[0]] = f.result()
            except Exception as e: print("bank error", dom, r[0], e, flush=True)
            if k % 50 == 49: save(); print(f"banked {k + 1}/{len(todo)}", flush=True)
    save()
    # 2. scenario rows per domain
    for dom in DOMS:
        rows = V[dom]; B = BANK[dom]
        rng = random.Random(__import__('zlib').crc32(dom.encode())); acts_s = {a["code"]: a for a in EM["acts_service"]}; acts_p = {a["code"]: a for a in EM["acts_peer"]}
        used = collections.Counter(); seen = set(); out = open(f"{OUT}/{slug(dom)}.jsonl", "w"); n = 0
        rows = [r for r in rows if B.get(r[0])]
        while n < N:
            r = rows[n % len(rows)] if n < len(rows) * 2 else rng.choice(rows)
            peer = is_peer(dom, r, rng); acts = acts_p if peer else acts_s
            pats = EM["patterns_peer" if peer else "patterns_service"]; pat = rng.choices(pats, weights=[p["share"] for p in pats])[0]
            cs = B[r[0]]; cause = min(cs, key=lambda c: (used[(r[0], c)], rng.random()))
            turns = rng.choices([3, rng.randint(4, 8), rng.randint(9, 15), rng.randint(16, 20)], weights=[.12, .38, .38, .12])[0]
            pseed = rng.randrange(10 ** 9)
            key = (r[0], cause, pat["id"], turns // 4, pseed % 997)
            if key in seen: continue
            seen.add(key); used[(r[0], cause)] += 1
            who = r[3] if len(r) > 3 else ""; sides = [s.strip() for s in re.split(r"\s*[–—-]\s*|\s+to\s+|/", who, maxsplit=1)] if who else ["", ""]
            g = lambda s: "female" if re.search(FEM, s.lower()) else "male" if re.search(MAS, s.lower()) else ""
            start = r[1] if r[1].lower() in EM["start_ladder"] else ("curious" if peer else "worried")
            plan = plan_turns(pat, acts, start, turns, rng, peer)
            out.write(json.dumps(dict(n=n, domain=dom, situation=r[0], who=who, conv_type=r[4] if len(r) > 4 else "", peer=peer, cause=cause,
                      pattern=pat["id"], pattern_name=pat["name"], turns=len(plan), emotion_start=plan[0]["emotion"], emotion_end=[x for x in plan if x["spk"] == "S1"][-1]["emotion"],
                      caller_gender=g(sides[0]), other_gender=g(sides[-1]) if len(sides) > 1 else "", persona_seed=pseed, plan=plan), ensure_ascii=False) + "\n")
            n += 1
        out.close()
        print(dom, "situations", len(rows), "causes", sum(len(v) for v in B.values()), "scenarios", n, "distinct situation+cause", len(used), flush=True)

if __name__ == "__main__": main()
