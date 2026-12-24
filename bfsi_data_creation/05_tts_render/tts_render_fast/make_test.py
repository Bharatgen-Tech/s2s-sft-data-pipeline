"""The 200 test backchannels: every caller "Haan" of the dialogues so far, 5 takes each, then other backchannels drawn at random (seed 7).
One input file per caller, holding only their backchannels; voices are picked as in a normal run.   python -I make_test.py <out>"""
import collections, glob, json, os, random, re, sys
B = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../.."); O = os.path.abspath(sys.argv[1]); R = B + "/results/"
items, pers, meta = [], {}, {}
for s, d in (("flow_test_2026-12-20/scripts50_flow", "flow_test_2026-12-20/dialogues50_flow"), ("flow_1k_2026-12-20/scripts1k_flow", "flow_1k_2026-12-20/dialogues1k_flow")):
    M = {r["file"]: r for f in glob.glob(R + s + "/metadata/*_meta.json") for r in json.load(open(f))["records"]}
    for f in sorted(glob.glob(R + d + "/S*/*.json")):
        k = "/".join(f.split("/")[-2:]); r = M[k]; n = k[4:-5]
        pers[n] = {"S1": {"name": r["customer_name"], "gender": r["customer_gender"], "age": int(re.search(r"\d+", str(r["customer_age"]))[0])}, "S2": {"name": r["agent_name"], "gender": "female" if r["agent_voice"].startswith("female") else "male", "age": 34}}
        items += [(n, u) for u in json.load(open(f))["utterances"] if u["kind"] == "backchannel" and u["speaker"] == "S1"]
word = lambda u: re.sub(r"\[.*?\]", "", u["text"]).strip(" .,").lower()
H = [x for x in items if word(x[1]) == "haan"]; rest = [x for x in items if word(x[1]) != "haan"]
H = H[:20]; P = H * 5; random.Random(7).shuffle(rest); P += rest[:200 - len(P)]
g = collections.defaultdict(list); [g[n].append(u) for n, u in P]
os.makedirs(O + "/input", exist_ok=True)
for n, us in g.items(): json.dump({"utterances": us}, open(f"{O}/input/{n}.json", "w"), indent=1)
json.dump({n: pers[n] for n in g}, open(O + "/personas.json", "w"), indent=1)
print(len(P), "backchannels,", len(H), "different haans x5,", len(g), "callers;", collections.Counter(word(u) for _, u in P).most_common())
