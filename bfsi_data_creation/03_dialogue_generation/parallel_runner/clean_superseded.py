"""After a --retry-failed rerun: keep each call's file only where its final status says (24 Dec 2026).

    python3 clean_superseded.py <dialogues root> [--do]

Final status per call = the newest report (by mtime) that lists it, as progress.py counts it; a file in <sid>/ counts as
passed. A copy left in _review/ or _failed/ (or _review/_judge/) by an earlier attempt is moved to
_superseded/<same path>. Without --do it only prints the counts.
"""
import glob, json, os, shutil, sys
from collections import Counter

root, do = sys.argv[1], "--do" in sys.argv
T = Counter()
for part in sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d, "_review")) or
                   os.path.isdir(os.path.join(root, d, "_failed"))):
    out = os.path.join(root, part)
    status = {}
    for rp in sorted(glob.glob(os.path.join(out, "report*.json")), key=os.path.getmtime):
        status.update({f: v["status"] for f, v in json.load(open(rp, encoding="utf-8")).get("dialogues", {}).items()})
    for sub in ("_review", "_failed"):
        for d in glob.glob(os.path.join(out, sub, "S*")) + glob.glob(os.path.join(out, sub, "_judge", "S*")):
            sid = os.path.basename(d)
            for x in os.scandir(d):
                if not x.name.endswith(".json"):
                    continue
                f = f"{sid}/{x.name}"
                st = "pass" if os.path.exists(os.path.join(out, f)) else status.get(f)
                keep = (sub == "_review" and st == "review") or (sub == "_failed" and st == "fail")
                if keep:
                    continue
                T[f"{sub} copy, now {st}"] += 1
                if do:
                    dst = os.path.join(out, "_superseded", os.path.relpath(x.path, out))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.move(x.path, dst)
for k, v in sorted(T.items()):
    print(f"{k}: {v}")
print("moved" if do else "dry run: nothing moved")
