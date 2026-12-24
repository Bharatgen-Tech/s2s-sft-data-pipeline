"""Prepare a render test from finished BFSI v3 dialogues (24 Dec 2026).

    python3 -I prep_render_test.py <dialogues part dir> <scripts part dir> <out dir> <n calls> <servers comma list>

Picks n passed calls spread over the scenarios, picks voices with the rules of Priti's make_samples.py (voices rated
"good" in sies_voice_reviews.csv, matching gender and role, F751/F7 not as agents, M851/M348 skipped, no voice twice while
others are left), and writes <out>/input/<call>/<call>.json, personas.json, voices.json and jobs.tsv
(call, agent voice, customer voice, server url), so both render versions use the same voices.
"""
import csv, glob, json, os, random, shutil, sys

dlg, scripts, out, n, servers = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5].split(",")
B = "/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release/BFSI"
rng = random.Random(24)
SKIP = {"sies_M851", "sies_M348"}
NOT_AGENT = {"sies_F751", "sies_F7"}
V = [r for r in csv.DictReader(open(B + "/sies_voice_reviews.csv", encoding="utf-8-sig"))
     if r["rating"] == "good" and not r["tags"] and "noise" not in r["notes"] and r["voice_id"] not in SKIP]
M = {r["file"]: r for f in glob.glob(scripts + "/metadata/*_meta.json") for r in json.load(open(f))["records"]}
used = {}


def pick(gender, role, age, other=None):
    c = [v for v in V if v["gender"] == gender and v["best_for"] in (role, "either")
         and not (role == "agent" and v["voice_id"] in NOT_AGENT)
         and (not other or v["voice_id"] != other["voice_id"] and (not v["sound_alike_group"] or v["sound_alike_group"] != other["sound_alike_group"]))]
    rng.shuffle(c)
    v = min(c, key=lambda v: (used.get(v["voice_id"], 0), v["best_for"] != role, (v["perceived_age"] == "30-45") != (age >= 35)))
    used[v["voice_id"]] = used.get(v["voice_id"], 0) + 1
    return v


sids = sorted(d for d in os.listdir(dlg) if d.startswith("S") and os.path.isdir(os.path.join(dlg, d)))
per = {s: sorted(os.listdir(os.path.join(dlg, s))) for s in sids}
for s in sids:
    rng.shuffle(per[s])
chosen, i = [], 0
while len(chosen) < n:                       # round-robin over scenarios
    s = sids[i % len(sids)]; i += 1
    if per[s]:
        chosen.append(f"{s}/{per[s].pop()}")
voices, pers, jobs = {}, {}, []
for k, f in enumerate(chosen):
    r = M[f]; name = f[:3] + "_" + f[4:-5]
    ag = "female" if r["agent_voice"].startswith("female") else "male"
    a = pick(ag, "agent", 30); c = pick(r["customer_gender"], "customer", int(r["customer_age"]), a)
    os.makedirs(f"{out}/input/{name}", exist_ok=True)
    shutil.copy(os.path.join(dlg, f), f"{out}/input/{name}/{name}.json")
    voices[name] = {"agent": [r["agent_name"], ag, a["voice_id"]], "caller": [r["customer_name"], r["customer_gender"], r["customer_age"], c["voice_id"]]}
    pers[name] = {"S1": {"name": r["customer_name"], "gender": r["customer_gender"], "age": int(r["customer_age"])},
                  "S2": {"name": r["agent_name"], "gender": ag, "age": 34}}
    jobs.append("\t".join([name, a["voice_id"], c["voice_id"], servers[k % len(servers)]]))
json.dump(voices, open(out + "/voices.json", "w"), indent=1)
json.dump(pers, open(out + "/personas.json", "w"), indent=1)
open(out + "/jobs.tsv", "w").write("\n".join(jobs) + "\n")
print(len(chosen), "calls,", len(V), "voices to choose from,", len(used), "used")
