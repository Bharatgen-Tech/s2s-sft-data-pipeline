"""Re-assemble rendered turns (no TTS) with realistic overlaps.
- interruption: the interrupted speaker's audio is cut at a quiet point (70-92% through the line), faded out (60 ms); the interrupter starts 0.1 s before the cut.
- backchannel (changed 21 Dec 2026, Priti: "the agent shouldn't stop"): the speaker goes on after a normal sentence pause (GO_ON) as if nobody had spoken, and the
  backchannel comes over the end of that sentence or the start of the next one (BC_AT, by call and line). Before: the speaker waited until it was over. Its length is scaled by duration_scale (pitch kept) and its loudness by gain_db, both from our dialogue files.
Usage: python reassemble.py <audio_dir_in> <audio_dir_out> [--ids 2]"""
import sys, os, re, json, glob, random, argparse, numpy as np, soundfile as sf
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--ids", default=""); ap.add_argument("--pause-scale", type=float, default=1.0, help="multiply every pause_ms (e.g. 0.6 for shorter turn gaps)"); a = ap.parse_args()
SR = 24000
GO_ON = .25; BC_AT = (-.15, .15)   # seconds from the end of the voice before: when the speaker goes on, and the range in which the backchannel starts


def voiced(w, thr=.03):
    """first and last sample of the voice in a clip (10 ms frames above 3% of the loudest)"""
    n = SR // 100; m = len(w) // n
    if m < 3: return 0, len(w)
    e = np.sqrt((w[:m * n].reshape(m, n) ** 2).mean(1)); k = np.where(e > thr * e.max())[0]
    return (int(k[0]) * n, int(k[-1] + 1) * n) if len(k) else (0, len(w))


def cut(w, a0, a1, f=SR // 200):
    """w[a0:a1] with 5 ms fades where it was cut"""
    x = w[a0:a1].copy(); f = min(f, len(x) // 2)
    if a0 > 0: x[:f] *= np.linspace(0, 1, f)
    if a1 < len(w): x[-f:] *= np.linspace(1, 0, f)
    return x


def stretch(w, scale):
    """Changes the length by `scale`, keeping the pitch (WSOLA: 30 ms windows, each placed where it best continues the one before)."""
    if abs(scale - 1) < .01 or len(w) < SR // 10: return w
    n = int(.03 * SR) // 2 * 2; h = n // 2; tol = int(.008 * SR); win = np.hanning(n + 1)[:n]; L = int(len(w) * scale)
    x = np.concatenate([np.zeros(n + tol), w, np.zeros(2 * n + 2 * tol)]); out = np.zeros(L + 3 * n); nrm = np.zeros(L + 3 * n); last = None
    for o in range(0, L + n, h):
        c = min(int(o / scale) + tol, len(x) - n - tol - 1)
        if last is not None and last + h + n <= len(x):
            ref = x[last + h:last + h + n]; c = c - tol + int(np.argmax(np.correlate(x[c - tol:c + tol + n], ref, "valid")))
        c = max(0, min(c, len(x) - n)); out[o:o + n] += x[c:c + n] * win; nrm[o:o + n] += win; last = c
    y = (out / np.maximum(nrm, 1e-3)).astype(np.float32); return y[n:n + L]


PROSODY = os.environ.get("PROSODY", "1") != "0"     # 22 Dec 2026: phrase intonation rules after voicing (needs parselmouth); PROSODY=0 = as before
HELLO_SHARE = float(os.environ.get("HELLO_SHARE", "0.5")); HELLO_FEEL = {"anxious", "worried", "nervous", "scared"}   # share of anxious/worried callers whose "Hello," gets the gentle rise: NOT decided yet (Priti), 0.5 for now
if PROSODY:
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import comma_rule
    except ImportError as e:
        sys.exit(f"Praat missing ({e}): pip install praat-parselmouth in the container, or run with PROSODY=0 to voice without the comma/Hello/echo rules")
LOUD = {k: v["gain_db"] for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "loudness_by_emotion.json"))).items()}   # the acoustic mapping


def quiet_cut(w, lo=.70, hi=.92, fr=480):
    n = len(w); best = None
    for i in range(int(n * lo), int(n * hi) - fr, fr // 2):
        e = float(np.sqrt(np.mean(w[i:i + fr] ** 2)))
        if best is None or e < best[0]: best = (e, i + fr // 2)
    return best[1] if best else int(n * .85)


for d in sorted(glob.glob(f"{a.src}/s*")):
    sid = os.path.basename(d)
    if a.ids and str(int(sid[1:])) not in a.ids.split(","): continue
    t = json.load(open(f"{d}/timeline.json")); tl = t["timeline"]; os.makedirs(f"{a.out}/{sid}", exist_ok=True)
    placed, active, prev, notes, went_on = [], {}, None, [], False
    W = [sf.read(f"{d}/turns/turn{i:02d}.wav")[0].astype(np.float32) for i in range(len(tl))]
    if PROSODY:                                       # 22 Dec 2026 (Priti): comma H*LH, gentle Hello for some anxious callers, mumbled echo (comma_rule.py, mapping/prosody_rules.json)
        first_c = next((j for j, v in enumerate(tl) if v["speaker"] == "S1" and v["kind"] != "backchannel"), None); prev_agent = None
        hello_call = first_c is not None and tl[first_c]["emotion"] in HELLO_FEEL and random.Random("hello|" + tl[first_c]["text"]).random() < HELLO_SHARE
        for i, u in enumerate(tl):
            if u["kind"] != "backchannel":
                pt = u.get("pause_takes") or {}; tk = (pt.get("takes") or [None] * (pt.get("kept", 0) + 1))[pt.get("kept", 0)] if pt else None
                try:
                    y, pn = comma_rule.apply(W[i], SR, u["text"], hello_line=(i == first_c and hello_call), prev_agent=prev_agent if u["speaker"] == "S1" else None, words=(tk or {}).get("words"))
                except Exception as e:
                    y, pn = None, [f"skipped ({type(e).__name__})"]
                if pn: u["prosody"] = pn                # also "kept" (already rises) and "skip" notes, so a line left alone shows why
                if y is not None:
                    W[i] = y
                    cut_n = next((n for n in pn if n.startswith("cut:")), None)
                    if cut_n:
                        cw_ = cut_n.split("|after:")[1].rstrip(",."); u["text"] = re.sub(r"\b(" + re.escape(cw_) + r"),?\s*(?:sir|ma'am|madam)\b", r"\1", u["text"], count=1)
            if u["speaker"] == "S2" and u["kind"] != "backchannel": prev_agent = u["text"]
    for i, u in enumerate(tl):
        if u["kind"] != "backchannel": continue
        x = cut(W[i], *voiced(W[i])); x = stretch(x, u.get("duration_scale") or 1.0); W[i] = x * 10 ** ((u.get("gain_db") or 0.0) / 20)
        if i and tl[i - 1]["kind"] != "backchannel": W[i - 1] = cut(W[i - 1], 0, voiced(W[i - 1])[1])
        if i + 1 < len(tl) and tl[i + 1]["kind"] != "backchannel": W[i + 1] = cut(W[i + 1], voiced(W[i + 1])[0], len(W[i + 1]))
    for i, u in enumerate(tl):                        # 22 Dec 2026 (Priti: callers too slow): a line's duration_scale also changes the length of whole lines (pitch kept); before, only backchannels
        if u["kind"] != "backchannel" and abs((u.get("duration_scale") or 1.0) - 1) >= .01:
            W[i] = stretch(W[i], u["duration_scale"]).astype(np.float32)
    for i, u in enumerate(tl):                        # the renderer brings every line to one level; the mapping's loudness for the emotion goes on top
        u["emotion_gain_db"] = LOUD[("Customer" if u["speaker"] == "S1" else "Agent") + "/" + u["emotion"]]; W[i] = W[i] * 10 ** (u["emotion_gain_db"] / 20)
    for i, u in enumerate(tl):
        w = W[i]; sp = u["speaker"]; kind = u["kind"]; words = len(u["text"].split())
        start = max(active.values(), default=0)
        if kind == "interruption" and prev and prev["sp"] != sp:
            pre_cut = prev["text"].rstrip().endswith(("—", "-", "..."))   # text was already truncated upstream: keep the whole audio, just overlap its tail
            c = len(prev["w"]) if pre_cut else quiet_cut(prev["w"]); fade = int(.06 * SR); pw = prev["w"][:c].copy(); pw[-fade:] *= np.linspace(1, 0, fade)
            notes.append(f"turn {i}: interrupts turn {prev['i']} " + ("(line already cut in text; audio kept whole)" if pre_cut else f"at {c / SR:.1f}s of its {len(prev['w']) / SR:.1f}s")); prev["w"] = pw; prev["end"] = prev["start"] + len(pw); active[prev["sp"]] = prev["end"]
            start = prev["end"] - int(.10 * SR)
        over = kind == "backchannel" and 0 < i < len(tl) - 1 and tl[i - 1]["speaker"] == tl[i + 1]["speaker"] != sp and "backchannel" not in (tl[i - 1]["kind"], tl[i + 1]["kind"])
        if over: start = placed[i - 1]["end"] + int(random.Random(f"{u['text']}|{i}|{tl[i - 1]['text']}").uniform(*BC_AT) * SR)
        if i > 1 and went_on: start = placed[i - 2]["end"] + int(GO_ON * SR)
        went_on = over
        start = max(start, active.get(sp, 0)); end = start + len(w); active[sp] = end + int((float(os.environ.get("NULL_PAUSE_MS", "0")) if u.get("pause_ms") is None else u.get("pause_ms")) * a.pause_scale * SR / 1000)
        prev = dict(w=w, sp=sp, start=start, end=end, i=i, text=u["text"]); placed.append(prev)
    n = max(p["end"] for p in placed); st = np.zeros((n, 2), np.float32)
    for p in placed: st[p["start"]:p["start"] + len(p["w"]), 0 if p["sp"] == "S1" else 1] += p["w"]
    st /= max(float(np.abs(st).max()), 1.0); sf.write(f"{a.out}/{sid}/dialogue.wav", st, SR); sf.write(f"{a.out}/{sid}/dialogue_mono.wav", st.mean(1), SR)
    tl2 = [{**u, "start": round(p["start"] / SR, 3), "end": round(p["end"] / SR, 3)} for u, p in zip(tl, placed)]
    json.dump(dict(**{k: v for k, v in t.items() if k not in ("timeline", "duration_s")}, duration_s=round(n / SR, 1), assembly_notes=notes, timeline=tl2), open(f"{a.out}/{sid}/timeline.json", "w"), ensure_ascii=False, indent=1)
    print(sid, f"{n / SR:.0f}s |", "; ".join(notes) if notes else "no interruptions/backchannel changes")
