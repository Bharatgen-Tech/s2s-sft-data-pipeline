"""Re-time a rendered dialogue without re-synthesising: cut every segment out of the raw render, keep an interruption only where the
interrupted line is written cut off (ends with a dash or no final punctuation), give every other speaker change a natural gap, and keep
each backchannel at the same offset inside its host turn.
Usage: python relayout.py <raw_dir> <out_dir> [--seed 0]"""
import sys, os, json, re, random, numpy as np, soundfile as sf
src, out = sys.argv[1:3]; rng = random.Random(int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 0)
t = json.load(open(f"{src}/timeline.json")); w, SR = sf.read(f"{src}/dialogue_stereo.wav"); ch = {t["channels"]["left"]: 0, t["channels"]["right"]: 1}
T = t["timeline"]; turns = [x for x in T if x["kind"] == "turn"]; bcs = [x for x in T if x["kind"] == "backchannel"]
cut = lambda x: w[int(x["start"] * SR):int(x["end"] * SR), ch[x["speaker"]]].astype(np.float32)
def body(x): return re.sub(r"\[[^\]]*\]", "", x["text"]).replace(" / ", " ").strip()
def cut_off(x): s = body(x).rstrip(); return s.endswith(("—", "-", "–")) or (s and s[-1] not in ".!?\"'”’)")
host = {}
for b in bcs:  # host = the other speaker's turn the backchannel sits in
    h = [x for x in turns if x["speaker"] != b["speaker"] and x["start"] - 0.05 <= b["start"] <= x["end"] + 0.3]
    if h: host[id(b)] = (turns.index(h[-1]), b["start"] - h[-1]["start"])
# at most about one real interruption a minute, spread through the dialogue; the other cut-off lines become trail-off + completion
cand = [i for i, x in enumerate(turns) if i and x.get("interrupt") and turns[i - 1]["speaker"] != x["speaker"] and (cut_off(turns[i - 1]) or turns[i - 1].get("barge_tail"))]
dur_min = (turns[-1]["end"] - turns[0]["start"]) / 60; cap = max(1, round(dur_min * float(os.environ.get("INT_PER_MIN", "4"))))
keep = set(cand[round(j * len(cand) / cap + len(cand) / cap / 2) % len(cand)] for j in range(min(cap, len(cand)))) if cand else set()
if cap >= len(cand): keep = type(keep)(cand)
new = []; end = 0.0; kept = dropped = 0
for i, x in enumerate(turns):
    if i == 0: st = 0.0
    else:
        p = turns[i - 1]; same = p["speaker"] == x["speaker"]
        if i in keep and not p.get("barge_tail") and body(p).rstrip().endswith(("…", "...")): g = rng.uniform(0.4, 0.7); kept += 1   # trailing off: a thinking pause, then the other speaker comes in
        elif i in keep: g = -(p["barge_tail"] + rng.uniform(0.0, 0.05)) if p.get("barge_tail") else -max(0.2, min(0.4, rng.gauss(0.3, 0.06))); kept += 1   # barge-in: start right at the cut point
        elif i in cand: g = rng.uniform(0.1, 0.25); dropped += 1          # speaker trails off, the other completes the thought
        else:
            if x.get("interrupt") and not same: dropped += 1
            g = min(0.9, max(0.15, rng.gauss(0.45, 0.18))) if not same else min(0.7, max(0.2, rng.gauss(0.35, 0.12)))
        st = max(0.0, end + g)
    a = cut(x); new.append(dict(x, start=round(st, 3), end=round(st + len(a) / SR, 3), interrupt=bool(x.get("interrupt")) and st < end, wav=a)); end = st + len(a) / SR
BC_DB = float(os.environ.get("BC_DB", "-8"))   # backchannels sit this far below the speaker's own speech level, with soft edges
lvl = {s: np.sqrt(np.mean(np.concatenate([cut(x) for x in turns if x["speaker"] == s]) ** 2)) for s in ch}
def soft(a, s):
    v = a[np.abs(a) > 1e-4]; a = a * (lvl[s] * 10 ** (BC_DB / 20) / (np.sqrt(np.mean(v ** 2)) + 1e-9) if len(v) else 1)
    f, g = min(int(0.04 * SR), len(a) // 3), min(int(0.08 * SR), len(a) // 3); a[:f] *= np.linspace(0, 1, f) ** 2; a[len(a) - g:] *= np.linspace(1, 0, g) ** 2; return a
for b in bcs:
    if id(b) not in host: continue
    k, off = host[id(b)]; a = soft(cut(b), b["speaker"]); s = new[k]["start"] + off; new.append(dict(b, start=round(s, 3), end=round(s + len(a) / SR, 3), wav=a))
L = max(x["end"] for x in new) + 0.3; st = np.zeros((int(L * SR) + 1, 2), np.float32)
for x in new: a = int(x["start"] * SR); st[a:a + len(x["wav"]), ch[x["speaker"]]] += x["wav"]
st *= 0.9 / max(np.abs(st).max(), 1e-6); os.makedirs(out, exist_ok=True)
sf.write(f"{out}/dialogue_stereo.wav", st, SR); sf.write(f"{out}/dialogue_mono.wav", st.mean(1), SR)
for p, q in zip([x for x in new if x["kind"] == "turn"], [x for x in new if x["kind"] == "turn"][1:]):
    if p.get("barge_tail") is not None: assert 0.2 < p["end"] - q["start"] < 0.8, ("cut-in does not overlap", p["text"][-50:], p["end"] - q["start"])
json.dump(dict(t, duration_s=round(L, 2), timeline=[{k: v for k, v in x.items() if k != "wav"} for x in sorted(new, key=lambda x: x["start"])]), open(f"{out}/timeline.json", "w"), indent=1, ensure_ascii=False)
print("done", round(L, 1), "s | interruptions kept", kept, "of", sum(1 for x in turns if x.get("interrupt")), "| softened", dropped)
