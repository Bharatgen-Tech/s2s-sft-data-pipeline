"""21 Dec 2026: picks the best of several takes of a line by the pause intonation Priti marked as good: the voice ends high right before a comma, then a short pause.
Word places come from Whisper small.en (CPU only). In all three marked lines that have a comma, Priti's choice out of 8 takes is the one that ends highest before it.
python3 choose_takes.py <folder with takes.json [{"text","n"}] and <line>_<take>.wav>  -> choice.json   (called by drama3_render.py when PAUSE_TAKES > 1)"""
import difflib, json, os, re, sys
for v in ("OMP", "OPENBLAS", "MKL", "NUMBA"): os.environ[v + "_NUM_THREADS"] = "2"
import numpy as np
WH = os.environ.get("WHISPER_DIR", os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../../results/pause_check_2026-12-21/_whisper"))
OPEN = re.compile(r"^(?:thanks|um+|uh+|okay|alright|so|yes|yeah|oh|hmm|haah|sorry|hello|right|but|well|sir|ma'am|no)$")     # openers, fillers and sir/ma'am have their own tune
BAD = re.compile(r"upset|irritat|angry|frustrat|disappoint", re.I)
key = lambda w: re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))
def measure(text, words, t, st, db):
    """words = [[word, start, end]]; t/st/db = time, semitones from the line's middle, loudness every 10 ms"""
    T = re.sub(r"\[[^\]]*\]|\{[^}]*\}", " ", text).split(); T = [w for w in T if key(w)]; words = [w for w in words if key(w[0])]; t = np.asarray(t); db = np.asarray(db); st = np.array([np.nan if v is None else v for v in st], float)
    A, B = [key(w) for w in T], [key(w[0]) for w in words]; at = {}; sm = difflib.SequenceMatcher(None, A, B, False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1): at.update({i1 + n: j1 + n for n in range(i2 - i1)})
    def height(a, e): v = st[a:e]; v = v[~np.isnan(v)]; return None if len(v) < 5 else round(float(np.median(v[-6:])), 1)
    com = []
    for i, w in enumerate(T[:-1]):
        inner = key(w) in ("sir", "ma'am") and i and T[i - 1][-1] not in ".?!" and not OPEN.match(key(T[i - 1]))      # "this is frustrating, sir, and I ...": a phrase end too
        if w[-1] not in ",;" or (OPEN.match(key(w)) and not inner) or i not in at: continue
        k = at[i]; a = words[k][1]; nx = words[k + 1][2] if k + 1 < len(words) else float(t[-1]); runs = []
        for q in np.where((t >= a + .08) & (t <= nx) & (db < -28))[0]:
            if runs and q == runs[-1][-1] + 1: runs[-1].append(q)
            else: runs.append([q])
        runs = [r for r in runs if len(r) >= 4]; run = min(runs, key=lambda r: abs(t[r[0]] - words[k][2])) if runs else []
        com.append([w, height(int(np.searchsorted(t, a)), int(run[0]) if run else int(np.searchsorted(t, words[k][2]))), round(len(run) * .01, 2)])
    loud = np.where(db > -28)[0]; f = st[~np.isnan(st)]
    tags = [m for m in re.finditer(r"\[([^\]]*)\]", text)]; shift = None      # one bad feeling running on into the next: pitch and loudness must carry on (Priti, S10 "Hold on, that's wrong. I asked ...")
    if len(tags) > 1 and all(BAD.search(m.group(1)) for m in tags[:2]):
        n = len([w for w in text[tags[0].end():tags[1].start()].split() if key(w)])
        if n in at:
            c = int(np.searchsorted(t, words[at[n]][1])); two = [(st[q], db[q]) for q in (slice(0, c), slice(c, None))]
            if all((~np.isnan(x)).sum() > 9 for x, _ in two): shift = [round(float(np.nanmedian(two[1][0]) - np.nanmedian(two[0][0])), 1), round(float(np.mean(two[1][1][two[1][1] > -28]) - np.mean(two[0][1][two[0][1] > -28])), 1)]
    return dict(shift=shift, commas=com, end=height(max(0, loud[-1] - 60), loud[-1] + 1) if len(loud) else None, spread=round(float(np.percentile(f, 90) - np.percentile(f, 10)), 1) if len(f) > 9 else 0.0, dur=round(float(len(t) * .01), 2), heard=round(sm.ratio(), 2))
def score(text, m, dur):
    """dur = the middle length of all takes: a take much slower or faster than the others loses"""
    s = 0.5 * min(m["spread"], 7.0) / 7.0
    if m["commas"]:
        c = [(max(-5.0, min(5.0, h)) / 5.0 if h is not None else -1.0) + (0.3 if p >= 0.08 else 0.0) for _, h, p in m["commas"]]; s += 0.6 * float(np.mean(c)) + 0.4 * min(c)
    if re.search(r"(?:^|[.!?\]]\s*)(?:But |Um,? |So,? )*(?:the|my|it|I|you|that|this|we)\b[^.?!\]]*\?\s*$", text, re.I): s += max(-5.0, min(5.0, m["end"] if m["end"] is not None else -5.0)) / 5.0     # a statement said as a question must end high
    if m.get("shift"): s -= 0.3 * abs(m["shift"][0]) + 0.15 * abs(m["shift"][1])
    return round(s - 2.0 * max(0.0, abs(float(np.log(m["dur"] / dur))) - 0.06) - 3.0 * max(0.0, 0.9 - m["heard"]), 3)
def tilt(x, sr):
    """energy at 1-4 kHz against 80-1000 Hz in dB: higher = harder, tenser voice"""
    n = int(.04 * sr); k = np.arange(0, len(x) - n, n // 2); Y = x[k[:, None] + np.arange(n)] * np.hanning(n); e = (Y ** 2).sum(1); S = (np.abs(np.fft.rfft(Y[e > .01 * e.max()])) ** 2).mean(0); q = np.fft.rfftfreq(n, 1 / sr)
    return round(float(10 * np.log10(S[(q > 1000) & (q < 4000)].sum() / S[(q > 80) & (q <= 1000)].sum())), 1)
def follow(m, prev, calm, dur):
    """an irritated or upset line: at most about 1.5 semitones above the speaker's calm voice and little harder than it, and level with the upset line before (prev).
    Height before a comma does not count here (Priti, S10 "Yes, that is exactly what I asked, ma'am." was extreme anger: 3 semitones up and harder)"""
    if not m["hz"] > 0 or not m["top_hz"] > 0: return -99.0
    st = lambda a, b: 12 * float(np.log2(a / b)); s = -2.0 * max(0.0, abs(float(np.log(m["dur"] / dur))) - 0.06)
    if calm: s -= 0.6 * max(0.0, st(m["hz"], calm["hz"]) - 1.5) + 0.3 * max(0.0, st(m["top_hz"], calm["top_hz"]) - 1.5) + 0.3 * max(0.0, m["tilt"] - calm["tilt"] - 2.0) + 0.3 * max(0.0, -1.0 - st(m["hz"], calm["hz"]))
    if prev: s -= 0.3 * abs(st(m["hz"], prev["hz"])) + 0.15 * abs(st(m["top_hz"], prev["top_hz"])) + 0.1 * max(0.0, m["tilt"] - prev["tilt"])
    if m.get("shift"): s -= 0.3 * abs(m["shift"][0]) + 0.15 * abs(m["shift"][1])
    return round(s, 3)
def best(text, ms, prev=None, calm=None):
    if (prev or calm) and BAD.search(text): d = float(np.median([m["dur"] for m in ms])); S = [follow(m, prev, calm, d) for m in ms]; return int(np.argmax(S)), S
    d = float(np.median([m["dur"] for m in ms])); S = [round(score(text, m, d) - (5.0 if m["dur"] > SLOW * d else 0.0), 3) for m in ms]; return int(np.argmax(S)), S     # a drawn-out take is out, however high it ends before a comma (Priti: "the speaker slowed down here")
SLOW = 1.03     # times the middle length of the takes
W = None
def init():
    global W
    import whisper_client
    if whisper_client.enabled(): return  # 24 Dec 2026 (Dhruv): with WHISPER_URL the words come from whisper_server.py on the GPU (same model and decoding)
    import torch, whisper; torch.set_num_threads(2); W = whisper.load_model("small.en", device="cpu", download_root=WH)
def one(c):
    import soundfile as sf; from scipy.signal import resample_poly; from measure_pauses import f0
    p, text = c; x, sr = sf.read(p, dtype="float32"); x = np.concatenate([x, np.zeros(int(.1 * sr), np.float32)]); y = re.sub(r"\[.*?\]\s*", "", text)
    import whisper_client; xx = resample_poly(x, 2, 3 * sr // 24000).astype(np.float32)
    if whisper_client.enabled(): s = [{"words": [{"word": a, "start": b, "end": c} for a, b, c in whisper_client.words(xx, y, False)]}]  # 24 Dec 2026 (Dhruv): with WHISPER_URL the words come from whisper_server.py on the GPU (same model and decoding)
    else: s = W.transcribe(xx, language="en", temperature=0.0, fp16=False, word_timestamps=True, condition_on_previous_text=False, initial_prompt=y)["segments"]
    t, st, db, md = f0(x, sr); ww = [[w["word"].strip(), round(float(w["start"]), 3), round(float(w["end"]), 3)] for g in s for w in g["words"]]; m = measure(text, ww, t, st, db)
    return {**m, "words": ww, "hz": round(float(md), 1), "top_hz": round(float(md * 2 ** (np.nanpercentile(st, 95) / 12)), 1), "tilt": tilt(x, sr)}
if __name__ == "__main__":
    D = sys.argv[1]; sys.argv = [sys.argv[0], D]; L = json.load(open(D + "/takes.json")); from multiprocessing import Pool
    with Pool(int(os.environ.get("CHOOSE_PROCS", "8")), init) as p: R = p.map(one, [(f"{D}/{i}_{k}.wav", c["text"]) for i, c in enumerate(L) for k in range(c["n"])], chunksize=1)
    out = []; q = 0; prev = {}; calm = {}
    for c in L:                                 # each speaker's own voice in the lines without a bad feeling: the first upset line is held near it
        if not BAD.search(c["text"]): calm.setdefault(c.get("who"), []).extend(R[q:q + c["n"]])
        q += c["n"]
    calm = {w: {k: float(np.median([m[k] for m in v])) for k in ("hz", "top_hz", "tilt")} for w, v in calm.items()}; q = 0
    for c in L:
        w = c.get("who"); ms = R[q:q + c["n"]]; q += c["n"]; k, S = best(c["text"], ms, prev.get(w), calm.get(w))
        tags = re.findall(r"\[([^\]]*)\]", c["text"]); upset = bool(tags and BAD.search(tags[-1])); short = len(re.sub(r"\[[^\]]*\]", "", c["text"]).split()) < 3
        prev[w] = (prev.get(w) if short else ms[k]) if upset else None          # a one-word reply follows the line before it but does not set the level for the next
        out.append(dict(kept=k, scores=S, takes=ms))
    json.dump(out, open(D + "/choice.json", "w"))
