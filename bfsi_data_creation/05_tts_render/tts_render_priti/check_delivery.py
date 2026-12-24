"""Pitch and speed of the caller's lines by emotion, against the same caller's neutral or calmest lines.   python -I check_delivery.py <folder>"""
import collections, glob, json, re, sys, wave, numpy as np
def f0(x, sr):
    n, h, o = int(.04 * sr), int(.01 * sr), []
    for i in range(0, len(x) - n, h):
        y = x[i:i + n] - x[i:i + n].mean()
        if np.sqrt((y ** 2).mean()) < 300: continue
        ac = np.correlate(y, y, "full")[n - 1:]; a, b = int(sr / 400), int(sr / 70); k = a + ac[a:b].argmax()
        if ac[k] > .5 * ac[0]: o.append(sr / k)
    return o
for p in sorted(glob.glob(sys.argv[1].rstrip("/") + "/BFSI*/timeline.json")):
    t = json.load(open(p)); w = wave.open(p.replace("timeline.json", "dialogue.wav")); sr = w.getframerate(); a = np.frombuffer(w.readframes(-1), np.int16).reshape(-1, 2).astype(float); G = collections.defaultdict(list); T = t["timeline"]
    print("==", p.split("/")[-2], "notes", t["assembly_notes"])
    for i, e in enumerate(T):
        if e["kind"] not in ("backchannel", "turn", "continuation"): print("  ", e["kind"], e["text"][:50])
        if e.get("pause_ms") is not None and e["pause_ms"] < 0 and i + 1 < len(T): print(f"   cut-in: next starts {T[i + 1]['start'] - e['end']:+.2f}s (file says {e['pause_ms']} ms) | {e['text'][-45:]!r} -> {T[i + 1]['text'][:60]!r}")
        if e["speaker"] == "S1" and e["kind"] != "backchannel":
            wd = len(re.sub(r"\[.*?\]", "", e["text"]).split()); v = f0(a[int(e["start"] * sr):int(e["end"] * sr), 0], sr)
            if v and wd >= 4: G[e["emotion"]].append((np.median(v), wd / (e["end"] - e["start"]), e["speech_rate"]))
    base = np.median([x[0] for v in G.values() for x in v])
    for e, v in G.items(): print(f"   {e:13} {len(v)} lines | pitch vs caller's own middle {12 * np.log2(np.median([x[0] for x in v]) / base):+.1f} st | {np.median([x[1] for x in v]):.2f} words/s | file rate {collections.Counter(x[2] for x in v)}")
