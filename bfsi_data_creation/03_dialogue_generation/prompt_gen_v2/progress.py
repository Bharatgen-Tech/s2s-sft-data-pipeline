"""Add up the reports of the dialogue runs.

    python3 progress.py                      # all parts: ../dialogues_100k/<part> against ../scenarios_100k/<part>
    python3 progress.py --out DIR --scripts DIR   # one run

Prints passed / for review / failed, per part or scenario, and how many scripts are still to do.
"""
import argparse, glob, json, os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.join(HERE, "..", "dialogues_100k"))
ap.add_argument("--scripts", default=os.path.join(HERE, "..", "scenarios_100k"))
a = ap.parse_args()

def one(out, scripts, show=True):
    status = {}
    reports = sorted(glob.glob(os.path.join(out, "report*.json")))
    for rp in reports:
        status.update({f: v["status"] for f, v in json.load(open(rp, encoding="utf-8")).get("dialogues", {}).items()})
    total = Counter()
    for fn in glob.glob(os.path.join(scripts, "metadata", "*_meta.json")):
        with open(fn, encoding="utf-8") as f:
            head = f.read(300)
        sid = json.loads(head.split(', "question"')[0] + "}")["scenario"]
        total[sid] = sum(1 for _ in open(fn, encoding="utf-8")) - 2      # one record per line, plus the first and last line
    by = defaultdict(Counter)
    for f, st in status.items():
        by[f.split("/")[0]][st] += 1
    if not show:
        T = Counter(scripts=sum(total.values()))
        for c in by.values():
            T.update(c)
        return T
    print(f"{len(reports)} report files in {out}")
    print(f"{'scenario':10}{'scripts':>9}{'passed':>9}{'review':>9}{'failed':>9}{'to do':>9}")
    T = Counter()
    for sid in sorted(set(total) | set(by)):
        c = by[sid]; todo = total[sid] - sum(c.values())
        print(f"{sid:10}{total[sid]:>9}{c['pass']:>9}{c['review']:>9}{c['fail']:>9}{todo:>9}")
        T.update(c); T["scripts"] += total[sid]
    print(f"{'all':10}{T['scripts']:>9}{T['pass']:>9}{T['review']:>9}{T['fail']:>9}{T['scripts'] - T['pass'] - T['review'] - T['fail']:>9}")
    return T


if os.path.isdir(os.path.join(a.scripts, "metadata")):
    one(a.out, a.scripts)
else:                                        # parent folder of parts (10k, 20k, ...)
    parts = sorted((d for d in os.listdir(a.scripts) if os.path.isdir(os.path.join(a.scripts, d, "metadata"))),
                   key=lambda d: int("".join(ch for ch in d if ch.isdigit()) or 0))
    print(f"{'part':10}{'scripts':>9}{'passed':>9}{'review':>9}{'failed':>9}{'to do':>9}")
    G = Counter()
    for d in parts:
        T = one(os.path.join(a.out, d), os.path.join(a.scripts, d), show=False)
        done = T["pass"] + T["review"] + T["fail"]
        print(f"{d:10}{T['scripts']:>9}{T['pass']:>9}{T['review']:>9}{T['fail']:>9}{T['scripts'] - done:>9}")
        G.update(T)
    print(f"{'all':10}{G['scripts']:>9}{G['pass']:>9}{G['review']:>9}{G['fail']:>9}{G['scripts'] - G['pass'] - G['review'] - G['fail']:>9}")
