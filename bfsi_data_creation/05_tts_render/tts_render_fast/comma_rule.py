"""Priti's phrase-level intonation rules for Indian English (22 Dec 2026), applied after voicing. Spec: scenario_generation/mapping/prosody_rules.json.
- comma: the word before a mid-line comma gets a gentle H*LH (+1.5 / -1.0 / +3.0 st from its own pitch), no lengthening, smooth curves, 25% of the
  speaker's own wobble kept, voiced parts only. Left alone: words the voice already rises on, openers (yes, okay, so, um...), sir/ma'am and the word
  before them, digits read out one by one. Safety: the tracker is held to the speaker's range, no point moves > 5 st, a line whose edited word jumps
  > 5 st keeps its voiced audio.
- hello (some anxious/worried callers only): the opening "Hello," gets a very mild plain rise (+1.2 st), its last syllable held 1.2x.
- echo: a caller saying the agent's phrase back as a statement in problem resolution ("Um, I must inform the insurer immediately") is mumbled:
  slides into the mapping's disappointed values (20-25% slower, -2 st, range -20%, -3.5 dB, less high-frequency energy) and back; a sir/ma'am right after is cut.
Only the edited words go through Praat (parselmouth); the rest of the line stays the voiced audio (20 ms crossfades).
Word times: the take picker's Whisper words when given (no second transcription), else Whisper small.en here.
Developed and tested in results/pace_fix_2026-12-22/comma_test (comma_batch.py and its archived versions)."""
import os, re, difflib
import numpy as np
import parselmouth
from parselmouth.praat import call
WH = os.environ.get("WHISPER_DIR", os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../../results/pause_check_2026-12-21/_whisper"))
_M = None
def _model():
    global _M
    if _M is None:
        import whisper; _M = whisper.load_model("small.en", device="cpu", download_root=WH)
    return _M
OPEN = re.compile(r"^(?:thanks|thank|um+|uh+|okay|alright|so|yes|yeah|oh|hmm|haah|sorry|hello|right|but|well|sir|ma'am|madam|no|haan|and|now|actually|see)$")
DIGIT = re.compile(r"^(?:zero|one|two|three|four|five|six|seven|eight|nine)$")
HS, LO, HI, WOB = 1.5, -1.0, 3.0, 0.25;   # WOB 0.4 -> 0.25 and clip 0.6 -> 0.4 st (22 Dec, Priti: "still wobbly in some areas")
HELLO_RISE, HELLO_HOLD, EASE = 1.2, 1.2, .08
key = lambda w: re.sub(r"[^a-z']", "", w.lower())


def syllables(w):
    return max(1, len(re.findall(r"[aeiouy]+", re.sub(r"e$", "", re.sub(r"[^a-z]", "", w.lower())))))


ECHO_STOP = set("the a an to of and or in on for is are be by it i you your my me we will can so that this with at as if not do does did have has was were from um uh okay yes sir ma'am please thank thanks what how when could would should must just also any there their they then than".split())
ECHO = dict(rate=1.22, st=-2.0, range=.8, db=-3.5, hf=.6, ramp=.3)   # disappointed (emotions_spec): 20-25% slower, -2 to -2.5 st, range -20 to -25%, -3 to -4 dB, less high-frequency energy


def echo_span(ws, prev_agent):
    """22 Dec 2026 (Priti): a caller repeating the agent's clause ('within thirty days', 'inform the insurer immediately') mumbles it.
    Returns (clause start incl. a filler before it, clause end)."""
    # Only in problem resolution (Priti, 22 Dec): the caller says the agent's phrase back as a STATEMENT (her sentence is not a question) right after
    # the agent EXPLAINED something (the agent's line does not end in a question), repeating >= 3 words in a row of it (>= 2 content words).
    if not prev_agent: return None
    aw = [key(w) for w in re.sub(r"\[[^\]]*\]\s*", "", prev_agent).split()]
    if re.sub(r"\[[^\]]*\]\s*", "", prev_agent).rstrip().endswith("?"): return None
    agrams = {tuple(aw[i:i + 3]) for i in range(len(aw) - 2)}
    ag = set(aw) - ECHO_STOP; k0 = 0; s0 = 0
    for k, w in enumerate(ws):
        if re.search(r"[.?!,]$", w) or k == len(ws) - 1:
            se = next((j for j in range(k, len(ws)) if re.search(r"[.?!]$", ws[j])), len(ws) - 1)          # end of the sentence this clause is in
            cl = list(range(k0, k + 1)); cw = [j for j in cl if key(ws[j]) not in ECHO_STOP]; sh = [j for j in cw if key(ws[j]) in ag]
            run = any(tuple(key(ws[j]) for j in cl[i:i + 3]) in agrams for i in range(len(cl) - 2))
            first = next((key(ws[j]) for j in cl if key(ws[j]) not in ("um", "umm", "uh", "so", "okay", "haan", "hmm")), "")
            if run and len(sh) >= 2 and len(sh) >= .6 * len(cw) and not ws[se].endswith("?") and first not in ("thanks", "thank"):   # "Thanks for explaining the waiting period." is a thank-you, not a read-back (22 Dec)
                while k0 > 0 and key(ws[k0 - 1]) in ("um", "umm", "uh", "so", "okay", "haan", "hmm"): k0 -= 1   # "Um, I must inform...": the um is part of it
                return k0, k
            k0 = k + 1
    return None


def targets(text, hello_line):
    """indexes (in the text's words) of words before a mid-line comma that get the rule; 'hello' marks the opening Hello"""
    ws = re.sub(r"\[[^\]]*\]\s*", "", text).split(); out = {}
    for k, w in enumerate(ws[:-1]):
        if not w.endswith(","): continue
        kw = key(w)
        if kw == "hello" and k == 0 and hello_line: out[k] = "hello"; continue
        if k + 1 < len(ws) and key(ws[k + 1]) in ("sir", "ma'am", "madam"): continue     # "Thank you, ma'am": an address follows, not a continuation
        if OPEN.match(kw) or DIGIT.match(kw) or (k + 1 < len(ws) and DIGIT.match(key(ws[k + 1])) and DIGIT.match(kw)): continue
        out[k] = "comma"
    return ws, out


def apply(x, sr, text, hello_line=False, prev_agent=None, words=None):
    """x: the voiced line; words: [[word, start, end]] from the take picker or None. Returns (new audio or None, notes)."""
    x0 = x.copy()                                                              # the voiced audio, kept for everything outside the edited words
    ws, tg = targets(text, hello_line)
    ec = echo_span(ws, prev_agent) if prev_agent else None
    if ec: tg = {k: v for k, v in tg.items() if not ec[0] <= k <= ec[1]}     # no comma rise inside a mumbled echo: it falls
    if not tg and not ec: return None, []
    if words is None:
        from scipy.signal import resample_poly
        import whisper_client; xx = resample_poly(x, 2, 3 * sr // 24000).astype(np.float32)
        if whisper_client.enabled(): words = whisper_client.words(xx, " ".join(ws), True)  # 24 Dec 2026 (Dhruv): with WHISPER_URL the words come from whisper_server.py on the GPU (same model and decoding)
        else:
            r = _model().transcribe(xx, language="en", temperature=0.0, fp16=False, word_timestamps=True, initial_prompt=" ".join(ws))
            words = [[w["word"], float(w["start"]), float(w["end"])] for g in r["segments"] for w in g["words"]]
    W = []
    for w0, s_, e_ in words:
        t = w0.strip()
        if W and t.startswith("'"): W[-1] = (W[-1][0] + t, W[-1][1], float(e_))   # Whisper splits "ma'am" into "ma" + "'am"
        else: W.append((t, float(s_), float(e_)))
    sm = difflib.SequenceMatcher(None, [key(w) for w in ws], [key(w) for w, _, _ in W], autojunk=False)
    pos = {}
    for blk in sm.get_matching_blocks():
        for j in range(blk.size): pos[blk.a + j] = blk.b + j
    g = None
    if ec:                                                                     # Whisper often drops "um": use the nearest word it did find
        k_a = next((k for k in range(ec[0], ec[1] + 1) if k in pos), None); k_b = next((k for k in range(ec[1], ec[0] - 1, -1) if k in pos), None)
        if k_a is None or k_b is None: ec = None
        elif k_a > ec[0]:                                                      # start a little before the first found word, after the word before it
            prev_end = max((W[pos[k]][2] for k in range(ec[0]) if k in pos), default=0.0); a_e0 = max(prev_end, W[pos[k_a]][1] - .35)
    if ec:
        a_e, b_e = (a_e0 if k_a > ec[0] else W[pos[k_a]][1]), W[pos[k_b]][2]; rp = ECHO["ramp"]
        env = lambda t: np.clip(np.minimum((t - a_e) / rp, (b_e + rp - t) / rp), 0, 1)   # slide in from the first echoed word, hold, ease back after it
        tt = np.arange(len(x)) / sr; g = env(tt)
        from scipy.signal import butter, sosfiltfilt
        lp = sosfiltfilt(butter(4, 2500, "low", fs=sr, output="sos"), x).astype(np.float32)
        x = ((1 - ECHO["hf"] * g) * x + ECHO["hf"] * g * lp) * 10 ** (ECHO["db"] * g / 20)
    snd = parselmouth.Sound(x.astype(np.float64), sampling_frequency=sr)
    # 22 Dec fix (Priti: "what is wrong with external and outside"): the hiss of x/s was read as a 440 Hz voice in a 100 Hz speaker and the word was
    # lifted ~2 octaves. Now: the speaker's own range is taken from the whole line, the tracker is limited to it, and stray points are dropped.
    f0 = snd.to_pitch(time_step=0.01, pitch_floor=60, pitch_ceiling=500).selected_array["frequency"]; med = float(np.median(f0[f0 > 0])) if np.any(f0 > 0) else 150.0
    lo_hz, hi_hz = max(60.0, med / 2 ** (9 / 12)), min(500.0, med * 2 ** (9 / 12))          # +-9 st around the speaker's median in this line
    pitch = snd.to_pitch(time_step=0.01, pitch_floor=lo_hz, pitch_ceiling=hi_hz * 1.2)
    ok_hz = lambda v: v == v and lo_hz <= v <= hi_hz
    hz = lambda t: call(pitch, "Get value at time", t, "Hertz", "linear")
    man = call(snd, "To Manipulation", 0.01, lo_hz, hi_hz * 1.2); pt = call(man, "Extract pitch tier")
    dt = call("Create DurationTier", "dur", 0, snd.duration); call(dt, "Add point", 0, 1.0)
    done, spans, regions = [], [], []
    if g is not None:
        n = int(call(pt, "Get number of points")); P = [(call(pt, "Get time from index", j), call(pt, "Get value at index", j)) for j in range(1, n + 1)]
        P = [(t, v) for t, v in P if a_e <= t <= b_e + rp and lo_hz <= v <= hi_hz]
        if P:
            mu = float(np.mean([12 * np.log2(v / med) for _, v in P]))
            call(pt, "Remove points between", a_e, b_e + rp)
            for t, v in P:
                s = 12 * np.log2(v / med); e = float(env(t)); s2 = s + e * (ECHO["st"] + (s - mu) * (ECHO["range"] - 1))
                call(pt, "Add point", t, med * 2 ** (s2 / 12))
        for t in np.arange(a_e - .01, b_e + rp + .05, .02): call(dt, "Add point", t, 1 + (ECHO["rate"] - 1) * float(env(t)))
        regions.append((a_e - .03, b_e + rp + .08))
        done.append(f"echo:{' '.join(ws[ec[0]:ec[1] + 1])}@{a_e:.2f}")
    for k, kind in sorted(tg.items()):
        if k not in pos or pos[k] + 1 >= len(W): done.append(f"skip:{ws[k]}(not found or last)"); continue                      # word not found in Whisper's words, or last word: leave it
        w, a, b = W[pos[k]]
        t = b
        while t < b + .35 and ok_hz(hz(t + .01)): t += .01                     # on to the end of the voicing
        b = t
        if b - a < .08: done.append(f"skip:{w}(too short)"); continue
        f = [v for v in (hz(t) for t in np.linspace(a, a + .3 * (b - a), 6)) if ok_hz(v)]
        if not f: done.append(f"skip:{w}(no pitch)"); continue
        ref = float(np.median(f)); one = syllables(w) == 1; s0 = a if one else b - .45 * (b - a); HOLD = 1.0
        if kind == "hello":
            HOLD = HELLO_HOLD; s0 = b - .45 * (b - a); shape = [(.0, 0.0), (.5, HELLO_RISE * .3), (1.0, HELLO_RISE)]
        else:
            shape = [(.05, 0.0), (.25, HS), (.5, LO), (1.0, HI)] if one else [(.0, 0.0), ((s0 - a) / (b - a) * .5, HS), ((s0 - a) / (b - a) + .1, LO), (1.0, HI)]
        T = np.arange(a, b + .03, .01)
        o = np.array([call(pt, "Get value at time", t) for t in T])
        if not np.all(o > 0): done.append(f"skip:{w}(pitch gap)"); continue
        o = 12 * np.log2(o / ref)
        good = np.abs(o - np.median(o)) < 4                                    # stray tracker points (noise read as pitch) are not her voice
        if good.sum() < 3: done.append(f"skip:{w}(few pitch points)"); continue
        o = np.where(good, o, np.median(o[good]))
        if kind == "comma":                                                    # 22 Dec (Priti: "document" sounded synthetic): the voice already rose at the end
            v = [(t, o_) for t, o_, g in zip(T, o, good) if g and ok_hz(hz(t))]   # of the word; flattening its own peak made it robotic. Leave such words alone.
            if len(v) >= 6 and np.mean([s for _, s in v[-3:]]) - min(s for _, s in v[len(v) // 2:]) >= 1.5:
                done.append(f"kept:{w}@{a:.2f}(already rises)"); continue
        trend = np.convolve(np.pad(o, 4, mode="edge"), np.ones(9) / 9, mode="valid"); wob = WOB * np.clip(o - trend, -.4, .4)
        qs = np.array([q for q, _ in shape]); ss = np.array([s for _, s in shape]); ss[0] = o[0]
        def tune(q):
            q = min(max(q, qs[0]), 1.0); j = min(np.searchsorted(qs, q, side="right") - 1, len(qs) - 2)
            u = (q - qs[j]) / (qs[j + 1] - qs[j]); return ss[j] + (ss[j + 1] - ss[j]) * (1 - np.cos(np.pi * u)) / 2
        new = [(t, tune((t - a) / (b - a)) + w_) for t, w_, g in zip(T, wob, good) if g and ok_hz(hz(t))]
        if not new or max(abs(s) for _, s in new) > 5 or not (lo_hz <= ref <= hi_hz): done.append(f"skip:{w}(safety)"); continue   # safety: no point more than 5 st from the word's own pitch
        call(pt, "Remove points between", a, b + .03)
        for t, s in new: call(pt, "Add point", t, ref * 2 ** (s / 12))
        if HOLD != 1.0:
            for t, v in [(s0 - EASE, 1.0), (s0, (1 + HOLD) / 2), (s0 + EASE, HOLD), (b - EASE, HOLD), (b, (1 + HOLD) / 2), (b + EASE, 1.0)]: call(dt, "Add point", t, v)
        done.append(f"{kind}:{w}@{a:.2f}"); spans.append((a, b + .03))
        regions.append((min(a, s0 - EASE) - .03 if HOLD != 1.0 else a - .03, b + .06 + (EASE if HOLD != 1.0 else 0)))
    if not [d for d in done if not d.startswith(("kept:", "skip:"))]: return None, done     # nothing actually changed: keep the voiced audio untouched
    call(dt, "Add point", snd.duration, 1.0)
    call([man, pt], "Replace pitch tier"); call([man, dt], "Replace duration tier")
    y = call(man, "Get resynthesis (overlap-add)").values[0]
    p2 = parselmouth.Sound(y.astype(np.float64), sampling_frequency=sr).to_pitch(time_step=0.01, pitch_floor=60, pitch_ceiling=600)
    for a, b in spans:                                                         # after-check: no changed word may end up > 5 st above its own top
        v_in = [v for v in (hz(t) for t in np.arange(a, b, .01)) if ok_hz(v)]
        v_out = [v for v in (p2.get_value_at_time(call(dt, "Get target duration", 0, t)) for t in np.arange(a, b, .01)) if v == v]   # output time (holds/echo slow it)
        if v_in and v_out and 12 * np.log2(np.percentile(v_out, 90) / max(v_in)) > 5:
            return None, [f"REVERTED (word at {a:.2f}s jumped)"]
    # 22 Dec (Priti: wobble): Praat re-synthesises the WHOLE line, which can roughen untouched creaky stretches. Keep the voiced audio everywhere
    # except the edited words: outside them the timing is unchanged (holds/echo slow-down sit inside the regions), so the original is laid back
    # at the shifted position with 20 ms crossfades.
    m = lambda t: call(dt, "Get target duration", 0, min(max(t, 0.0), snd.duration))
    rg = []
    for a, b in sorted((max(0.0, a), min(snd.duration, b)) for a, b in regions):
        if rg and a <= rg[-1][1] + .05: rg[-1] = (rg[-1][0], max(rg[-1][1], b))
        else: rg.append((a, b))
    N = len(y); xm = np.zeros(N); wy = np.zeros(N); f = int(.02 * sr); edges = [0.0] + [v for r in rg for v in r] + [snd.duration]
    for g0, g1 in zip(edges[0::2], edges[1::2]):                              # gaps between edited regions: original audio
        s0_, s1_ = int(g0 * sr), int(g1 * sr); o0 = int(round(m(g0) * sr)); seg = x0[s0_:s1_]; seg = seg[:max(0, N - o0)]; xm[o0:o0 + len(seg)] = seg
    for a, b in rg:                                                            # edited regions: resynthesis, with crossfades on the gap side
        oa, ob = int(round(m(a) * sr)), int(round(m(b) * sr)); wy[oa:ob] = 1.0
        wy[max(0, oa - f):oa] = np.linspace(0, 1, oa - max(0, oa - f)); wy[ob:ob + f] = np.linspace(1, 0, len(wy[ob:ob + f]))
        xa = x0[max(0, int(a * sr) - f):int(a * sr)]; xm[oa - len(xa):oa] = xa if oa - len(xa) >= 0 else xm[oa - len(xa):oa]
        xb = x0[int(b * sr):int(b * sr) + f]; xm[ob:ob + len(xb)] = xb[:len(xm[ob:ob + len(xb)])]
    out = wy * y + (1 - wy) * xm
    if ec and ec[1] + 1 < len(ws) and key(ws[ec[1] + 1]) in ("sir", "ma'am", "madam") and ec[1] + 1 in pos and k_b == ec[1]:
        # 22 Dec (Priti): no "ma'am" after a mumbled echo ("I must inform the insurer immediately, ma'am." -> "...immediately."): cut from the end
        # of the echo to the end of the address; the pause after it stays. 15 ms crossfade.
        c0, c1 = int(round(m(W[pos[ec[1]]][2]) * sr)), int(round(m(W[pos[ec[1] + 1]][2]) * sr)); cf = int(.015 * sr)
        if c1 - c0 > 2 * cf:
            out = np.concatenate([out[:c0], out[c0:c0 + cf] * np.linspace(1, 0, cf) + out[c1:c1 + cf] * np.linspace(0, 1, cf), out[c1 + cf:]])
            done.append(f"cut:{ws[ec[1] + 1]}|after:{ws[ec[1]]}")
    out = out / max(1.0, float(np.abs(out).max()) / .97)
    return out.astype(np.float32), done


