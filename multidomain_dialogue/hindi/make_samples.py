"""Pick sample conversations from the new generator (situations_v2) for the listening page: per domain, gpt-oss scores passing
candidates for naturalness/variety and the best K across different conversation types are kept. Writes samples.json."""
import json, glob, os, sys, re, random, urllib.request, collections, concurrent.futures as cf
H = "/nvme/dhruv.patil_text_data/multidomain_night"; K = int(sys.argv[2]) if len(sys.argv) > 2 else 4
S0 = json.load(open(f"{H}/code/situations.json")); U = [u for u in open(f"{H}/urls.txt").read().split(",") if u.strip()]
C = collections.defaultdict(list)
for f in glob.glob(f"{H}/out/*/*.json"):
    try: d = json.load(open(f))
    except Exception: continue
    c = d.get("card", {}); dom = c.get("domain")
    if d.get("status") != "pass" or dom in ("BFSI", "QnA education") or not dom: continue
    if c["situation"] in {x[0] for x in S0.get(dom, [])} or "cause" not in c: continue
    if os.path.getmtime(f) < 1798342620: continue   # 27 Dec 09:07 IST: new generator only
    C[dom].append(d)
print({d: len(v) for d, v in C.items()}, flush=True)
P = "Rate this Indian-English two-person conversation 1-10 for how natural, specific and alive it sounds when spoken (real people, concrete details, emotion that fits, no stock phrases, no robotic agent). Return JSON {\"score\": n}."
def score(d):
    t = "\n".join(f"{u['speaker']}: {u['text']}" for u in d["utterances"])
    b = json.dumps(dict(model="openai/gpt-oss-120b", messages=[{"role": "system", "content": P}, {"role": "user", "content": t}], reasoning_effort="low", max_tokens=1500)).encode()
    try:
        o = json.load(urllib.request.urlopen(urllib.request.Request(random.choice(U).strip(), b, {"Content-Type": "application/json"}), timeout=300))["choices"][0]["message"]["content"]
        return float(re.search(r"\d+(\.\d+)?", o).group(0))
    except Exception: return 0
out = {}
with cf.ThreadPoolExecutor(32) as ex:
    for dom, L in C.items():
        L = random.Random(0).sample(L, min(24, len(L))); sc = list(ex.map(score, L))
        L = [d for _, d in sorted(zip(sc, L), key=lambda x: -x[0])]; keep, seen = [], collections.Counter()
        for d in L:   # spread across interaction types
            it = d["card"]["interaction_type"]
            if seen[it] < 2 and len(keep) < K: keep.append(d); seen[it] += 1
        for d in L:
            if len(keep) < K and d not in keep: keep.append(d)
        out[dom] = []
        for d in keep:
            c = d["card"]; nm = {c["caller"]["name"]: "c", c["agent"]["name"]: "a"}; lines = []
            for u in d["utterances"]:
                r = "c" if u["spk"] == "S1" else "a"
                bc = ", ".join(b.get("text", b) if isinstance(b, dict) else str(b) for b in (u.get("backchannels") or []))
                lines.append(dict(n=u["speaker"], r=r, e=u.get("emotion", ""), t=u["text"], cut=bool(u.get("interrupts")), bc=bc, hold="pause while checking" if u.get("hold") == "agent" else ""))
            sit = re.sub(r"\s*\([^()]*;[^()]*\)\s*$", "", c["situation"])
            m = re.search(r"\(([^()]*);([^()]*)\)\s*$", c["situation"])
            out[dom].append(dict(id=d["id"], sit=sit, who=(m.group(1).strip() if m else f"{c['caller']['name']} and {c['agent']['name']} ({c['agent']['role']})"),
                                 type=(m.group(2).strip() if m else c["interaction_type"]), emo=c["emotion_arc"], min=round(d.get("est_seconds", 0) / 60, 1), cause=c["cause"], lines=lines))
        print(dom, [round(s, 1) for s in sorted(sc, reverse=True)[:K]], flush=True)
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False)
