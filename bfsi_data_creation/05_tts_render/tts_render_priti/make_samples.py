"""Voice samples for the team with reviewed voices only (21 Dec 2026).   python -I make_samples.py <out under BFSI/results> <dialogue.json> [...]
Voices: rated "good" in BFSI/sies_voice_reviews.csv, used for the role the review gives them, matching gender, no voice twice while others are left.
Left out although "good": sies_M851 (sounded sleepy to Priti on 21 Dec), notes of background noise (F1736, M710), tags read-out / slow (F964, F587).
Prepares <out>/input/<call>/<call>.json, voices.json and run.sh; run.sh starts dialogues_to_audio.py once per call on the running Drama 3 server."""
import csv, glob, json, os, random, shutil, sys
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.abspath(H + "/../.."); O = os.path.abspath(sys.argv[1]); rng = random.Random(21)
SKIP = {"sies_M851", "sies_M348"}   # M348: Priti, 21 Dec 2026, after hearing S08 26b7777fde87 (caller Suresh)
V = [r for r in csv.DictReader(open(B + "/sies_voice_reviews.csv", encoding="utf-8-sig")) if r["rating"] == "good" and not r["tags"] and "noise" not in r["notes"] and r["voice_id"] not in SKIP]
M = {r["file"]: r for f in glob.glob(B + "/results/flow_1k_2026-12-20/scripts1k_flow/metadata/*_meta.json") for r in json.load(open(f))["records"]}
used, out, pers = {}, {}, {}
NOT_AGENT = {"sies_F751", "sies_F7"}     # Priti, 22 Dec 2026: F751 too slow and dramatic for an agent; F7 "almost like she is sleeping", low amplitude. Both still fine as callers

def pick(gender, role, age, other=None):
    c = [v for v in V if v["gender"] == gender and v["best_for"] in (role, "either") and not (role == "agent" and v["voice_id"] in NOT_AGENT) and (not other or v["voice_id"] != other["voice_id"] and (not v["sound_alike_group"] or v["sound_alike_group"] != other["sound_alike_group"]))]
    rng.shuffle(c)
    v = min(c, key=lambda v: (used.get(v["voice_id"], 0), v["best_for"] != role, (v["perceived_age"] == "30-45") != (age >= 35)))
    used[v["voice_id"]] = used.get(v["voice_id"], 0) + 1
    return v
sh = ["#!/bin/bash", f"# made by make_samples.py; uses the Drama 3 server already running on node 9, GPU 3 (ask Priti first)", f"cd {H}"]
for p in sys.argv[2:]:
    p = os.path.abspath(p); k = "/".join(p.split("/")[-2:]); r = M[k]; n = k[:3] + "_" + k[4:-5]
    ag = "female" if r["agent_voice"].startswith("female") else "male"
    a = pick(ag, "agent", 30); c = pick(r["customer_gender"], "customer", int(r["customer_age"]), a)
    os.makedirs(f"{O}/input/{n}", exist_ok=True); shutil.copy(p, f"{O}/input/{n}/{n}.json")
    out[n] = {"agent": [r["agent_name"], ag, a["voice_id"], a["accent"]], "caller": [r["customer_name"], r["customer_gender"], r["customer_age"], c["voice_id"], c["accent"]]}
    pers[n] = {"S1": {"name": r["customer_name"], "gender": r["customer_gender"], "age": int(r["customer_age"])}, "S2": {"name": r["agent_name"], "gender": ag, "age": 34}}
    sh.append(f"OUT={O}/audio ./in_container.sh python3 dialogues_to_audio.py {O}/input/{n} {O}/audio --work {O}/audio/_work_{n} --personas {O}/personas.json --workers 16 --agent-voice {a['voice_id']} --customer-voice {c['voice_id']} --servers url:http://127.0.0.1:8023 --python python3 > {O}/logs_{n}.txt 2>&1 || echo {n} failed")
json.dump(out, open(O + "/voices.json", "w"), indent=1); json.dump(pers, open(O + "/personas.json", "w"), indent=1)
open(O + "/run.sh", "w").write("\n".join(sh) + "\n"); os.chmod(O + "/run.sh", 0o755)
print(len(V), "voices to choose from"); [print(k, v) for k, v in out.items()]
