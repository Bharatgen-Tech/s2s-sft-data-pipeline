"""Pitch, pitch range and speed per emotion against neutral (caller) or calm (agent), from rendered calls.  python -I measure_emotions.py <folder> [...]
Each line is compared with the other lines of the same speaker in the same call (least squares: one level per speaker and call + one effect per emotion),
so voices do not mix with emotions. Interval: 95%, resampling whole calls 1,000 times. Speed = syllables per second with silences over 0.15 s left out."""
import collections, glob, json, os, re, sys, wave, numpy as np
from multiprocessing import Pool
def syl(t):
    n = 0
    for w in re.findall(r"[a-z]+", re.sub(r"\[.*?\]", "", t).lower()):
        c = len(re.findall(r"[aeiouy]+", w)); n += max(1, c - (w.endswith("e") and not w.endswith("le") and c > 1))
    return n
def line(x, sr):
    n, h = int(.04 * sr), int(.01 * sr); k = np.arange(0, len(x) - n, h)
    if len(k) < 30: return None
    Y = x[k[:, None] + np.arange(n)]; Y = Y - Y.mean(1, keepdims=True); e = np.sqrt((Y ** 2).mean(1)); ac = np.fft.irfft(np.abs(np.fft.rfft(Y, 2 * n)) ** 2)[:, :n]
    a, b = int(sr / 400), int(sr / 70); j = a + ac[:, a:b].argmax(1); ok = (e > .1 * e.max()) & (ac[np.arange(len(k)), j] > .5 * ac[:, 0]); f = sr / j[ok]
    if ok.sum() < 20: return None
    m = np.median(f); f = f[(f > m / 1.7) & (f < m * 1.7)]; s = e > .05 * e.max(); sil = run = 0      # octave slips left out
    for v in list(s) + [True]:
        if v: sil += run if run > 15 else 0; run = 0
        else: run += 1
    return 12 * np.log2(np.median(f)), float(np.std(12 * np.log2(f))), (len(k) - sil) * .01
def call(p):
    w = wave.open(p.replace("timeline.json", "dialogue.wav")); sr = w.getframerate(); a = np.frombuffer(w.readframes(-1), np.int16).reshape(-1, 2).astype(np.float32); out = []
    for e in json.load(open(p))["timeline"]:
        if e["kind"] not in ("turn", "continuation") or len(re.sub(r"\[.*?\]", "", e["text"]).split()) < 4: continue
        r = line(a[int(e["start"] * sr):int(e["end"] * sr), 0 if e["speaker"] == "S1" else 1], sr)
        if r: out.append((p.split("/")[-2], e["speaker"], e["emotion"], r[0], r[1], syl(e["text"]) / r[2], e["speech_rate"]))
    return out
def fit(rows, col, ems, log=False):
    g = {c: i for i, c in enumerate(sorted({r[0] for r in rows}))}; y = np.array([np.log(r[col]) if log else r[col] for r in rows]); gi = np.array([g[r[0]] for r in rows]); X = np.array([[r[2] == e for e in ems] for r in rows], float)
    cnt = np.bincount(gi); dm = lambda v: v - (np.bincount(gi, v) / cnt)[gi]; return np.linalg.lstsq(np.stack([dm(X[:, i]) for i in range(len(ems))], 1), dm(y), rcond=None)[0]
if __name__ == "__main__":
    ps = [p for d in sys.argv[1:] for p in sorted(glob.glob(d.rstrip("/") + "/BFSI*/timeline.json"))]
    with Pool(8) as pool: rows = [r for x in pool.map(call, ps) for r in x]
    H = os.path.dirname(os.path.abspath(__file__)); text = {}
    for f in glob.glob(H + "/../../results/flow_1k_2026-12-20/scripts1k_flow/metadata/*_meta.json"):
        for r in json.load(open(f))["records"]:
            for t in r["turns"]: text["S1" if t["speaker"] == "Customer" else "S2", t["emotion"]] = t["acoustics"]
    print(len(ps), "calls,", len(rows), "lines"); rng = np.random.default_rng(0); res = {}
    for sp, ref in (("S1", "neutral"), ("S2", "calm")):
        R = [r for r in rows if r[1] == sp]; n = collections.Counter(r[2] for r in R); ems = [e for e, c in n.most_common() if e != ref]; by = collections.defaultdict(list); [by[r[0]].append(r) for r in R]; ks = sorted(by)
        B = {c: [] for c in (3, 4, 5)}
        for _ in range(1000):
            S = [(i, *r[1:]) for i, k in enumerate(rng.choice(len(ks), len(ks))) for r in by[ks[k]]]
            for c in B: B[c].append(fit(S, c, ems, c != 3))
        print(f"\n{sp}, against {ref} ({n[ref]} lines)")
        for i, e in enumerate(ems):
            o = []
            for c in (3, 4, 5):
                v = fit(R, c, ems, c != 3)[i]; lo, hi = np.percentile([b[i] for b in B[c]], [2.5, 97.5]); t = (lambda z: z) if c == 3 else (lambda z: 100 * (np.exp(z) - 1)); o.append((round(float(t(v)), 1), round(float(t(lo)), 1), round(float(t(hi)), 1)))
            res[f"{sp}/{e}"] = {"lines": n[e], "pitch_st": o[0], "pitch_range_pct": o[1], "speed_pct": o[2], "mapping": text.get((sp, e), "")}
            m = text.get((sp, e), ""); q = lambda r: (re.search(r, m) or ["", ""])[1]
            print(f"  {e:13} n={n[e]:3} | pitch {o[0][0]:+.1f} st [{o[0][1]:+.1f}, {o[0][2]:+.1f}] map {q(r'F0 mean (.*?), F0')} | range {o[1][0]:+.0f}% [{o[1][1]:+.0f}, {o[1][2]:+.0f}] map {q(r'F0 range (.*?)(?:;|$)')[:70]} | speed {o[2][0]:+.0f}% [{o[2][1]:+.0f}, {o[2][2]:+.0f}] map {q(r'rate (.*?)(?:;|$)')[:60]}")
    json.dump(res, open(os.path.dirname(sys.argv[1].rstrip("/")) + "/emotion_measures.json", "w"), indent=1)
