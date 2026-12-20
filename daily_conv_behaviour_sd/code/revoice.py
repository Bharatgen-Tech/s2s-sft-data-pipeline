"""Re-pick voices for scripts that are written but not yet rendered, with the wider pace range and per-voice cap.
Counts every voice in already-rendered dialogues first, so the balance is over the whole run.
Usage (node A, in the pipeline image): python -I revoice.py /w <rendered_ids.txt> <changed_out.txt>
rendered_ids.txt: ids rendered on either node (one per line); the script is left alone for those."""
import sys, os, json, glob, random, collections
W, done_f, out_f = sys.argv[1:4]
sys.argv = ["x", "text", "--pace", f"{W}/code/pace_all.json"]
src = open(f"{W}/code/bsd_pipeline.py").read()
ns = {"random": random, "collections": collections, "threading": __import__("threading"), "re": __import__("re")}
exec(src[src.index("REGION_ACC ="):src.index("def make_script")], ns)
ns["PACE"] = json.load(open(f"{W}/code/pace_all.json")); vused = ns["vused"]
done = {l.strip() for l in open(done_f) if l.strip()}
todo = []
for f in sorted(glob.glob(f"{W}/scripts/*.json")):
    k = os.path.basename(f)[:-5]
    try: S = json.load(open(f))
    except Exception: continue
    if k in done: vused.update(s["voice"] for s in S["speakers"].values())
    else: todo.append((f, k, S))
random.seed(7); changed = 0
with open(out_f, "w") as out:
    for f, k, S in todo:
        try: plan = json.load(open(f"{W}/gen/{k}.json"))["plan"]["speakers"]
        except Exception: plan = {}
        prev = None
        for name, s in S["speakers"].items():
            v = ns["pick_voice"](s["gender"], plan.get(s["was"], {}).get("region", ""), prev); prev = v["id"]
            s.update(voice=v["id"], wps=v["wps"], accent=v["acc"])
        json.dump(S, open(f + ".tmp", "w"), indent=1, ensure_ascii=False); os.replace(f + ".tmp", f)
        out.write(k + "\n"); changed += 1
print("rendered", len(done), "re-voiced", changed, "voices in use", len(vused), "max share %.2f%%" % (100 * max(vused.values()) / sum(vused.values())))
