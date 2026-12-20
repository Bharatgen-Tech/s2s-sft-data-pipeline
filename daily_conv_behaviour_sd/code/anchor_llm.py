"""For each chosen backchannel, find the words of the line it reacts to, so it can be placed right after them.
Usage: python3 anchor_llm.py <script.json> <bc_new.json>   (adds "after" to each backchannel in bc_new.json)"""
import sys, random, os, json, re, urllib.request
scr, bcf = sys.argv[1:3]; S = json.load(open(scr)); B = json.load(open(bcf))
clean = lambda t: re.sub(r"\[[^\]]*\]", "", t).strip()
items = [dict(i=i, line=clean(u["text"]), backchannels=[b["text"] for b in B["bc"][i]]) for i, u in enumerate(S["utterances"]) if B["bc"][i]]
SYS = """A listener says short backchannels while the other person talks. For each backchannel, give the exact words of the line (copied verbatim, 2-5 words) right after which the listener would say it: the point it reacts to.
- The backchannel must make sense right after those words (Nice! after the good news, Aww after the sad part, Mm after a complete thought).
- Pick the end of a sentence or clause, never the very last words of the line, and never the middle of a phrase.
- You may reorder the backchannels of a line to fit their points, and drop one (after: null) if there is no point in the line where it makes sense. Two backchannels need different points.
Return ONLY JSON: {"lines": [{"i": index, "pairs": [{"text": backchannel, "after": "words" or null}]}]}"""
b = json.dumps(dict(model="openai/gpt-oss-120b", messages=[{"role": "system", "content": SYS}, {"role": "user", "content": json.dumps(items, ensure_ascii=False)}], reasoning_effort="medium", max_tokens=5000, temperature=0.2)).encode()
o = json.loads(re.search(r"\{.*\}", json.load(urllib.request.urlopen(urllib.request.Request(random.choice(os.environ.get("LLM_URLS", "http://localhost:8000/v1/chat/completions").split(",")), b, {"Content-Type": "application/json"}), timeout=900))["choices"][0]["message"]["content"], re.S).group(0))
ok = drop = 0
for x in o["lines"]:
    i = x["i"]; line = clean(S["utterances"][i]["text"]).lower(); tone = {b["text"]: b["tone"] for b in B["bc"][i]}; keep = []
    for p in x.get("pairs", []):
        a = p.get("after")
        if p.get("text") in tone and a and a.lower() in line and not line.rstrip(" .!?").endswith(a.lower().rstrip(" .!?")) and all(k["after"] != a for k in keep):
            keep.append(dict(text=p["text"], tone=tone[p["text"]], after=a)); ok += 1
        else: drop += 1
    keep.sort(key=lambda k: line.index(k["after"].lower())); B["bc"][i] = keep
json.dump(B, open(bcf, "w"), indent=1, ensure_ascii=False); print(scr.split("/")[-1], "anchored", ok, "dropped", drop)
