"""Duplex evaluation of gen_dom.py output (passing dialogues): timing, backchannels, interruptions, bargaining, uniqueness, coverage, hours.
Human reference (Vansh's duplex-investigate table): turns/min 12.1, FTO P50 0.20 s, silence 20%, backchannels/min 4.5, barge-ins/min 1.2, overlap 5.1%.
Usage: python eval_duplex.py DIR [--json out.json]"""
import json, glob, sys, re, collections, statistics as st, numpy as np, argparse
ap = argparse.ArgumentParser(); ap.add_argument("dirs", nargs="+"); ap.add_argument("--json"); a = ap.parse_args()
D = [json.loads(l) for d in a.dirs if d.endswith(".jsonl") for l in open(d)] + [json.load(open(f)) for d in a.dirs if not d.endswith(".jsonl") for f in glob.glob(f"{d}/*.json")]
ok = [d for d in D if d.get("status") == "pass" and d.get("timeline")]
C = collections.Counter; pct = lambda x: f"{100 * x:.1f}%"; q = lambda v, p: float(np.percentile(v, p)) if v else 0
M = collections.defaultdict(list)
for d in ok:
    T = [e for e in d["timeline"] if e["kind"] == "turn"]; B = [e for e in d["timeline"] if e["kind"] == "backchannel"]; dur = max(e["end"] for e in d["timeline"]); mins = dur / 60
    fto = [b["start"] - a_["end"] for a_, b in zip(T, T[1:]) if a_["spk"] != b["spk"]]
    # speech coverage per 10 ms frame
    fr = np.zeros((2, int(dur * 100) + 2), bool)
    for e in d["timeline"]: fr[0 if e["spk"] == "S1" else 1, int(e["start"] * 100):int(e["end"] * 100)] = True
    anyv = fr.any(0); both = fr.all(0)
    sil = (1 - anyv.mean()) + sum(t_.get("pause_s", 0) for t_ in T) / dur
    M["dur"].append(dur); M["turns_pm"].append(len(T) / mins); M["bc_pm"].append(len(B) / mins); M["fto"] += fto
    M["barge_pm"].append(sum(u["interrupts"] for u in d["utterances"]) / mins); M["silence"].append(sil); M["overlap"].append(both.mean())
    M["long_turn"].append(sum(1 for e in T if e["end"] - e["start"] > 10) / len(T)); M["dom_share"].append(max(fr[0].sum(), fr[1].sum()) / max(1, fr.any(0).sum()))
hours = sum(M["dur"]) / 3600
print(f"dialogues {len(D)} | passed {len(ok)} ({pct(len(ok) / max(1, len(D)))}) | audio-equivalent hours {hours:.1f} | mean {st.mean(M['dur']) / 60 if ok else 0:.2f} min")
ref = dict(turns_pm=12.1, bc_pm=4.5, barge_pm=1.2, silence=.20, overlap=.051)
med = lambda k: st.median(M[k]) if M[k] else 0
print(f"timing: turns/min {med('turns_pm'):.1f} (human 12.1) | FTO P10/P50/P90 {q(M['fto'], 10):.2f}/{q(M['fto'], 50):.2f}/{q(M['fto'], 90):.2f} s (human P50 0.20) | "
      f"overlapped handoffs {pct(np.mean([f < 0 for f in M['fto']]) if M['fto'] else 0)} | gaps >1 s {pct(np.mean([f > 1 for f in M['fto']]) if M['fto'] else 0)}")
print(f"silence {pct(med('silence'))} (human 20%) | overlap {pct(med('overlap'))} (human 5.1%) | turns >10 s {pct(st.mean(M['long_turn']) if ok else 0)} (keep <5%) | dominant speaker share {pct(med('dom_share'))}")
print(f"backchannels/min {med('bc_pm'):.2f} (human 4.5) | barge-ins/min {med('barge_pm'):.2f} (human 1.2) | dialogues with >=1 barge-in {pct(np.mean([x > 0 for x in M['barge_pm']]) if ok else 0)}")
bct = C(e["text"] for d in ok for e in d["timeline"] if e["kind"] == "backchannel"); tot = sum(bct.values()) or 1
print("backchannel words:", ", ".join(f"{k} {100 * v / tot:.0f}%" for k, v in bct.most_common(6)))
neg = [d for d in ok if d["card"]["interaction_type"] == "negotiation"]
bar = sum(1 for d in neg if len(re.findall(r"\b(waive|waiver|discount|refund|credit|compensat\w*|port(ing)? out|switch|cheaper|offer|reduce|reversal|cancel)\b", " ".join(u["text"] for u in d["utterances"] if u["spk"] == "S1"), re.I)) >= 2)
print(f"bargaining: negotiation dialogues {pct(len(neg) / max(1, len(ok)))} | with >=2 caller bargaining moves {pct(bar / max(1, len(neg)))}")
# uniqueness: MinHash on word 5-grams
w = lambda t: re.findall(r"[a-z']+", t.lower()); K = 64; rng = np.random.default_rng(0); A = rng.integers(1, 2**31 - 1, K, dtype=np.int64); Bc = rng.integers(0, 2**31 - 1, K, dtype=np.int64); P = 2**31 - 1
sig = []
for d in ok:
    toks = [x for u in d["utterances"] for x in w(u["text"])]; sh = np.array([hash(" ".join(toks[i:i + 5])) & 0x7fffffff for i in range(max(1, len(toks) - 4))], dtype=np.int64)
    sig.append(((sh[:, None] * A + Bc) % P).min(0))
S = np.array(sig) if sig else np.zeros((0, K)); dup = set()
for b in range(16):
    buckets = collections.defaultdict(list)
    for i, row in enumerate(S): buckets[row[b * 4:(b + 1) * 4].tobytes()].append(i)
    for v in buckets.values():
        for i in v[1:]:
            if (S[i] == S[v[0]]).mean() > .5: dup.add(i)
first = C(" ".join(w(d["utterances"][0]["text"])[:3]) for d in ok); last = C(" ".join(w(d["utterances"][-1]["text"])[:3]) for d in ok)
bi = [tuple(x) for d in ok for u in d["utterances"] for x in zip(w(u["text"]), w(u["text"])[1:])]
print(f"uniqueness: near-duplicates (MinHash J>0.5) {len(dup)} ({pct(len(dup) / max(1, len(ok)))}) | distinct-2 {len(set(bi)) / max(1, len(bi)):.2f} | "
      f"top opening {first.most_common(1)[0][1] / max(1, len(ok)) * 100 if ok else 0:.1f}% | top closing {last.most_common(1)[0][1] / max(1, len(ok)) * 100 if ok else 0:.1f}% (cap 5%)")
cov = {k: C(d["card"][k] for d in ok) for k in ("situation", "interaction_type", "length_band", "outcome", "caller_behaviour", "code_switch", "barge_in", "abstention", "context_switch", "intensity")}
print("coverage:", " | ".join(f"{k}: {len(v)} values, min {min(v.values()) if v else 0}" for k, v in cov.items()))
print("fail reasons:", dict(C(r.get("type") for d in D if d.get("status") != "pass" for r in d.get("review", []))))
if a.json: json.dump(dict(n=len(D), passed=len(ok), hours=hours, dup=len(dup), coverage={k: dict(v) for k, v in cov.items()}), open(a.json, "w"), indent=1)
