"""Set the delivery emotion of every line with the whole conversation in view, so both speakers' energy matches.
Usage: python3 emo_llm.py <script.json> <out.json>  -> {"emo": [{"emotion": .., "level": low|medium|high}, ...]}"""
import sys, random, os, json, re, urllib.request
scr, out = sys.argv[1:3]; S = json.load(open(scr)); U = S["utterances"]
EMO = ["neutral", "warm", "happy", "excited", "amused", "laughing", "curious", "surprised", "thoughtful", "calm", "sad", "worried", "grateful", "relieved", "earnest"]
SYS = f"""You direct the voice acting of a two-person everyday conversation in Indian English. For every line give the emotion it should be SPOKEN with and its level.
Rules:
1. Real friends talk mostly at low to medium energy. Use "high" for at most 2 lines in the whole conversation, only at a genuine peak.
2. The two speakers must sound like they are in the same conversation: keep their energy close. If one is excited, the other is engaged or happy, not flat; if one is sad or tender, the other softens too. Never put one speaker at high while the other is at low on neighbouring lines.
3. The emotion must follow what the line actually says (saying goodbye or 'I will miss you' -> sad or warm; a plain question -> curious or neutral; a fact -> neutral). Do not use excited just because there is an exclamation mark.
4. Change emotion gradually across the conversation; do not jump on every line.
Emotions: {", ".join(EMO)}. Levels: low, medium, high.
Return ONLY JSON: {{"lines": [{{"i": index, "emotion": str, "level": str}}]}}"""
lines = [dict(i=i, speaker=u["sp"], text=re.sub(r"\[[^\]]*\]", "", u["text"]).strip()) for i, u in enumerate(U)]
b = json.dumps(dict(model="openai/gpt-oss-120b", messages=[{"role": "system", "content": SYS}, {"role": "user", "content": json.dumps(lines, ensure_ascii=False)}], reasoning_effort="medium", max_tokens=6000, temperature=0.2)).encode()
o = json.loads(re.search(r"\{.*\}", json.load(urllib.request.urlopen(urllib.request.Request(random.choice(os.environ.get("LLM_URLS", "http://localhost:8000/v1/chat/completions").split(",")), b, {"Content-Type": "application/json"}), timeout=900))["choices"][0]["message"]["content"], re.S).group(0))
got = {x["i"]: x for x in o["lines"]}
res = [dict(emotion=got.get(i, {}).get("emotion") if got.get(i, {}).get("emotion") in EMO else "neutral", level=got.get(i, {}).get("level") if got.get(i, {}).get("level") in ("low", "medium", "high") else "medium") for i in range(len(U))]
hi = [i for i, r in enumerate(res) if r["level"] == "high"]
for i in hi[2:]: res[i]["level"] = "medium"
json.dump(dict(emo=res), open(out, "w"), indent=1); print(scr.split("/")[-1], "high:", min(2, len(hi)), "changed from source:", sum(r["emotion"] != u["emo"] for r, u in zip(res, U)), "of", len(U))
