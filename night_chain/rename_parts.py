"""rename_parts.py <render root> <prefix>: after prep_full.py ran per part, join jobs_<part>.tsv into jobs.tsv with the part
renamed <prefix><part> (that name is also the S3 folder), and rename input/<part>, personas/<part> to match; voices_<part>.json
are joined into voices.json. 24 Dec 2026."""
import json, os, re, sys
R, pre = sys.argv[1:3]
parts = sorted((f[5:-4] for f in os.listdir(R) if re.fullmatch(r"jobs_.+\.tsv", f)), key=lambda p: int(re.match(r"\d+", p).group()))
out, V = [], {}
for p in parts:
    for l in open(f"{R}/jobs_{p}.tsv"):
        c = l.rstrip("\n").split("\t")
        if len(c) == 4: c[0] = pre + p; out.append("\t".join(c))
    for d in ("input", "personas"):
        if os.path.isdir(f"{R}/{d}/{p}"): os.replace(f"{R}/{d}/{p}", f"{R}/{d}/{pre}{p}")
    if os.path.exists(f"{R}/voices_{p}.json"):
        for k, v in json.load(open(f"{R}/voices_{p}.json")).items(): v["part"] = pre + p; V[k] = v
open(f"{R}/jobs.tsv", "w").write("\n".join(out) + "\n"); json.dump(V, open(f"{R}/voices.json", "w"))
print(f"jobs.tsv: {len(out)} calls in {len(parts)} parts:", ", ".join(pre + p for p in parts))
