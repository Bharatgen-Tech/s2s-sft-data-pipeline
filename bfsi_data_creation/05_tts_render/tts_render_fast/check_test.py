"""Before/after of the 200 test backchannels, and our timing, length and loudness rules in the five full calls.  python -I check_test.py <test folder>"""
import collections, glob, json, os, re, shutil, sys, wave, numpy as np
R = sys.argv[1].rstrip("/") + "/"; word = lambda e: re.sub(r"\[.*?\]", "", e["text"]).strip(" .,").lower(); LIM = .30
rd = lambda p: (lambda w: (np.frombuffer(w.readframes(-1), np.int16).reshape(-1, w.getnchannels()).astype(float), w.getframerate()))(wave.open(p))
def rows(d): return {(p.split("/")[-2], i): e for p in glob.glob(R + d + "/BFSI*/timeline.json") for i, e in enumerate(json.load(open(p))["timeline"])}
a, b = rows("original_way"), rows("with_check"); assert a.keys() == b.keys() and len(a) == 200
A = {k: e["held_takes_s"][0] for k, e in a.items()}; Bk = {k: min(e["held_takes_s"]) for k, e in b.items()}; T = {k: e["held_takes_s"] for k, e in b.items()}
print("held over 0.30 s: original way", sum(v > LIM for v in A.values()), "| with check", sum(v > LIM for v in Bk.values()), "| first takes of the second run over", sum(t[0] > LIM for t in T.values()), "| extra takes", sum(len(t) - 1 for t in T.values()))
print("original way, by word", collections.Counter(word(a[k]) for k, v in A.items() if v > LIM), "longest", max(A.values()), "| with check longest", max(Bk.values()))
print("retaken:", [(k[0], word(b[k]), t) for k, t in T.items() if len(t) > 1])
os.makedirs(R + "stretched_before_after", exist_ok=True)
for k in [k for k, v in A.items() if v > LIM]:
    for d, nm, e in (("original_way", "before", a[k]), ("with_check", "after", b[k])):
        x, sr = rd(f"{R}{d}/{k[0]}/dialogue.wav"); c = x[int(e["start"] * sr):int(e["end"] * sr), 0].astype(np.int16)
        o = wave.open(f"{R}stretched_before_after/{word(e).replace(', ', '-').replace(' ', '-')}_{k[0]}_{k[1]}_{nm}.wav", "w"); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr); o.writeframes(c.tobytes()); o.close()
print("five calls: gap before / after (s), length wanted / got, loudness wanted / got (dB)")
sm = {v["source"].split("/", 1)[1]: s for s, v in json.load(open(R + "five_calls_fixed/_work/src/source_map.json")).items()}
def vo(x, sr):
    n = sr // 100; m = len(x) // n; e = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)); k = np.where(e > .03 * e.max())[0]; return x[k[0] * n:(k[-1] + 1) * n]
for p in sorted(glob.glob(R + "five_calls_fixed/BFSI*/timeline.json")):
    n = p.split("/")[-2]; t = json.load(open(p))["timeline"]; y, sr = rd(p.replace("timeline.json", "dialogue.wav"))
    for i, e in enumerate(t):
        if e["kind"] != "backchannel": continue
        raw, s2 = rd(f"{R}five_calls_fixed/_work/audio/{sm[n]}/turns/turn{i:02d}.wav"); raw = vo(raw[:, 0], s2); got = y[int(e["start"] * sr):int(e["end"] * sr), 0]
        db = 20 * np.log10(np.sqrt((got ** 2).mean()) / np.sqrt((raw ** 2).mean()))
        print(f"  {n} {word(e):8} gap {e['start'] - t[i - 1]['end']:+.2f} / {t[i + 1]['start'] - e['end']:+.2f} | x{e['duration_scale']} / x{len(got) / sr / (len(raw) / s2):.2f} | {e['gain_db']:+.1f} / {db:+.1f} | held {min(e['held_takes_s'])}")
