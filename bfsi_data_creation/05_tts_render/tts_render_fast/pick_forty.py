"""40 passed calls for measuring pitch and speed: each has a neutral caller line; chosen one by one for the emotion with the fewest lines so far.   python -I pick_forty.py <out>"""
import collections, glob, json, os, re, shutil, sys
B = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../.."); O = os.path.abspath(sys.argv[1]); R = B + "/results/flow_1k_2026-12-20/"
M = {r["file"]: r for f in glob.glob(R + "scripts1k_flow/metadata/*_meta.json") for r in json.load(open(f))["records"]}
done = {os.path.basename(p) for p in glob.glob(B + "/results/tts_emotion_check_2026-12-20/input/*.json")}; C = {}
for f in sorted(glob.glob(R + "dialogues1k_flow/S*/*.json")):
    if os.path.basename(f) in done: continue
    c = collections.Counter(u["emotion"] for u in json.load(open(f))["utterances"] if u["kind"] in ("turn", "continuation") and u["speaker"] == "S1" and len(re.sub(r"\[.*?\]", "", u["text"]).split()) >= 4)
    if c["neutral"]: C["/".join(f.split("/")[-2:])] = (f, c)
E = ["angry", "frustrated", "disappointed", "confused", "anxious", "worried", "curious", "happy", "satisfied", "relieved"]; tot, sc, pick = collections.Counter(), collections.Counter(), []
while len(pick) < 40:
    k = max((k for k in C if k not in pick), key=lambda k: (sum(min(C[k][1][e], 4) / (1 + tot[e]) ** 1.5 for e in E) / (1 + .1 * sc[k[:3]]), k)); pick.append(k); tot.update(C[k][1]); sc[k[:3]] += 1
os.makedirs(O + "/input", exist_ok=True); pers = {}
for k in pick:
    r = M[k]; n = k[4:-5]; shutil.copyfile(C[k][0], f"{O}/input/{n}.json")
    pers[n] = {"S1": {"name": r["customer_name"], "gender": r["customer_gender"], "age": int(re.search(r"\d+", str(r["customer_age"]))[0])}, "S2": {"name": r["agent_name"], "gender": "female" if r["agent_voice"].startswith("female") else "male", "age": 34}}
json.dump(pers, open(O + "/personas.json", "w"), indent=1); print(len(C), "calls to choose from;", dict(tot), dict(sc))
