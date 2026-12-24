"""Adds 12 angry and 6 happy calls to the 40 (pick_forty.py), in a second input folder.   python -I pick_extra.py <out>"""
import collections, glob, json, os, re, shutil, sys
B = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../.."); O = os.path.abspath(sys.argv[1]); R = B + "/results/flow_1k_2026-12-20/"
M = {r["file"]: r for f in glob.glob(R + "scripts1k_flow/metadata/*_meta.json") for r in json.load(open(f))["records"]}
done = {os.path.basename(p) for p in glob.glob(O + "/input/*.json") + glob.glob(B + "/results/tts_emotion_check_2026-12-20/input/*.json")}; C = {}
for f in sorted(glob.glob(R + "dialogues1k_flow/S*/*.json")):
    if os.path.basename(f) in done: continue
    C["/".join(f.split("/")[-2:])] = (f, collections.Counter(u["emotion"] for u in json.load(open(f))["utterances"] if u["kind"] in ("turn", "continuation") and u["speaker"] == "S1" and len(re.sub(r"\[.*?\]", "", u["text"]).split()) >= 4))
pick = []
for e, n in (("angry", 12), ("happy", 6)):
    c = sorted((k for k in C if C[k][1][e] and k not in pick), key=lambda k: (-C[k][1][e], -(C[k][1]["neutral"] > 0), k[4:])); print(e, "calls available", len(c)); pick += c[:n]
os.makedirs(O + "/input_extra", exist_ok=True); pers = {}
for k in pick:
    r = M[k]; n = k[4:-5]; shutil.copyfile(C[k][0], f"{O}/input_extra/{n}.json")
    pers[n] = {"S1": {"name": r["customer_name"], "gender": r["customer_gender"], "age": int(re.search(r"\d+", str(r["customer_age"]))[0])}, "S2": {"name": r["agent_name"], "gender": "female" if r["agent_voice"].startswith("female") else "male", "age": 34}}
json.dump(pers, open(O + "/personas_extra.json", "w"), indent=1); print(len(pick), sum((C[k][1] for k in pick), collections.Counter()))
