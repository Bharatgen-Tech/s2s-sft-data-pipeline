"""Merge the research situation tables (research_notes/Indian domain situations and seed data/*.md) into situations_v2.json.
Rows become [sub_situation, emo_start, emo_end, parent, who_talks_to_whom, conversation_type]."""
import json, re, glob
HERE = "/nvme/dhruv.patil_text_data/multidomain_night/code"
KEY = {"Healthcare": "health", "Government services": "government", "Legal": "legal", "Telecom": "telecom", "Retail & e-commerce": "retail",
       "Travel & hospitality": "travel", "Agriculture": "agricultur", "Education": "education", "News & current affairs": "news",
       "Daily life & household": "daily life", "Food & cooking": "food", "Entertainment & sports": "entertainment"}
V = json.load(open(f"{HERE}/situations_v2.json")); add = {d: [] for d in KEY}
for f in glob.glob("/fsx/dhruv.patil/research_notes/Indian domain situations and seed data/*.md"):
    dom = None; cols = None
    for line in open(f):
        if line.startswith("#"):
            h = line.lower(); cols = None
            for d, k in KEY.items():
                if k in h and "table" in h or (line.startswith("## ") and k in h): dom = d
            continue
        if not line.startswith("|"): cols = None if cols and not line.strip() else cols; continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if any("sub_situation" in x or "sub-situation" in x for x in c): cols = [x.lower() for x in c]; continue
        if not cols or not dom or set(line.strip()) <= set("|-: "): continue
        r = dict(zip(cols, c)); g = lambda *ks: next((r[k] for k in r if any(x in k for x in ks)), "")
        sub = g("sub_situation", "sub-situation").strip("* ")
        if len(sub) < 8: continue
        emo = re.split(r"\s*(?:->|→|–>|—>|>)\s*", g("emotion")); emo = [e.strip().title() or "Neutral" for e in emo if e.strip()] or ["Neutral"]
        add[dom].append([sub, emo[0], emo[-1], "research", g("who"), g("conv", "conversation_type").lower()])
ws = lambda t: set(re.findall(r"[a-z]{3,}", t.lower()))
for d, L in add.items():
    have = V.get(d, []); n0 = len(have)
    for x in L:
        if not any(len(ws(x[0]) & ws(o[0])) / max(1, len(ws(x[0]) | ws(o[0]))) >= .6 for o in have): have.append(x)
    V[d] = have; print(d, "research rows", len(L), "->", n0, "->", len(have))
json.dump(V, open(f"{HERE}/situations_v2.json", "w"), indent=1, ensure_ascii=False)
