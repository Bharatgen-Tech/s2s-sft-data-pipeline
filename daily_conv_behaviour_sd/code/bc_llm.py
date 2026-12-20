"""Choose backchannels in context with gpt-oss, then filter them with rules.
Usage: python3 bc_llm.py <script.json> <code_switch> <out.json> [--url URL]
out: {"bc": [[{"text": .., "tone": ..}, ...] per utterance], "dropped": [...]}"""
import sys, random, json, re, urllib.request, collections
scr, cs, out = sys.argv[1:4]; URL = sys.argv[sys.argv.index("--url") + 1] if "--url" in sys.argv else "http://localhost:8000/v1/chat/completions"
S = json.load(open(scr)); U = S["utterances"]; names = list(S["speakers"])
TONES = ["neutral", "warm", "sad", "sympathetic", "happy", "amused", "laughing", "surprised", "curious", "impressed"]
INDIAN = "Haan., Haan haan., Achha., Achha?, Arre., Arre wah!, Sach mein?, Bas?, Ji."
SYS = f"""You add listener backchannels to a two-person spoken conversation in Indian English. A backchannel is a very short sound or phrase the LISTENER says while the other person keeps talking (Mm, Haan, Right, Oh no, Aww, Haha). It must react to what has just been said at that point in the line.
For each line you get the number of slots the original had. Fill each slot or leave it out (null). Rules:
1. Most backchannels are neutral listening sounds: Mm., Hmm., Mhm., Right., Yeah., Okay. Use reactions only when the content calls for it.
2. Feelings: someone says they will miss you, are sad, hurt, worried or scared -> a soft sympathetic or sad one (Aww., Aww, me too., Oh no., I know.). Someone is happy about you or the two of you -> warm (Aww., Me too!, Haha.). Bad news only gets Oh no.
3. Praise (Wow!, Nice!, Superb!, Too good!, Arre wah!) only for genuinely good or impressive news, at most 2 in the whole conversation.
4. A line that asks the listener a question: no backchannel, or at most one quiet Mm. while the question is being set up. Never Really?/Is it?/Oh, really? there.
5. Surprise (Oh, really?, Is it?, Really?) only after something surprising or new.
6. At most 2 backchannels on any line, and never the same text twice on one line. Vary them across the conversation.
7. Code-switch for this conversation: "{cs}". {"Use only English backchannels." if cs == "Pure English" else "You may use Indian ones (" + INDIAN + ") for at most a third of them."}
8. Give each a tone from: {", ".join(TONES)}. The tone is how it is said (an Aww. after 'I will miss you' is sad).
Return ONLY JSON: {{"lines": [{{"i": line index, "backchannels": [{{"text": str, "tone": str}} or null, ...one entry per slot]}}]}}"""

def chat(msgs):
    b = json.dumps(dict(model="openai/gpt-oss-120b", messages=msgs, reasoning_effort="medium", max_tokens=6000, temperature=0.3)).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(random.choice(URL.split(",")), b, {"Content-Type": "application/json"}), timeout=900))["choices"][0]["message"]["content"]
clean = lambda t: re.sub(r"\[[^\]]*\]", "", t).strip()
lines = [dict(i=i, speaker=u["sp"], listener=[n for n in names if n != u["sp"]][0], emotion=u["emo"], text=clean(u["text"]), slots=len(u["bc"])) for i, u in enumerate(U)]
o = json.loads(re.search(r"\{.*\}", chat([{"role": "system", "content": SYS}, {"role": "user", "content": json.dumps(lines, ensure_ascii=False)}]), re.S).group(0))
got = {x["i"]: [b for b in x.get("backchannels", []) if b and b.get("text")] for x in o["lines"]}
QUIET = {"mm.", "hmm.", "mhm.", "haan.", "mm"}; PRAISE = {"wow!", "nice!", "superb!", "too good!", "arre wah!", "wow.", "oh, nice.", "very nice."}
HINDI = {"haan", "achha", "arre", "wah", "sach", "mein", "bas", "ji"}
res = []; dropped = []; count = collections.Counter(); praise = 0
for i, u in enumerate(U):
    keep = []; host = clean(u["text"])
    for b in got.get(i, [])[:max(1, len(u["bc"]))][:2]:
        t = b["text"].strip(); tl = t.lower(); why = None
        if len(t.split()) > 4: why = "too long"
        elif host.rstrip().endswith("?") and (tl not in QUIET or keep): why = "on a question to the listener"
        elif any(x["text"].lower() == tl for x in keep): why = "repeat on the line"
        elif count[tl] >= 2 and tl not in QUIET: why = "used twice already"
        elif count[tl] >= 4: why = "used four times already"
        elif tl in PRAISE and praise >= 2: why = "praise limit"
        elif cs == "Pure English" and set(re.findall(r"[a-z]+", tl)) & HINDI: why = "Indian word in Pure English"
        if why: dropped.append(dict(i=i, text=t, why=why)); continue
        keep.append(dict(text=t, tone=b.get("tone", "neutral") if b.get("tone") in TONES else "neutral")); count[tl] += 1; praise += tl in PRAISE
    res.append(keep)
json.dump(dict(bc=res, dropped=dropped), open(out, "w"), indent=1, ensure_ascii=False)
print(scr.split("/")[-1], "backchannels", sum(map(len, res)), "of", sum(len(u["bc"]) for u in U), "slots | dropped by rules", len(dropped))
