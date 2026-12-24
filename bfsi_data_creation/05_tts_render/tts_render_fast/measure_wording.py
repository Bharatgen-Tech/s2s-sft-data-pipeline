"""Each wording against the calm version of the same line in the same voice (mean of 2 takes).  python -I measure_wording.py <out>
Interval: 95%, resampling the 12 lines 2,000 times. 'calm take-to-take' is how much two calm takes of one line differ by chance."""
import collections, json, os, sys, wave, numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from measure_emotions import line
O = sys.argv[1]; M = json.load(open(O + "/test.json"))["lines"]
bad = set(map(tuple, json.load(open(O + "/wrong_words.json")))) if os.path.exists(O + "/wrong_words.json") else set()
MAP = {"disappointed": "pitch -2 to -2.5 st, range -20 to -25%, speed -20 to -25%", "happy": "pitch +2 to +4 st, range +30 to +50%, speed +5 to +10%", "empathetic": "pitch -1 to -2 st, speed -10%", "reassuring": "pitch -1 to 0 st, speed -5 to -10%"}
def one(n):
    w = wave.open(f"{O}/lines/{n}/dialogue.wav"); sr = w.getframerate(); a = np.frombuffer(w.readframes(-1), np.int16).reshape(-1, 2).astype(np.float32); T = json.load(open(f"{O}/lines/{n}/timeline.json"))["timeline"]
    return [(n, c, k, i, line(a[int(e["start"] * sr):int(e["end"] * sr), 0 if e["speaker"] == "S1" else 1], sr)) for i, ((c, k), e) in enumerate(zip(M[n]["clips"], T))]
if __name__ == "__main__":
    with Pool(8) as p: R = [x for y in p.map(one, sorted(M)) for x in y]
    V = collections.defaultdict(dict); miss = 0; rng = np.random.default_rng(0); out = {}
    for n, c, k, i, r in R:
        if r is None or (n, i) in bad: miss += 1; continue
        V[n, c][k] = np.array([r[0], np.log(r[1]), -np.log(r[2])])
    print(len(R), "clips,", miss, "left out"); 
    for emo in MAP:
        L = [n for n in M if n.startswith(emo)]; cs = list(dict.fromkeys(c for c, _ in M[L[0]]["clips"])); d = np.array([V[n, "calm"][1] - V[n, "calm"][2] for n in L if len(V[n, "calm"]) == 2])
        print(f"\n{emo}   mapping: {MAP[emo]}\n   calm take-to-take (typical): pitch {np.median(abs(d[:, 0])):.1f} st, speed {100 * np.median(abs(d[:, 2])):.0f}%")
        for c in cs[1:]:
            D = np.array([np.mean(list(V[n, c].values()), 0) - np.mean(list(V[n, "calm"].values()), 0) for n in L if V[n, c] and V[n, "calm"]]); B = np.array([D[rng.integers(0, len(D), len(D))].mean(0) for _ in range(2000)]); lo, hi = np.percentile(B, [2.5, 97.5], axis=0); m = D.mean(0); q = lambda z: 100 * (np.exp(z) - 1)
            out[f"{emo}/{c}"] = {"lines": len(D), "pitch_st": [m[0], lo[0], hi[0]], "range_pct": [q(m[1]), q(lo[1]), q(hi[1])], "speed_pct": [q(m[2]), q(lo[2]), q(hi[2])]}
            print(f"   {c:11} n={len(D):2} | pitch {m[0]:+.1f} st [{lo[0]:+.1f}, {hi[0]:+.1f}] | range {q(m[1]):+.0f}% [{q(lo[1]):+.0f}, {q(hi[1]):+.0f}] | speed {q(m[2]):+.0f}% [{q(lo[2]):+.0f}, {q(hi[2]):+.0f}]")
    json.dump(out, open(O + "/wording_measures.json", "w"), indent=1)
