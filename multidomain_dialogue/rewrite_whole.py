"""Whole-dialogue rewrite (27 Dec): a model rewrites the full conversation at once from card + plan + draft + judge issues, keeping turn count,
speakers and per-turn emotions; then judge.py re-judges. Usage: python rewrite_whole.py MODEL(gptoss|judge) N"""
import json, glob, sys, re, random, urllib.request, os, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judge as J
H = "/nvme/dhruv.patil_text_data/multidomain_night"
RW = """You rewrite ONE Indian conversation so it sounds like a real recording of these two people, fixing every listed problem.
Keep: the same turns (you may add at most 2 short closing turns at the end so it ends naturally), the same speaker for each turn, each turn's emotion (show it in the words), the situation and the cause
(adapted to these people), any digits/IDs already in the draft. Change anything else: wording, what is asked, what is known when.
Rules: Indian English as these people really speak it (age, education, region, relationship); short spoken turns, fragments, small
disfluencies where natural; nobody knows what they could not know yet; no repeats; a friend or relative is not an expert or agent;
service agents sound like real Indian call-centre staff, not robots; no stock empathy; no cute metaphors; facts must be true for India;
a call ends naturally. Return ONLY JSON {"turns": [{"spk": "S1"|"S2", "text": str}]} with the same turns (plus at most 2 closing turns)."""
def chat(url, model, msgs, think=False):
    extra = dict(reasoning_effort="medium") if "gpt-oss" in model else dict(chat_template_kwargs={"enable_thinking": think})
    b = json.dumps(dict(model=model, messages=msgs, temperature=0.7, max_tokens=12000, **extra)).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(url, b, {"Content-Type": "application/json"}), timeout=900))["choices"][0]["message"]["content"]
def run(d, which):
    c = d["card"]; draft = J.render(d); iss = (c.get("judge") or {}).get("issues") or []
    probs = "\n".join(f"- turn {i.get('turn')}: {i.get('issue')} -> {i.get('fix')}" for i in iss) or "- (none listed; make it natural)"
    msgs = [{"role": "system", "content": RW}, {"role": "user", "content": f"{draft}\n\nRelationship: {c.get('relationship', '')}\nMedium: {c.get('medium', 'phone')}\n\nPROBLEMS:\n{probs}"}]
    if which == "gptoss": U = [u.strip() for u in open(f"{H}/urls.txt").read().split(",") if u.strip()]; t = chat(random.choice(U), "openai/gpt-oss-120b", msgs)
    else: t = chat(open(f"{H}/judge_urls.txt").read().strip(), "judge", msgs)
    T = json.loads(re.search(r"\{.*\}", t, re.S).group(0))["turns"]
    n0 = len(d["utterances"])
    if not (n0 <= len(T) <= n0 + 2): return None
    d2 = json.loads(json.dumps(d))
    for u, x in zip(d2["utterances"], T): u["text"] = x["text"]
    for x in T[n0:]:
        last = [u for u in d2["utterances"] if u["spk"] == x.get("spk")] or d2["utterances"]
        d2["utterances"].append(dict(spk=x.get("spk", "S1"), speaker=last[-1]["speaker"], text=x["text"], emotion=last[-1].get("emotion", "neutral"), interrupts=False, added="closing"))
    return d2, J.judge(d2, "@" + f"{H}/judge_urls.txt")
def run2(d, which, rounds=2):
    r = None
    for k in range(rounds):
        r = run(d, which) or r
        if not r or r[1]["verdict"] == "pass": break
        d = json.loads(json.dumps(r[0])); d["card"]["judge"] = r[1]; d["utterances"] = d["utterances"][:len(d["utterances"])]
    return r
if __name__ == "__main__":
    which, N = sys.argv[1], int(sys.argv[2])
    D = [json.load(open(f)) for f in sorted(glob.glob(f"{H}/test_v11/*/*.json"))]; D = [d for d in D if d["card"].get("judge")][:N]
    with cf.ThreadPoolExecutor(32) as ex: R = list(ex.map(lambda d: run2(d, which), D))
    ok = [r for r in R if r]; print(which, "rewritten", len(ok), "/", len(D), collections.Counter(r[1]["verdict"] for r in ok))
    print(collections.Counter(i.get("rule") for r in ok for i in r[1]["issues"] if str(i.get("severity")).lower() == "major").most_common(6))
    json.dump([dict(d=r[0], j=r[1]) for r in ok], open(f"{H}/audit/rewrite_{which}.json", "w"), ensure_ascii=False)
