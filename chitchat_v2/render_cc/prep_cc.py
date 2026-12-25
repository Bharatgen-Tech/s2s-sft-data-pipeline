"""Prepare the chit-chat v2 audio render (24 Dec 2026, Dhruv).
    python3 -I prep_cc.py <dialogues dir> <voices tsv> <out dir> [--status passed]
Takes every <dialogues>/<id[:4]>/<id>.json whose writer_status is in --status (comma list) and writes
  <out>/input/<part>/<id>.json   the render script: voices reassigned, backchannels mapped, "source" -> <out>/src/<id>.json
  <out>/src/<id>.json            copy of the Behavior-SD timing source render3.py needs
  <out>/jobs.tsv                 part, id, voice 1, voice 2 (appended to: ids already in it are kept as they are)
  <out>/voices.json              id -> both speakers' voices
Part = the 10k block of the id's place among ALL written dialogues in id order ("10k" = first 10,000), so it never changes.
Voices (user, 24 Dec): from <voices tsv> only, best_for ignored; gender must match (no age in chit-chat); never the same voice nor
a sound-alike group (sies_voice_reviews.csv) in one dialogue; the two from different datasets where possible; least-used first;
voices under 2.8 words/s in Drama 3 (render17/cal pace files) less preferred (their use counts 1.5x), not dropped.
Backchannels: text not in the sound list (Haha, Thanks, Great ...) becomes "Mm." (chit-chat session, 24 Dec)."""
import csv, json, os, re, shutil, sys
from collections import Counter
dlg, vtsv, out = sys.argv[1:4]
want = set((sys.argv[sys.argv.index("--status") + 1] if "--status" in sys.argv else "passed").split(","))
G = "/fsx/speech_data/team_folders/dhruv.patil/insurance_gen"
B = "/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release/BFSI"
CAL = "/fsx/speech_data/team_folders/dhruv.patil/chitchat_v2/render_cal"
reg = {x["voice_id"]: x for x in (json.loads(l) for l in open(G + "/voice_registry.jsonl"))}
alike = {r["voice_id"]: r["sound_alike_group"] for r in csv.DictReader(open(B + "/sies_voice_reviews.csv", encoding="utf-8-sig")) if r["sound_alike_group"]}
pace = {}
for f in ("drama3_pace.json", "drama3_pace_indic.json"):
    for x in json.load(open(f"{CAL}/{f}")): pace[x["id"]] = x.get("drama3_wps")
V = []
for r in csv.DictReader(open(vtsv), delimiter="\t"):
    v = reg[r["voice_id"]]
    V.append(dict(id=r["voice_id"], g=v["gender"], ds=v["dataset"], acc=v.get("accent", ""), grp=alike.get(r["voice_id"], ""),
                  wps=pace.get(r["voice_id"]), slow=bool(pace.get(r["voice_id"]) and pace[r["voice_id"]] < 2.8)))
SOUNDS = {"mm", "mm-hmm", "hmm", "okay", "right", "oh", "achha", "accha", "haan", "ah", "yeah", "uh-huh"}
os.makedirs(f"{out}/src", exist_ok=True)
JT = f"{out}/jobs.tsv"; have = {}
if os.path.exists(JT):
    for l in open(JT):
        p = l.rstrip("\n").split("\t")
        if len(p) == 4: have[p[1]] = p
used = Counter(); vj = json.load(open(f"{out}/voices.json")) if os.path.exists(f"{out}/voices.json") else {}
for p in have.values(): used[p[2]] += 1; used[p[3]] += 1

def pick(gender, other=None):
    c = [v for v in V if v["g"] == gender and not (other and (v["id"] == other["id"] or (v["grp"] and v["grp"] == other["grp"])))]
    if not c: raise SystemExit(f"no {gender} voice left")
    return min(c, key=lambda v: (used[v["id"]] * (1.5 if v["slow"] else 1), bool(other) and v["ds"] == other["ds"], v["id"]))

ids = sorted(f[:-5] for d in os.listdir(dlg) if re.fullmatch(r"\d{4}", d) for f in os.listdir(f"{dlg}/{d}")
             if re.fullmatch(r"\d+\.json", f))
part_of = {k: f"{i // 10000 * 10 + 10}k" for i, k in enumerate(ids)}
new = 0; st = Counter(); bcmap = Counter()
for k in ids:
    if k in have: continue
    D = json.load(open(f"{dlg}/{k[:4]}/{k}.json")); st[D.get("writer_status")] += 1
    if D.get("writer_status") not in want: continue
    n1, n2 = list(D["speakers"])
    a = pick(D["speakers"][n1]["gender"]); b = pick(D["speakers"][n2]["gender"], a)
    used[a["id"]] += 1; used[b["id"]] += 1
    for n, v in ((n1, a), (n2, b)):
        D["speakers"][n].update(voice=v["id"], wps=v["wps"], accent=v["acc"])
    for u in D["utterances"]:
        for x in u.get("bc") or []:
            t = x["text"].strip().lower().rstrip(".!?")
            if t not in SOUNDS: bcmap[t] += 1; x["text"] = "Mm."
    part = part_of[k]; os.makedirs(f"{out}/input/{part}", exist_ok=True)
    shutil.copy(f"{dlg}/src/{k}.json", f"{out}/src/{k}.json")
    D["source"] = f"{out}/src/{k}.json"
    json.dump(D, open(f"{out}/input/{part}/{k}.json", "w"), ensure_ascii=False, indent=1)
    have[k] = [part, k, a["id"], b["id"]]; vj[k] = {n1: a["id"], n2: b["id"]}; new += 1
with open(JT + ".tmp", "w") as f:
    for k in sorted(have): f.write("\t".join(have[k]) + "\n")
os.replace(JT + ".tmp", JT); json.dump(vj, open(f"{out}/voices.json", "w"))
print(f"{len(ids)} dialogues; status of the new ones read: {dict(st)}; added {new}; jobs now {len(have)}")
print("backchannels mapped to Mm:", sum(bcmap.values()), bcmap.most_common(8))
print("voice use:"); [print(f"  {v['id']:24s} {v['g']:6s} {v['ds']:11s} {'slow' if v['slow'] else '    '} {used[v['id']]}") for v in sorted(V, key=lambda v: (v["g"], used[v["id"]]))]
