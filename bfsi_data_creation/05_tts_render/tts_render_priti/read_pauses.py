"""Prints, for words.json of measure_pauses.py, the word before a pause: held (length per syllable against the line's average), pitch move inside the word (semitones, last third minus first third),
end pitch against the speaker's middle, silence after it (s).   python -I read_pauses.py <folder>"""
import json, re, sys, numpy as np
def syl(w):
    c = len(re.findall(r"[aeiouy]+", w.lower())); return max(1, c - (w.lower().endswith("e") and not w.lower().endswith("le") and c > 1))
def look(r, k):
    W = r["words"]; t = np.array(r["t"]); st = np.array([np.nan if v is None else v for v in r["st"]]); db = np.array(r["db"]); w, a, b = W[k]
    b2 = W[k + 1][1] if k + 1 < len(W) else t[-1]; z = (t >= a) & (t < b2); loud = z & (db > -28)
    if not loud.any(): return None
    a1, b1 = t[loud][0], t[loud][-1]; sil = 0.0
    q = t[(t > (a1 + b1) / 2) & (t < b2 + .15)]; d = db[(t > (a1 + b1) / 2) & (t < b2 + .15)]; run = best = 0
    for v in d: run = run + 1 if v < -28 else 0; best = max(best, run)
    rest = [(x[2] - x[1]) / syl(x[0]) for i, x in enumerate(W) if i != k and x[2] > x[1]]; held = ((b1 - a1) / syl(w)) / np.median(rest)
    f = st[(t >= a1) & (t <= b1)]; f = f[~np.isnan(f)]
    if len(f) < 6: return dict(word=w, held=round(held, 2), move=None, end=None, gap=round(best * .01, 2))
    n = max(2, len(f) // 3); return dict(word=w, held=round(float(held), 2), move=round(float(np.median(f[-n:]) - np.median(f[:n])), 1), end=round(float(np.median(f[-n:])), 1), gap=round(best * .01, 2))
if __name__ == "__main__":
    R = json.load(open(sys.argv[1] + "/words.json")); TG = {"reassuring_12": "period", "reassuring_11": "number", "reassuring_06": "insurer", "reassuring_02": "now", "empathetic_02": "payment"}
    for r in R:
        i = r["id"].split("#")[0]
        if i in TG:
            for k, w in enumerate(r["words"]):
                if TG[i] in w[0].lower(): print(r["id"], "BEST" if r["best"] else "    ", look(r, k)); break
        else:
            ks = [k for k, w in enumerate(r["words"][:-1]) if w[0].endswith((",", ";"))]; print("\n" + r["id"], re.sub(r"\[.*?\]\s*", "", r["text"])[:110])
            for k in ks: print("     ", look(r, k))
            fin = [k for k, w in enumerate(r["words"]) if w[0].endswith((".", "?"))]; [print("   end", look(r, k)) for k in fin]
