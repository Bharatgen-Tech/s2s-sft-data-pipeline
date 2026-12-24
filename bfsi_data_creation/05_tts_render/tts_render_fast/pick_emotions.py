"""One passed call each for angry, frustrated, disappointed and confused (the call with most lines of it, different scenarios).  python -I pick_emotions.py <out>"""
import collections, glob, json, os, re, shutil, sys
B = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../.."); O = os.path.abspath(sys.argv[1]); R = B + "/results/flow_1k_2026-12-20/"
M = {r["file"]: r for f in glob.glob(R + "scripts1k_flow/metadata/*_meta.json") for r in json.load(open(f))["records"]}
C = {}
for f in sorted(glob.glob(R + "dialogues1k_flow/S*/*.json")):
    C["/".join(f.split("/")[-2:])] = (f, collections.Counter(u["emotion"] for u in json.load(open(f))["utterances"] if u["kind"] != "backchannel" and u["speaker"] == "S1"))
os.makedirs(O + "/input", exist_ok=True); pers, used = {}, set()
for e in ("angry", "frustrated", "disappointed", "confused"):
    k = max((k for k in C if k[:3] not in used), key=lambda k: (C[k][1][e], len(C[k][1]), k)); used.add(k[:3]); f, c = C[k]; r = M[k]; n = k[4:-5]
    shutil.copyfile(f, f"{O}/input/{n}.json"); pers[n] = {"S1": {"name": r["customer_name"], "gender": r["customer_gender"], "age": int(re.search(r"\d+", str(r["customer_age"]))[0])}, "S2": {"name": r["agent_name"], "gender": "female" if r["agent_voice"].startswith("female") else "male", "age": 34}}
    print(e, k, r["plan"], dict(c))
json.dump(pers, open(O + "/personas.json", "w"), indent=1)
