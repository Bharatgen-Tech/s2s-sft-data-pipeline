"""Turn kept interruptions into real barge-ins. The interrupted line is voiced with a few more words so it is still mid-flow at the cut;
Whisper finds the end of the cut word; the line keeps going 0.3-0.45 s past it and stops mid-word (field barge_tail); the interrupter's line
is re-voiced as cutting in. relayout.py then starts the interrupter exactly at the cut.
Usage: python barge.py <script.json> <in_dir> <voice_registry.jsonl> <out_dir> --seed k [--url URL]"""
import sys, os, re, json, base64, io, random, urllib.request, numpy as np, soundfile as sf, noisereduce as nr
from math import gcd
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
scr, ind, reg, out = sys.argv[1:5]; url = sys.argv[sys.argv.index("--url") + 1] if "--url" in sys.argv else "http://127.0.0.1:8023"
seed = int(sys.argv[sys.argv.index("--seed") + 1]); S = json.load(open(scr)); R = {x["voice_id"]: x for x in map(json.loads, open(reg))}; SR = 24000
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "render3.py")).read()
exec(src[src.index("ACC = "):src.index("def chunks")])
t = json.load(open(f"{ind}/timeline.json")); w, _ = sf.read(f"{ind}/dialogue_stereo.wav"); ch = {t["channels"]["left"]: 0, t["channels"]["right"]: 1}
T = t["timeline"]; turns = [x for x in T if x["kind"] == "turn"]; bcs = [x for x in T if x["kind"] == "backchannel"]
cut = lambda x: w[int(x["start"] * SR):int(x["end"] * SR), ch[x["speaker"]]].astype(np.float32)
body = lambda x: re.sub(r"\[[^\]]*\]", "", x).replace(" / ", " ").strip()
def cut_off(x): s = body(x["text"]).rstrip(); return s.endswith(("—", "-", "–")) or (s and s[-1] not in ".!?\"'”’)")
# same choice of kept interruptions as relayout.py
cand = [i for i, x in enumerate(turns) if i and x.get("interrupt") and turns[i - 1]["speaker"] != x["speaker"] and cut_off(turns[i - 1])]
dur_min = (turns[-1]["end"] - turns[0]["start"]) / 60; cap = max(1, round(dur_min * float(os.environ.get("INT_PER_MIN", "4"))))
keep = sorted(set(cand[round(j * len(cand) / cap + len(cand) / cap / 2) % len(cand)] for j in range(min(cap, len(cand))))) if cand else []
if cap >= len(cand): keep = type(keep)(cand)
def chat(m):
    b = json.dumps(dict(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": m}], reasoning_effort="low", max_tokens=800, temperature=0.4)).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(random.choice(os.environ.get("LLM_URLS", "http://localhost:8000/v1/chat/completions").split(",")), b, {"Content-Type": "application/json"}), timeout=300))["choices"][0]["message"]["content"].strip()
snap = os.environ.get("WHISPER_DIR") or sorted(__import__("glob").glob("/fsx/speech_data/team_folders/dhruv.patil/hf_cache/hub/models--Systran--faster-whisper-large-v3/snapshots/*"))[-1]
class _Remote:   # 24 Dec 2026: ASR_URL set -> the node's GPU large-v3 service (asr_server.py) instead of a CPU copy per process
    class _O:
        def __init__(s, **k): s.__dict__.update(k)
    def transcribe(s, audio, language="en", word_timestamps=False):
        import time as _t
        b = np.ascontiguousarray(audio, dtype=np.float32).tobytes(); e = None
        for k in range(8):
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(os.environ["ASR_URL"].rstrip("/") + f"/transcribe?wt={int(bool(word_timestamps))}", b, {"Content-Type": "application/octet-stream"}), timeout=300))
                return [s._O(text=g["text"], words=[s._O(word=w[0], start=w[1], end=w[2], probability=w[3]) for w in g["words"]]) for g in r], None
            except Exception as x: e = x; _t.sleep(1 + k)
        raise RuntimeError(f"asr service failed: {e}")
asr = _Remote() if os.environ.get("ASR_URL") else WhisperModel(snap, device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("ASR_THREADS", "4")))
rr = random.Random(seed)
hz16 = lambda z: resample_poly(z, 2, 3).astype(np.float32)   # Whisper wants 16 kHz; feeding 24 kHz made every word time 1.5x too late
new = {}
for i in keep:
    a, b = turns[i - 1], turns[i]; ua, ub = S["utterances"][i - 1], S["utterances"][i]
    if os.environ.get("HESITATE") == "1" and body(ua["text"]).rstrip().endswith(("…", "...")):   # off: it said the last word twice   # trailing off: "…and maybe…" (thinking pause) "maybe—" and the other cuts in on the restart
        stem = re.sub(r"[\s…\.]+$", "", body(ua["text"])); last = stem.split()[-1].strip(",")
        more = chat(f"This spoken line trails off while the speaker thinks: \"{stem}…\". Write only the next 5 to 8 words they would say after that, continuing the thought. No quotes.").strip(' "“”.…')
        mw = more.split()
        while mw and mw[0].lower().strip(",.!?") == last.lower(): mw = mw[1:]
        w1 = cut(a); w2, _ = tts(ua["sp"], f"{last} {' '.join(mw)}", ua["emo"])
        ws = [x for sg in asr.transcribe(w2, language="en", word_timestamps=True)[0] for x in sg.words]
        e1 = ws[0].end if ws else 0.4; tail = rr.uniform(0.25, 0.4); w2 = w2[:min(int((e1 + tail) * SR), len(w2))].copy(); f = int(0.04 * SR); w2[-f:] *= np.linspace(1, 0, f)
        gap = rr.uniform(0.45, 0.75); wa = np.concatenate([w1, np.zeros(int(gap * SR), np.float32), w2])
        lead = re.match(r"\s*\[[^\]]*\]\s*", ub["text"]); tb = ub["text"] if lead else "[cutting in, eager, a little louder] " + ub["text"]
        wb, sb = tts(ub["sp"], tb, ub["emo"])
        new[i - 1] = dict(wav=wa, text=f"{body(ua['text'])} {last} {' '.join(mw)}", barge_tail=round(len(w2) / SR - e1, 3)); new[i] = dict(wav=wb * 1.15, text=sb)
        print(f"  hesitate {i}: …{stem[-25:]}… ({gap:.2f}s) {last}— [{' '.join(mw)}] | {body(ub['text'])[:30]}"); continue
    stem = re.sub(r"[\s—–\-….]+$", "", body(ua["text"]))
    more = chat(f"This spoken line is cut off: \"{stem}…\". Write only the next 5 to 8 words the speaker would have said, continuing naturally. No quotes.").strip(' "“”.…')
    sw = [x.lower().strip(",.!?") for x in stem.split()]; mw = more.split()
    while mw and any(mw[:n] and [x.lower().strip(",.!?") for x in mw[:n]] == sw[-n:] for n in (1, 2, 3)):   # drop words that repeat the end of the stem ("maybe maybe")
        n = next(n for n in (3, 2, 1) if [x.lower().strip(",.!?") for x in mw[:n]] == sw[-n:]); mw = mw[n:]
    more = " ".join(mw) or "you know"
    # find where the written line stops by matching words (counting them fails: "five hundred ninety-nine" is heard as "599")
    import difflib
    tk = lambda z: re.findall(r"[a-z']+|\d+", z.lower().replace("’", "'")); A = tk(stem); B2 = tk(more); full = A + B2
    for attempt in range(4):
        wa, _ = tts(ua["sp"], f"{stem} {more}", ua["emo"])
        words = [x for s in asr.transcribe(hz16(wa), language="en", word_timestamps=True)[0] for x in s.words]
        H = [(z, x) for x in words for z in tk(x.word)]; at = {}
        for m in difflib.SequenceMatcher(None, full, [z for z, _ in H], autojunk=False).get_matching_blocks():
            for q in range(m.size): at[m.a + q] = H[m.b + q][1]
        last = [p for p in range(max(0, len(A) - 3), len(A)) if p in at]; nxt = [p for p in range(len(A), len(full)) if p in at]
        end = at[len(A) - 1].end if len(A) - 1 in at else at[nxt[0]].start if nxt and nxt[0] == len(A) else at[last[-1]].end + 0.2 if last else None
        if end is not None and len(wa) / SR - end > 0.7: break
        more = chat(f"This spoken line is cut off: \"{stem}…\". Write only the next 7 to 10 words the speaker would have said, continuing naturally. No quotes.").strip(' "“”.…'); mw = more.split()
        while mw and tk(mw[0]) == A[-1:]: mw = mw[1:]
        more = " ".join(mw); B2 = tk(more); full = A + B2
    else: raise RuntimeError(f"cut point not found: {stem[-40:]}")
    tail = rr.uniform(0.35, 0.55); k = min(int((end + tail) * SR), len(wa)); wa = wa[:k].copy(); f = int(0.04 * SR); wa[-f:] *= np.linspace(1, 0, f)
    hd = [z for s in asr.transcribe(hz16(wa), language="en")[0] for z in tk(s.text)]; sm = difflib.SequenceMatcher(None, full, hd, autojunk=False)
    extra = sum(1 for m in sm.get_matching_blocks() for q in range(m.size) if m.a + q >= len(A) + 3)
    if extra: raise RuntimeError(f"speaker still finishes the sentence: {' '.join(hd[-8:])}")
    lead = re.match(r"\s*\[[^\]]*\]\s*", ub["text"]); tb = ub["text"] if lead else "[cutting in, eager, a little louder] " + ub["text"]
    wb, sb = tts(ub["sp"], tb, ub["emo"])
    new[i - 1] = dict(wav=wa, text=f"{stem} {more}", barge_tail=round(len(wa) / SR - end, 3)); new[i] = dict(wav=wb * 1.15, text=sb)
    print(f"  barge-in {i}: …{stem[-30:]} [{more}] cut {round(end, 2)}s + {round(tail, 2)}s | {body(ub['text'])[:30]}")
segs = []; shift = 0.0; host = {}
for b in bcs:
    h = [x for x in turns if x["speaker"] != b["speaker"] and x["start"] - 0.05 <= b["start"] <= x["end"] + 0.3]
    if h: host[id(b)] = (turns.index(h[-1]), b["start"] - h[-1]["start"])
starts = []
for i, x in enumerate(turns):
    a = new[i]["wav"] if i in new else cut(x); st = x["start"] + shift; shift += len(a) / SR - (x["end"] - x["start"]); starts.append(st)
    y = dict(x, start=round(st, 3), end=round(st + len(a) / SR, 3), wav=a)
    if i in new: y["text"] = new[i]["text"]; y.update({k: v for k, v in new[i].items() if k == "barge_tail"})
    segs.append(y)
for b in bcs:
    if id(b) in host: k, off = host[id(b)]; a = cut(b); segs.append(dict(b, start=round(starts[k] + off, 3), end=round(starts[k] + off + len(a) / SR, 3), wav=a))
L = max(x["end"] for x in segs) + 0.3; st2 = np.zeros((int(L * SR) + 1, 2), np.float32)
for x in segs: a0 = int(x["start"] * SR); st2[a0:a0 + len(x["wav"]), ch[x["speaker"]]] += x["wav"]
st2 *= 0.9 / max(np.abs(st2).max(), 1e-6); os.makedirs(out, exist_ok=True)
sf.write(f"{out}/dialogue_stereo.wav", st2, SR); sf.write(f"{out}/dialogue_mono.wav", st2.mean(1), SR)
json.dump(dict(t, duration_s=round(L, 2), timeline=[{k: v for k, v in x.items() if k != "wav"} for x in sorted(segs, key=lambda x: x["start"])]), open(f"{out}/timeline.json", "w"), indent=1, ensure_ascii=False)
print("done", len(keep), "barge-ins")
