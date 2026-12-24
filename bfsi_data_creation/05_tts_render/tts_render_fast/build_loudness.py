"""loudness_by_emotion.json: the acoustic mapping's loudness per emotion, read from the turns' own acoustic text in the 1,000 scripts; the middle of
each range is used.   python -I build_loudness.py"""
import collections, glob, json, os, re
H = os.path.dirname(os.path.abspath(__file__)); seen = collections.defaultdict(collections.Counter)
for f in glob.glob(H + "/../../results/flow_1k_2026-12-20/scripts1k_flow/metadata/*_meta.json"):
    for r in json.load(open(f))["records"]:
        for t in r["turns"]: seen[t["speaker"], t["emotion"]][re.search(r"loudness [^;]*", t["acoustics"])[0]] += 1
out = {}
for (s, e), c in sorted(seen.items()):
    assert len(c) == 1, (s, e, c); x = next(iter(c)); m = re.search(r"\(([^()]*?) ?dB", x); v = [float(y.replace("−", "-")) for y in re.findall(r"[+\-−]?\d+(?:\.\d+)?", m[1])]
    out[f"{s}/{e}"] = {"mapping": x, "range_db": v, "gain_db": round(sum(v) / len(v), 2)}; print(f"{s}/{e}", x, "->", out[f"{s}/{e}"]["gain_db"])
json.dump(out, open(H + "/loudness_by_emotion.json", "w"), indent=1, ensure_ascii=False)
U = collections.Counter((("Customer" if u["speaker"] == "S1" else "Agent") + "/" + u["emotion"], u["kind"]) for f in glob.glob(H + "/../../results/flow_1k_2026-12-20/dialogues1k_flow/S*/*.json") for u in json.load(open(f))["utterances"])
print("in the dialogues but not in the table:", {k: v for k, v in U.items() if k[0] not in out})
