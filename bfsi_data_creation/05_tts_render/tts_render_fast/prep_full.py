"""Prepare the full BFSI v3 render (24 Dec 2026): every passed call of every part, with voices from the user's final list.

    python3 -I prep_full.py <dialogues dir> <scripts dir> <voices tsv> <out dir> [part]

With [part] only that part is prepared (jobs_<part>.tsv, voices_<part>.json), so the parts can run in parallel; voice use is
then balanced within each part. Join them afterwards: cat jobs_*.tsv in part order > jobs.tsv.

<dialogues dir>/<part>/S0x/<id>.json are the passed calls (review and failed calls are not rendered).
<scripts dir>/<part>/metadata/*_meta.json give each call's agent voice gender, customer name, gender and age.
<voices tsv>: voice_id, best_for (agent / customer / either), perceived_age. Gender and age band come from
insurance_gen/voice_registry.jsonl. Voice rules (as Priti's make_samples.py, on the user's list):
  - the voice's gender matches the speaker; agent voices only for agents, customer voices only for customers, either for both;
  - the customer never gets the agent's voice, nor one from the same sound-alike group (sies_voice_reviews.csv);
  - the least-used voice first (counted over all parts), then the exact role over "either", then a matching age band.
Writes <out>/jobs.tsv (part, call, agent voice, customer voice), <out>/input/<part>/<call>/<call>.json,
<out>/personas/<part>/<call>.json and <out>/voices.json.
"""
import csv, glob, json, os, random, shutil, sys
from collections import Counter

dlg, scripts, vtsv, out = sys.argv[1:5]; only = sys.argv[5] if len(sys.argv) > 5 else None
G = "/fsx/speech_data/team_folders/dhruv.patil/insurance_gen"
B = "/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release/BFSI"
reg = {x["voice_id"]: x for x in (json.loads(l) for l in open(G + "/voice_registry.jsonl"))}
alike = {r["voice_id"]: r["sound_alike_group"] for r in csv.DictReader(open(B + "/sies_voice_reviews.csv", encoding="utf-8-sig")) if r["sound_alike_group"]}
V = []
for r in csv.DictReader(open(vtsv), delimiter="\t"):
    v = reg[r["voice_id"]]
    age = r["perceived_age"] or (v["age_group"] if v["age_group"] != "unknown" else "")
    V.append(dict(voice_id=r["voice_id"], gender=v["gender"], best_for=r["best_for"], age=age, group=alike.get(r["voice_id"], "")))
rng = random.Random(24)
used = Counter()


def pick(gender, role, age, other=None):
    c = [v for v in V if v["gender"] == gender and v["best_for"] in (role, "either")
         and not (other and (v["voice_id"] == other["voice_id"] or (v["group"] and v["group"] == other["group"])))]
    rng.shuffle(c)
    old = age >= 35
    v = min(c, key=lambda v: (used[v["voice_id"]], v["best_for"] != role, bool(v["age"]) and (v["age"] != "18-30") != old))
    used[v["voice_id"]] += 1
    return v


parts = sorted((p for p in os.listdir(dlg) if p.endswith("k") and p[:-1].isdigit()), key=lambda p: int(p[:-1]))
if only: parts = [only]; rng.seed(f"24-{only}")
jobs, voices, n_part = [], {}, {}
for part in parts:
    M = {r["file"]: r for f in glob.glob(f"{scripts}/{part}/metadata/*_meta.json") for r in json.load(open(f))["records"]}
    calls = sorted(f"{s}/{x}" for s in os.listdir(f"{dlg}/{part}") if s.startswith("S") and os.path.isdir(f"{dlg}/{part}/{s}")
                   for x in os.listdir(f"{dlg}/{part}/{s}") if x.endswith(".json"))
    rng.shuffle(calls)                       # so voices are not tied to the scenario order
    os.makedirs(f"{out}/personas/{part}", exist_ok=True)
    for f in calls:
        r = M[f]; name = f[:3] + "_" + f[4:-5]
        ag = "female" if r["agent_voice"].startswith("female") else "male"
        a = pick(ag, "agent", 30); c = pick(r["customer_gender"], "customer", int(r["customer_age"]), a)
        os.makedirs(f"{out}/input/{part}/{name}", exist_ok=True)
        shutil.copy(f"{dlg}/{part}/{f}", f"{out}/input/{part}/{name}/{name}.json")
        json.dump({name: {"S1": {"name": r["customer_name"], "gender": r["customer_gender"], "age": int(r["customer_age"])},
                          "S2": {"name": r["agent_name"], "gender": ag, "age": 34}}}, open(f"{out}/personas/{part}/{name}.json", "w"))
        voices[name] = {"part": part, "agent": [r["agent_name"], ag, a["voice_id"]], "caller": [r["customer_name"], r["customer_gender"], r["customer_age"], c["voice_id"]]}
        jobs.append("\t".join([part, name, a["voice_id"], c["voice_id"]]))
    n_part[part] = len(calls)
    print(part, len(calls), "calls", flush=True)
sfx = f"_{only}" if only else ""
json.dump(voices, open(f"{out}/voices{sfx}.json", "w"))
open(f"{out}/jobs{sfx}.tsv", "w").write("\n".join(jobs) + "\n")
print(len(jobs), "calls;", len(used), "of", len(V), "voices used; least/most used:", min(used.values()), max(used.values()))
for v in V:
    print(f"  {v['voice_id']:24s} {v['gender']:6s} {v['best_for']:8s} {used[v['voice_id']]}")
