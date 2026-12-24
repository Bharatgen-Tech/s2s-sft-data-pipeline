"""Loudness per emotion in a rendered folder (kept _work needed), against the mapping.   python -I check_loudness.py <folder>"""
import collections, glob, json, os, re, sys, wave, numpy as np
F = sys.argv[1].rstrip("/"); M = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/loudness_by_emotion.json")); L = collections.defaultdict(list); tags = collections.Counter(); ov = n = 0; held = []
for p in sorted(glob.glob(F + "/BFSI*/timeline.json")):
    w = wave.open(p.replace("timeline.json", "dialogue.wav")); sr = w.getframerate(); a = np.frombuffer(w.readframes(-1), np.int16).reshape(-1, 2).astype(float); T = json.load(open(p))["timeline"]
    for i, e in enumerate(T):
        x = a[int(e["start"] * sr):int(e["end"] * sr), 0 if e["speaker"] == "S1" else 1]; k = ("Customer/" if e["speaker"] == "S1" else "Agent/") + e["emotion"]
        if e["kind"] != "backchannel": L[k].append((20 * np.log10(np.sqrt((x ** 2).mean()) / 1966), len(x) / sr))
        else: n += 1; ov += e["start"] < T[i - 1]["end"] - .005 or T[i + 1]["start"] < e["end"] - .005; held.append(min(e["held_takes_s"]))
        for q in re.findall(r"\[(.*?)\]", e["text"]): tags[f"[{q}, with a clear Indian English accent]" in e["text_sent"]] += 1
    print(p.split("/")[-2], round(len(a) / sr, 1), "s, peak", int(np.abs(a).max()))
for k, v in sorted(L.items()): d = [x for x, _ in v]; print(f"{k:22} mapping {M[k]['gain_db']:+.2f}  range {M[k]['range_db']}  heard {np.median(d):+.2f} ({min(d):+.2f} to {max(d):+.2f}), {len(d)} lines")
print("tags sent as written:", dict(tags), "| backchannels", n, "overlapping", ov, "longest held", max(held))
