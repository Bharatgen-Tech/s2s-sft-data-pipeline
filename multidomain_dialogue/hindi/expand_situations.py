"""Expand the rubric's 11-12 situations per domain into ~80 fine-grained, distinct sub-situations (gpt-oss), grounded in real Indian
query/complaint mixes (CAUSE_HINT in gen_dom.py). Near-duplicates are dropped (word-set Jaccard >= 0.6). Writes situations_v2.json:
{domain: [[sub_situation, emotion_start, emotion_end, parent_situation], ...]}.
Usage: python expand_situations.py URLS_FILE [domains...]"""
import json, sys, re, random, urllib.request, concurrent.futures as cf
HERE = "/nvme/dhruv.patil_text_data/multidomain_night/code"
U = [u for u in open(sys.argv[1]).read().replace("\n", ",").split(",") if u.strip()]
SIT = json.load(open(f"{HERE}/situations.json")); src = open(f"{HERE}/gen_dom.py").read()
HINT = eval(src[src.index("CAUSE_HINT = ") + 13:src.index("}", src.index("CAUSE_HINT = ")) + 1])
DOMS = sys.argv[2:] or [d for d in SIT if d not in ("BFSI", "QnA education")]
P = """You design the scenario list for a large synthetic dataset of realistic Indian two-person conversations in ONE domain.
Given the domain's starter situations (each with an emotion arc) and the real-world mix of topics, write {n} DISTINCT, fine-grained sub-situations that
together cover what really happens in India, in realistic proportion (common ones get more entries, but include rare and tail cases too).
Each must be a different concrete situation, not a rewording: different problem, product/service, life stage, place (city/town/village), channel or stakeholder.
Spread across all starter situations and beyond them. No brand names, no specific fees, laws or numbers.
Return ONLY JSON: {{"items": [{{"sub": "short concrete situation, 6-14 words", "parent": "the closest starter situation", "emotion_start": "one word", "emotion_end": "one word"}}]}}"""
def ask(dom, n, avoid):
    msg = dict(domain=dom, real_mix=HINT.get(dom, ""), starters=[s[0] + " (" + " -> ".join(s[1:]) + ")" for s in SIT[dom]], already_have=avoid[-120:])
    b = json.dumps(dict(model="openai/gpt-oss-120b", messages=[{"role": "system", "content": P.format(n=n)}, {"role": "user", "content": json.dumps(msg, ensure_ascii=False)}],
                        reasoning_effort="medium", max_tokens=16000, temperature=0.9)).encode()
    for _ in range(3):
        try:
            t = json.load(urllib.request.urlopen(urllib.request.Request(random.choice(U), b, {"Content-Type": "application/json"}), timeout=900))["choices"][0]["message"]["content"]
            return json.loads(re.search(r"\{.*\}", t, re.S).group(0))["items"]
        except Exception: pass
    return []
ws = lambda t: set(re.findall(r"[a-z]+", t.lower())) - {"a", "an", "the", "of", "for", "to", "in", "on", "and", "with", "after", "at", "by", "is", "their", "his", "her"}
def build(dom):
    out = [[s[0], s[1], s[-1], s[0]] for s in SIT[dom]]
    for _ in range(4):
        if len(out) >= 80: break
        for it in ask(dom, 40, [o[0] for o in out]):
            sub = str(it.get("sub", "")).strip()
            if not sub or any(len(ws(sub) & ws(o[0])) / max(1, len(ws(sub) | ws(o[0]))) >= 0.6 for o in out): continue
            out.append([sub, str(it.get("emotion_start", "Neutral")).title(), str(it.get("emotion_end", "Neutral")).title(), str(it.get("parent", ""))])
    return dom, out
V = json.load(open(f"{HERE}/situations_v2.json")) if __import__("os").path.exists(f"{HERE}/situations_v2.json") else {}
with cf.ThreadPoolExecutor(12) as ex:
    for dom, out in ex.map(build, DOMS): V[dom] = out; print(dom, len(out), flush=True)
for d in SIT:
    V.setdefault(d, [[s[0], s[1], s[-1], s[0]] for s in SIT[d]])
json.dump(V, open(f"{HERE}/situations_v2.json", "w"), indent=1, ensure_ascii=False)
