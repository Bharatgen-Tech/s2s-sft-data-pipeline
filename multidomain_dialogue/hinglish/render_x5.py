"""Render an Indianised Behavior-SD dialogue with Fish Drama 3: expressive direction per emotion, sentence pauses inside long turns,
backchannels snapped to real pauses in the host turn. Turn gaps/overlaps come from the Behavior-SD source.
Usage: python render3.py <script.json> <behavior_sd_source.json> <voice_registry.jsonl> <out_dir> [--url http://127.0.0.1:8023]
env: ACC (accent/pace direction), NR_PROP, BED_DB"""
import sys, os, re, json, base64, io, random, urllib.request, numpy as np, soundfile as sf, noisereduce as nr
from math import gcd
from scipy.signal import resample_poly
from concurrent.futures import ThreadPoolExecutor
scr, src, reg, out = sys.argv[1:5]; url = sys.argv[sys.argv.index("--url") + 1] if "--url" in sys.argv else "http://127.0.0.1:8023"
S = json.load(open(scr)); O = json.load(open(src))["utterances"]; R = {x["voice_id"]: x for x in map(json.loads, open(reg))}; SR = 24000
assert len(O) == len(S["utterances"]), "turn count must match the source"
ACC = os.environ.get("ACC", "natural Indian English accent, relaxed conversational pace, expressive")
DIR = {"neutral": "engaged, natural", "happy": "happy, smiling, warm and lively", "excited": "excited, energetic, bright and animated", "amused": "amused, a smile in the voice",
       "proud": "proud, upbeat", "curious": "curious, interested, rising intonation", "calm": "calm and relaxed", "warm": "warm and friendly", "surprised": "surprised, animated",
       "confused": "confused, unsure", "worried": "worried, hesitant, softer", "anxious": "anxious, a little tense", "sad": "sad, softer and slower", "frustrated": "frustrated, exasperated",
       "annoyed": "annoyed, curt", "angry": "angry, firm", "relieved": "relieved, letting out a breath", "grateful": "grateful, heartfelt", "embarrassed": "embarrassed, shy", "laughing": "laughing", "thoughtful": "thoughtful, reflective", "earnest": "sincere, earnest", "sympathetic": "soft, sympathetic, caring", "impressed": "impressed, bright"}
rng = random.Random(0)
ref = {sp: ("data:audio/wav;base64," + base64.b64encode(open(R[v["voice"]]["audio_path"], "rb").read()).decode(), R[v["voice"]]["ref_text"]) for sp, v in S["speakers"].items()}

def trim(w, keep=0.15):
    n = 240; m = len(w) // n; e = np.sqrt((w[:m * n].reshape(m, n) ** 2).mean(1)); i = np.where(e > 0.03 * e.max())[0]
    return w[max(i[0] * n - int(keep * SR), 0):min((i[-1] + 1) * n + int(keep * SR), len(w))] if len(i) else w

def say(t):
    """Write money, numbers and units the way they are spoken, so the TTS never guesses ('Rs 28,000' was read as 'rice')."""
    import re
    o = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    T = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
    def n(x):
        x = int(x)
        if x < 20: return o[x]
        if x < 100: return T[x // 10] + ("-" + o[x % 10] if x % 10 else "")
        for v, w in ((10**7, "crore"), (10**5, "lakh"), (1000, "thousand"), (100, "hundred")):
            if x >= v: return n(x // v) + " " + w + (" " + n(x % v) if x % v else "")
    def num(s):
        s = s.replace(",", ""); a, _, b = s.partition(".")
        return n(a) + (" point " + " ".join(o[int(c)] for c in b) if b else "")
    dig = lambda s: " ".join(o[int(c)] for c in s if c.isdigit())
    N = r"\d+(?:,\d+)*(?:\.\d+)?"
    t = re.sub(r"[\u2010\u2011]", "-", t).replace("\u202f", " ").replace("\u00a0", " ")
    t = re.sub(r"\b\d+(?:-\d+){2,}\b", lambda m: ", ".join(dig(p) for p in m[0].split("-")), t)
    t = re.sub(r"\b0\d{3,}\b|\b\d{8,}\b", lambda m: dig(m[0]), t)
    t = re.sub(r"\b((?:dial|helpline|call|number)\b[^.!?]{0,25}?\b)(\d{3,})\b(?!,\d)", lambda m: m[1] + dig(m[2]), t)
    t = re.sub(r"\b5G\b", "five G", t)
    t = re.sub(rf"(?:₹|\bRs\b\.?|\bINR\b)\s*({N})(?:\s*(k\b|thousand|lakhs?|crores?))?", lambda m: num(m[1]) + (" " + {"k": "thousand"}.get(m[2], m[2]) if m[2] else "") + (" rupee" if m[1] == "1" and not m[2] else " rupees"), t)
    t = re.sub(r"\b(thousand|lakh|crore) rupees (crore|lakh)", r"\1 \2 rupees", t).replace("rupees rupees", "rupees")
    t = re.sub(r"₹|\bRs\b\.?", "rupees", t)
    t = re.sub(rf"({N})\s*[-–—]\s*({N})(?=\s*(?:%|°|[A-Za-z]))", r"\1 to \2", t)
    for a, b in (("%", "percent"), ("°\s*C", "degrees"), ("km/h", "kilometres per hour"), ("km", "kilometres"), ("kg", "kilos"), ("mg", "milligrams"), ("ml", "millilitres"), ("mm", "millimetres"), ("cm", "centimetres"), ("GB", "GB"), ("MB", "MB"), ("k", "thousand"), ("am", "AM"), ("pm", "PM")):
        t = re.sub(rf"({N})\s*{a}(?![A-Za-z])", rf"\1 {b}", t)
    t = re.sub(r"\b((?:19|20)\d\d)\b(?!\s*(?:rupees|kilo|GB|MB|percent))", lambda m: ("two thousand" + (" " + n(int(m[1]) % 100) if int(m[1]) % 100 else "")) if m[1].startswith("200") else n(m[1][:2]) + (" " + n(m[1][2:]) if m[1][2:] != "00" else " hundred"), t)
    t = re.sub(r"\b([2-9])0s\b", lambda m: T[int(m[1])][:-1] + "ies", t)
    t = re.sub(r"\b(\d{1,2}):(\d\d)\b", lambda m: n(m[1]) + ("" if m[2] == "00" else " " + n(m[2])), t)
    t = re.sub(r"\b(\d+)(?:st|nd|rd|th)\b", lambda m: m[0], t)
    t = re.sub(rf"(?<![A-Za-z\d]){N}(?![A-Za-z\d]|st\b|nd\b|rd\b|th\b)", lambda m: num(m[0]), t)
    return re.sub(r"\s+", " ", t).strip()

def tts(sp, text, emo, bc=False):
    d, _, en = (emo or "natural").partition("|"); en = int(en or 3)   # d = acting direction written per line, en = energy 1-5
    text = re.sub(r"\s*,\s*(na|yaar|ji)\b", r" \1", text)   # 30 Dec: the comma made 'na' sound like its own sentence; the transcript keeps it
    body = re.sub(r"\b([Bb])as\b", lambda m: m.group(1) + "us", say(text))
    NEG = re.search(r"worr|sad|anxious|upset|tired|disappoint|hurt|scared|afraid|nervous|tense|grief|griev|low\b|guilt|asham|lonely|regret|tight|bad news|heavy|hopeless|helpless|crying|tearful|shaken|panic|desperate|exhaust|defeated|sorrow|ache|pain", d, re.I)
    ANG = re.search(r"angr|annoy|frustrat|irritat|furious|fed up|impatient|indignant|sharp|stern|outrag", d, re.I)
    if NEG: EN = {1: "very quiet, heavy, slow", 2: "subdued, heavy, a little slower", 3: "troubled, tense, real worry in the voice", 4: "distressed, emotional, voice strained", 5: "very upset, emotional, voice breaking"}[max(1, min(5, en))]   # 31 Dec user: "worried" + energy 3 said "lively" and killed the sadness
    elif ANG: EN = {1: "quietly annoyed", 2: "cold, clipped, annoyed", 3: "irritated, sharp, pressing", 4: "angry, raised voice, forceful", 5: "very angry, loud, forceful"}[max(1, min(5, en))]
    else:
        EN = {1: "quiet, gentle, natural conversational pace", 2: "calm, relaxed, warm, natural conversational pace, awake", 3: "lively, natural conversational ups and downs in pitch", 4: "high energy, animated, big rises and falls in pitch", 5: "very high energy, loud, excited"}[max(1, min(5, en))]   # 30 Dec: energy was parsed but never sent
    t = f"[{d}, {EN + ', ' if EN else ''}{'a short, natural reaction while listening' if bc else ACC}] {body}"
    b = json.dumps({"model": "fishaudio/drama-3", "input": t, "voice": "default", "ref_audio": ref[sp][0], "ref_text": ref[sp][1], "response_format": "wav", "max_new_tokens": 1000}).encode()
    w, sr = sf.read(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url + "/v1/audio/speech", b, {"Content-Type": "application/json"}), timeout=600).read()))
    w = w.mean(1) if w.ndim > 1 else w; g = gcd(SR, sr); w = trim(resample_poly(w, SR // g, sr // g).astype(np.float32))
    w = nr.reduce_noise(y=w, sr=SR, stationary=True, prop_decrease=float(os.environ.get("NR_PROP", "0.9"))).astype(np.float32)
    if re.search(r"\b(na|yaar|ji)[?.!]*$", text.strip()):   # 30 Dec: close the gap before a final particle so it is not its own sentence
        n = int(.01 * SR); m = len(w) // n; e = np.sqrt((w[:m * n].reshape(m, n) ** 2).mean(1)); q = e < .1 * e.max(); on = np.where(~q)[0]
        if len(on):
            z = on[-1]; s = z
            while s > on[0] and not q[max(0, s - 6):s].all(): s -= 1   # start of the last burst (60 ms of quiet before it)
            g = s - 1
            while g > on[0] and q[g]: g -= 1
            if s > on[0] and z - s <= 50 and 6 <= s - g <= 60: w = np.concatenate([w[:(g + 2) * n], w[(s - 2) * n:]])
    f = min(int(0.015 * SR), len(w) // 2); g = min(int(0.09 * SR), len(w) // 3); w[:f] *= np.linspace(0, 1, f); w[len(w) - g:] *= np.linspace(1, 0, g) ** 1.5
    return w * (0.06 * 10 ** ({1: -3, 2: -1.5, 3: 0, 4: 1.5, 5: 3}[max(1, min(5, en))] / 20) / (np.sqrt(np.mean(w ** 2)) + 1e-9)), t

def chunks(text):
    """split a long turn at sentence ends into 2-3 pieces of >= 8 words, so the speaker pauses between them"""
    if len(text.split()) < 22 or text.rstrip().endswith(("—", "-")) and len(text.split()) < 30: return [text]
    lead = re.match(r"\s*\[[^\]]*\]\s*", text); pre = ""; lead = None; body = text[len(pre):]
    sents = re.split(r"(?<=[.!?])\s+", body); out, cur = [], ""
    for s in sents:
        cur = (cur + " " + s).strip()
        if len(cur.split()) >= 10: out.append(cur); cur = ""
    if cur: out = out[:-1] + [out[-1] + " " + cur] if out and len(cur.split()) < 6 else out + [cur]
    out = out[:3] if len(out) <= 3 else out[:2] + [" ".join(out[2:])]
    return [pre + out[0]] + out[1:] if out else [text]

spk = list(S["speakers"]); other = {spk[0]: spk[1], spk[1]: spk[0]}
jobs = []
for i, u in enumerate(S["utterances"]):
    for c, piece in enumerate(chunks(u["text"])): jobs.append(("u", i, c, u["sp"], piece, u["emo"]))
    for k, b in enumerate(u["bc"]): jobs.append(("b", i, k, other[u["sp"]], b["text"], b.get("emo") or "neutral"))
with ThreadPoolExecutor(12) as ex: res = list(ex.map(lambda j: tts(j[3], j[4], j[5], j[0] == "b"), jobs))
A = {(j[0], j[1], j[2]): r for j, r in zip(jobs, res)}

def pauses(w, min_ms=220):
    """(start, end) in s of quiet stretches inside a turn, long enough to hold a backchannel"""
    n = 240; m = len(w) // n; e = np.sqrt((w[:m * n].reshape(m, n) ** 2).mean(1)); q = e < 0.08 * e.max(); out = []; s = None
    for k, v in enumerate(list(q) + [False]):
        if v and s is None: s = k
        if not v and s is not None:
            if (k - s) * n / SR * 1000 >= min_ms and s > 0 and k < m: out.append((s * n / SR, k * n / SR))
            s = None
    return out

tl = []; end_prev = 0.0
for i, (u, o) in enumerate(zip(S["utterances"], O)):
    parts = [A[("u", i, c)] for c in range(len(chunks(u["text"])))]
    gaps = [rng.uniform(0.3, 0.6) for _ in parts[1:]]
    w = parts[0][0]
    for g, (pw, _) in zip(gaps, parts[1:]): w = np.concatenate([w, np.zeros(int(g * SR), np.float32), pw])
    sent = " / ".join(t for _, t in parts); d = len(w) / SR
    if i == 0: st = 0.0
    else: st = max(end_prev + (o["start_time"] - O[i - 1]["end_time"]), tl[-1]["start"] + 0.5)
    tl.append(dict(kind="turn", speaker=u["sp"], start=round(st, 3), end=round(st + d, 3), text=u["text"], direction=(u.get("emo") or "").partition("|")[0], energy=int((u.get("emo") or "|3").partition("|")[2] or 3), tts_input=sent, interrupt=bool(u.get("interrupt")), wav=w))   # 31 Dec: clean transcript; TTS prompt kept separately
    P = [(a, b) for a, b in pauses(w) if 0.15 * d < a < 0.92 * d]; used = []
    cw = lambda z: [v.lower().strip(",.!?;:…—-\"'") for v in re.sub(r"\[[^\]]*\]", "", z).split()]
    words = cw(u["text"])
    for k, b in enumerate(u["bc"]):
        bw, bs = A[("b", i, k)]; L = len(bw) / SR
        if b.get("after"):   # placed after the words it reacts to: first pause after them, a beat late, mostly inside the pause; no pause -> left out
            aw = cw(b["after"]); e = next((j + len(aw) for j in range(len(words) - len(aw) + 1) if words[j:j + len(aw)] == aw), None)
            if e is None: continue
            est = e / max(len(words), 1) * d
            free = [(p, q) for p, q in P if est - 0.6 <= p < est + 1.5 and all(abs(p - y) > 1.0 for y in used)]
            if not free: continue
            p, q = min(free, key=lambda z: z[0] - est); at = p + max(0.05, min(rng.uniform(0.15, 0.3), q - p - 0.7 * L)); used.append(p)
        else:
            ob = o["backchannels"][k] if k < len(o["backchannels"]) else None
            target = ((ob["start_time"] - o["start_time"]) / max(o["end_time"] - o["start_time"], 1e-3) if ob else 0.6) * d
            free = [p for p, q in P if all(abs(p - x) > 1.0 for x in used)]
            at = (min(free, key=lambda p: abs(p - target)) + 0.04) if free else max(0.0, d - 0.12); used.append(at)
        tl.append(dict(kind="backchannel", speaker=other[u["sp"]], start=round(st + at, 3), end=round(st + at + L, 3), text=bs, wav=bw * 0.8))
    end_prev = st + d
T = max(x["end"] for x in tl) + 0.3; stereo = np.zeros((int(T * SR) + 1, 2), np.float32)
for x in tl:
    c = spk.index(x["speaker"]); a = int(x["start"] * SR); stereo[a:a + len(x["wav"]), c] += x["wav"]
stereo *= 0.9 / max(np.abs(stereo).max(), 1e-6)
bed_db = float(os.environ.get("BED_DB", "-60"))
if bed_db > -120:
    r = np.random.default_rng(0)
    for c in range(2):
        x = r.standard_normal(len(stereo)); X = np.fft.rfft(x); X[1:] /= np.sqrt(np.arange(1, len(X))); x = np.fft.irfft(X, len(stereo))
        stereo[:, c] += (x / np.sqrt(np.mean(x ** 2)) * 10 ** (bed_db / 20)).astype(np.float32)
os.makedirs(out, exist_ok=True)
sf.write(f"{out}/dialogue_stereo.wav", stereo, SR); sf.write(f"{out}/dialogue_mono.wav", stereo.mean(1), SR)
json.dump(dict(channels={"left": spk[0], "right": spk[1]}, speakers=S["speakers"], duration_s=round(T, 2),
               timeline=[{k: v for k, v in x.items() if k != "wav"} for x in sorted(tl, key=lambda x: x["start"])]), open(f"{out}/timeline.json", "w"), indent=1, ensure_ascii=False)
print("done", round(T, 1), "s,", len(tl), "segments")
