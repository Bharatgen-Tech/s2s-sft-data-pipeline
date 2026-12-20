"""Render dialogues with Fish Audio Drama 3 (served by vllm-omni on :8020): per-persona cloned voice from a LONG same-speaker Svarah reference (<=28 s),
per-turn emotion as a bracketed direction in the text, all turns of all dialogues sent concurrently. Writes turns/*.wav (24 kHz) + timeline.json for reassemble.py.
Usage: python drama3_render.py <dialogue_dir> <out_dir> [--ids 1,2] [--workers 24] [--url http://127.0.0.1:8020]   then: python reassemble.py <out_dir> <out_dir>_v2"""
import sys, os, json, glob, base64, hashlib, argparse, time, urllib.request, urllib.error, io, numpy as np, soundfile as sf
from math import gcd
from scipy.signal import resample_poly
from concurrent.futures import ThreadPoolExecutor
D = "/fsx/speech_data/team_folders/dhruv.patil/insurance_gen"; A = "/fsx/speech_data/DATA2/svarah/svarah/english/test/audios/"
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--ids", default=""); ap.add_argument("--workers", type=int, default=24)
ap.add_argument("--agent-voice", default="", help="voice_id from voice_registry.jsonl used for S2 (the agent) in EVERY dialogue"); ap.add_argument("--customer-voice", default="", help="voice_id from voice_registry.jsonl used for S1 (the customer) in EVERY dialogue"); ap.add_argument("--voice-registry", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_registry.jsonl"))
ap.add_argument("--url", default="http://127.0.0.1:8020"); ap.add_argument("--max-ref-s", type=float, default=28.0); ap.add_argument("--shard", default="0/1", help="i/n: render only dialogues with index %% n == i"); ap.add_argument("--redo", action="store_true", help="re-render dialogues that already have a timeline.json"); ap.add_argument("--chunk-words", type=int, default=50, help="split turns into chunks of <= N words (server caps one generation at ~23 s)"); ap.add_argument("--chunk-gap", type=float, default=0.18); ap.add_argument("--edge-keep", type=float, default=0.08, help="trim silence at the start/end of every generated piece to this many seconds (-1 = off); the dead air at the end of each turn was ~0.45 s and added to pause_ms"); ap.add_argument("--inline-tags", action="store_true", help="treat [emotion] in the text as emotion directions (for the linguist dialogues). OFF by default: in maths/code text, square brackets are not tags"); ap.add_argument("--no-norm", action="store_true", help="send raw text (no spoken-form normalisation)"); ap.add_argument("--pool", default=f"{D}/voice_pool.jsonl"); ap.add_argument("--accent", default="with a clear Indian English accent", help="accent phrase added to every directed turn ( '' = off)"); ap.add_argument("--lexicon", default=f"{D}/pron_lexicon.json"); ap.add_argument("--min-wps", type=float, default=1.9); ap.add_argument("--ref-pause", type=float, default=0.3); ap.add_argument("--ref-keep", type=float, default=0.2); ap.add_argument("--out-pause", type=float, default=0.45); ap.add_argument("--out-keep", type=float, default=0.28); ap.add_argument("--url-file", default="", help="file with Drama 3 server URLs (one per line); re-read every 60 s, each request goes to the least busy live server, so servers can be added/removed while running"); ap.add_argument("--per-server", type=int, default=48, help="with --url-file: requests in flight per server, summed over --procs processes"); ap.add_argument("--procs", type=int, default=1, help="with --url-file: how many renderer processes share the servers"); a = ap.parse_args()
import threading
_UL = threading.Lock(); _UC = threading.Condition(_UL); URLS = [a.url]; LOAD = {}; DOWN = {}; _UT = [0.0]; INF = [0]
def _read_urls():
    try: return [x.strip().rstrip("/") for l in open(a.url_file) for x in l.split("#")[0].split(",") if x.strip()]
    except Exception: return []
def _refresh():
    if not a.url_file or time.time() - _UT[0] < 60: return
    _UT[0] = time.time(); new = _read_urls()
    if new and new != URLS:
        print(f"[servers] {len(URLS)} -> {len(new)}", flush=True); URLS[:] = new; _UC.notify_all()
def _cap(): return max(1, a.per_server * len(URLS) // max(1, a.procs))
def acquire():
    """wait for a free slot (capacity follows the number of servers), then take the least busy live server"""
    with _UC:
        while True:
            _refresh()
            live = [u for u in URLS if DOWN.get(u, 0) < time.time()] or URLS
            if INF[0] < _cap(): break
            _UC.wait(5)
        u = min(live, key=lambda x: LOAD.get(x, 0)); LOAD[u] = LOAD.get(u, 0) + 1; INF[0] += 1; return u
def release(u, bad=False):
    with _UC:
        LOAD[u] = LOAD.get(u, 1) - 1; INF[0] -= 1
        if bad: DOWN[u] = time.time() + 60
        _UC.notify()
if a.url_file:
    _UT[0] = 0; URLS[:] = _read_urls() or [a.url]; print(f"[servers] {len(URLS)} from {a.url_file}", flush=True)
DIRECT = {"calm": "calm, reassuring", "reassuring": "calm, reassuring", "serious": "serious, firm", "assertive": "serious, firm", "determined": "serious, firm", "tense": "serious, tense", "analytical": "serious, measured",
          "angry": "angry, frustrated", "impatient": "impatient, annoyed", "frustrated": "frustrated", "annoyed": "annoyed", "concerned": "worried, concerned", "worried": "worried, concerned", "sympathetic": "warm, sympathetic",
          "sad": "sad, upset", "embarrassed": "embarrassed, hesitant", "happy": "happy", "grateful": "warm, grateful", "amused": "amused", "excited": "excited", "proud": "proud", "confused": "confused", "curious": "curious", "satisfied": "satisfied, content", "empathetic": "warm, empathetic", "relieved": "relieved", "anxious": "anxious, worried", "surprised": "surprised"}
def tighten(w, sr, max_pause, keep, thr_rel=0.03, fr=0.01):
    """shorten silent runs inside speech that are longer than max_pause to `keep` seconds (leading/trailing silence untouched; 15 ms fades at the joins)"""
    n = int(fr * sr); m = len(w) // n; e = np.array([np.sqrt(np.mean(w[i * n:(i + 1) * n] ** 2)) for i in range(m)]); mx = max(e.max(), 1e-6); thr = min(max(thr_rel * mx, 4 * np.percentile(e, 20)), 0.06 * mx); sil = e < thr   # adaptive: a drifting noise floor inside a long model-made gap (seen: 13 s) is still silence
    idx = np.where(~sil)[0]
    if len(idx) < 2: return w
    a0, a1 = idx[0], idx[-1]; out = [w[:a0 * n]]; i = a0; f = int(.015 * sr)
    while i <= a1:
        j = i
        while j <= a1 and sil[j] == sil[i]: j += 1
        seg = w[i * n:j * n].copy()
        if sil[i] and (j - i) * fr > max_pause:
            h = int(keep * sr / 2); seg = np.concatenate([seg[:h], seg[-h:]]); seg[:f] *= np.linspace(0, 1, f)[:0] if False else 1
        out.append(seg); i = j
    out.append(w[(a1 + 1) * n:]); return np.concatenate(out)
def band(age): return "18-30" if age < 30 else "30-45" if age < 46 else "45-60" if age < 60 else "60+"
_bank = {x["ref_id"]: x for x in json.load(open(f"{D}/ref_bank_spont.json"))}
def wps(r): b = _bank.get(r["ref_id"], r); return len(b["ref_text"].split()) / b["duration"]
personas = [r for r in (json.loads(l) for l in open(a.pool)) if wps(r) >= a.min_wps]      # drop slow-talking references (the clone copies the pace)
print("voices kept:", [(r["ref_id"], r["gender"][0], round(wps(r), 2)) for r in personas], flush=True)
def pick_ref(p, taken):
    c = [r for r in personas if r["gender"] == p["gender"] and r["ref_id"] not in taken]; near = [r for r in c if r["age_group"] == band(p["age"])] or c
    return near[int(hashlib.md5(p["name"].encode()).hexdigest(), 16) % len(near)]
_meta = None
def long_ref(ref):
    """concatenate same-speaker chunks (same file prefix) up to max_ref_s; cached in drama3_refs/"""
    global _meta
    cw, cj = f"{D}/drama3_refs_tight/{ref['ref_id']}.wav", f"{D}/drama3_refs_tight/{ref['ref_id']}.json"
    if os.path.exists(cw): return cw, json.load(open(cj))["text"]
    os.makedirs(f"{D}/drama3_refs_tight", exist_ok=True)
    if _meta is None:
        import pyarrow.parquet as pq; _meta = pq.read_table("/fsx/speech_data/DATA2/svarah/svarah.parquet", columns=["filename", "text"]).to_pandas()
    pre = os.path.basename(ref["audio_path"]).split("_chunk_")[0]; m = _meta[_meta.filename.astype(str).str.contains(pre, regex=False)].copy(); m["fn"] = m.filename.astype(str).str.split("/").str[-1]
    m["k"] = m.fn.str.extract(r"chunk_(\d+)")[0].astype(int); m = m.sort_values("k")
    first = os.path.basename(ref["audio_path"]); order = [first] + [f for f in m.fn if f != first]; ws, tx, tot, sr = [], [], 0.0, None
    for fn in order:
        w, sr = sf.read(A + fn); w = w.mean(1) if w.ndim > 1 else w
        if tot + len(w) / sr + .25 > a.max_ref_s and ws: break
        ws += [w, np.zeros(int(.25 * sr))]; tx.append(str(m[m.fn == fn].text.iloc[0]).strip()); tot += len(w) / sr + .25
    sf.write(cw, tighten(np.concatenate(ws), sr, a.ref_pause, a.ref_keep), sr); json.dump(dict(text=" ".join(tx), dur=round(tot, 1), n=len(tx)), open(cj, "w")); return cw, " ".join(tx)
def to24(wav_bytes):
    w, sr = sf.read(io.BytesIO(wav_bytes)); w = w.mean(1) if w.ndim > 1 else w; g = gcd(24000, sr); return resample_poly(w, 24000 // g, sr // g).astype(np.float32)
def level(w, target=0.06, peak=0.9):
    w = w * (target / (float(np.sqrt(np.mean(w ** 2))) + 1e-9)); m = float(np.abs(w).max()); return w * (peak / m) if m > peak else w
recs = [json.load(open(f)) for f in sorted(glob.glob(f"{a.src}/s*.json"))]; recs = [r for r in recs if r.get("ok") and (not a.ids or str(r["id"]) in a.ids.split(","))]
_si, _sn = map(int, a.shard.split("/")); recs = [r for k, r in enumerate(recs) if k % _sn == _si]
if not a.redo: recs = [r for r in recs if not os.path.exists(f"{a.out}/s{r['id']:03d}/timeline.json")]        # resume: skip finished dialogues
print(f"shard {a.shard}: {len(recs)} dialogues to render", flush=True)
if not recs: sys.exit(0)
FIX = {"S1": [], "S2": []}      # lists: one voice, or a comma-separated pool (a dialogue gets one of them, chosen by a hash of its id)
REG = {x["voice_id"]: x for x in (json.loads(l) for l in open(a.voice_registry))} if os.path.exists(a.voice_registry) else {}
def mkvoice(vid):
    v = REG[vid]; return dict(ref_id=vid, gender=v["gender"], age_group=v["age_group"], accent=v["accent"], audio_path=v["audio_path"], ref_text=v["ref_text"], fixed=True)
if a.agent_voice or a.customer_voice:
    for sp, vid in (("S2", a.agent_voice), ("S1", a.customer_voice)):
        for vid in dict.fromkeys(x.strip() for x in vid.split(",") if x.strip()):
            if vid not in REG: sys.exit(f"unknown voice '{vid}' (see: python3 dialogues_to_audio.py --list-voices)")
            v = REG[vid]; FIX[sp].append(dict(ref_id=vid, gender=v["gender"], age_group=v["age_group"], accent=v["accent"], audio_path=v["audio_path"], ref_text=v["ref_text"], fixed=True))
    print("fixed voices:", {k: [x["ref_id"] for x in v] for k, v in FIX.items()}, flush=True)
def choose(sp, r, avoid=()):
    ov = (r.get("fixed_voices") or {}).get(sp)          # a dialogue may carry its own voice (used by dialogues_to_audio --variants)
    if ov:
        if ov not in REG: sys.exit(f"unknown voice '{ov}' in dialogue {r['id']}")
        return mkvoice(ov)
    pool = [x for x in FIX[sp] if x["ref_id"] not in avoid] or FIX[sp]
    return pool[int(hashlib.md5(f"{r['id']}{sp}".encode()).hexdigest(), 16) % len(pool)] if pool else None
jobs = []
for r in recs:
    r1 = choose("S1", r) or pick_ref(r["advisor"], set()); r2 = choose("S2", r, {r1["ref_id"]}) or pick_ref(r["customer"], {r1["ref_id"]}); refs = {"S1": r1, "S2": r2}; b64 = {}
    for sp, rf in refs.items():
        p, t = (rf["audio_path"], rf["ref_text"]) if rf.get("fixed") else long_ref(rf); b64[sp] = ("data:audio/wav;base64," + base64.b64encode(open(p, "rb").read()).decode(), t)
    jobs.append(dict(r=r, refs=refs, b64=b64))
print(f"prepared {len(jobs)} dialogues", flush=True)
import re
LEX = json.load(open(a.lexicon)) if a.lexicon and os.path.exists(a.lexicon) else {}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from speech_norm import normalise
def respell(t):
    if not a.no_norm: t = normalise(t)
    for w, r in LEX.items(): t = re.sub(r"\b" + re.escape(w) + r"\b", r, t)
    return t
def direction(emo):
    parts = [x for x in (DIRECT.get(emo), a.accent) if x]; return ", ".join(parts)
def split_text(t, n):
    """chunks of <= n words at sentence boundaries (then commas/semicolons, then hard word splits): the server caps one generation at ~23 s"""
    out, cur = [], []
    def flush():
        nonlocal cur
        if cur: out.append(" ".join(cur)); cur = []
    for s in re.split(r"(?<=[.!?:;])\s+", t):
        for piece in ([s] if len(s.split()) <= n else re.split(r"(?<=,)\s+", s)):
            ws = piece.split()
            while len(ws) > n: flush(); out.append(" ".join(ws[:n])); ws = ws[n:]
            if len(cur) + len(ws) > n: flush()
            cur += ws
    flush(); return out or [t]
def trim_edges(w, sr, keep):
    if keep < 0: return w
    n = int(.01 * sr); m = len(w) // n
    if m < 3: return w
    e = np.sqrt((w[:m * n].reshape(m, n) ** 2).mean(1)); idx = np.where(e > 0.03 * e.max())[0]
    if not len(idx): return w
    k = int(keep * sr); return w[max(idx[0] * n - k, 0): min((idx[-1] + 1) * n + k, len(w))]
TAGRX = re.compile(r"\[([A-Za-z][A-Za-z ,'-]{0,200})\]")
def expand_tags(t):
    """inline emotion tags in the text, e.g. '[surprised] One thousand rupees? [worried] That sounds like a lot.' -> Drama 3 directions (mapped through DIRECT, accent appended)"""
    if not a.inline_tags: return t
    def f(m):
        parts = [x.strip().lower() for x in m.group(1).split(",") if x.strip()]
        if a.accent and a.accent in " ".join(parts): return m.group(0)               # already expanded
        words = [w.strip() for x in parts for w in DIRECT.get(x, x).split(",")]
        if os.environ.get("TAGMODE") == "exact": return "".join("[" + x + "]" for x in dict.fromkeys(parts))       # documented Fish tags exactly as written, one bracket each, no DIRECT expansion, no accent inside
        if os.environ.get("TAGMODE") == "separate" and a.accent: return "[" + ", ".join(dict.fromkeys(words)) + "][" + a.accent + "]"          # test: accent as its own bracket next to the tag
        return "[" + ", ".join(dict.fromkeys(words + ([a.accent] if a.accent else []))) + "]"
    return TAGRX.sub(f, t)
import math
QC_TRIES = int(os.environ.get("QC_TRIES", "4")); QC_MIN = float(os.environ.get("QC_MIN_WPS", "1.4")); QC_MAX = float(os.environ.get("QC_MAX_WPS", "4.9"))
QC_LOG = os.environ.get("QC_LOG", "/tmp/drama3_qc.log")
def _qc(text, w):
    """words/second of the rendered chunk; normal speech here is 1.7-4.8 (p0.1-p99.9). Far above = words skipped, far below = loop/extra speech."""
    n = len(re.sub(r"\[[^\]]*\]", "", text).split()); d = len(w) / 24000
    if n < 6 or d <= 0: return True, 0.0
    r = n / d; return QC_MIN <= r <= QC_MAX, r
def post(text, j, sp):
    body = json.dumps({"model": "fishaudio/drama-3", "input": text, "voice": "default", "ref_audio": j["b64"][sp][0], "ref_text": j["b64"][sp][1], "response_format": "wav", "max_new_tokens": 1000}).encode()
    err = None; best = None
    for t in range(QC_TRIES):
        u = acquire(); bad = False
        try: raw = urllib.request.urlopen(urllib.request.Request(u + "/v1/audio/speech", body, {"Content-Type": "application/json"}), timeout=900).read()
        except Exception as e:
            err = e; bad = isinstance(e, (ConnectionError, OSError)) and not isinstance(e, urllib.error.HTTPError); release(u, bad); time.sleep(2); continue
        release(u)
        try: w = trim_edges(tighten(to24(raw), 24000, a.out_pause, a.out_keep), 24000, a.edge_keep)
        except Exception as e: err = e; continue
        ok, r = _qc(text, w)
        if ok: return w
        sc = abs(math.log(r / 2.9)) if r > 0 else 9.0
        if best is None or sc < best[0]: best = (sc, w)
        try: open(QC_LOG, "a").write(f"{time.strftime('%H:%M:%S')} try{t+1} wps={r:.2f} {'GAVE_UP' if t == QC_TRIES - 1 else 'retry'} | {text[:70]!r}\n")
        except Exception: pass
    if best: return best[1]
    raise err
def plan(item):
    j, i, u = item; sp = u["speaker"]; d = direction(u["emotion"]) if len(u["text"].split()) >= 3 else None; body = expand_tags(respell(u["text"]))
    if os.environ.get("TAGMODE") == "exact":                  # accent once, as its own bracket at the start of every request; the active stacked tags carry over when a turn is split
        acc = f"[{a.accent}]" if a.accent else ""; cur = ""; out = []
        for c in split_text(body, a.chunk_words):
            m = re.match(r"\s*((?:\[[^\]]+\])+)", c)
            if m: cur = m.group(1)
            elif cur: c = cur + " " + c
            runs = re.findall(r"(?:\[[^\]]+\])+", c)
            if runs: cur = runs[-1]
            out.append((j, sp, acc + c))
        return out, acc + body
    pre = f"[{d}] " if d and not (a.inline_tags and TAGRX.match(body.lstrip())) else ""; body = pre + body; cur = None; out = []
    for c in split_text(body, a.chunk_words):
        if a.inline_tags and not TAGRX.match(c.lstrip()) and cur: c = cur + " " + c                      # keep the active direction when a long turn is split
        tg = [m.group(0) for m in TAGRX.finditer(c)] if a.inline_tags else []
        if tg: cur = tg[-1]
        out.append((j, sp, c))
    return out, body
items = [(j, i, u) for j in jobs for i, u in enumerate(j["r"]["utterances"])]; T = time.time()
plans = [plan(it) for it in items]; flat = [c for ch, _ in plans for c in ch]
def run_chunk(c): return post(c[2], c[0], c[1])
with ThreadPoolExecutor(max(a.workers, 4096) if a.url_file else a.workers) as ex: audio = list(ex.map(run_chunk, flat))
res = []; q = 0; gap = np.zeros(int(a.chunk_gap * 24000), np.float32)
for ch, sent in plans:
    parts = audio[q:q + len(ch)]; q += len(ch); w = parts[0] if len(parts) == 1 else np.concatenate([x for p in parts for x in (p, gap)][:-1]); res.append((level(w), sent))
wall = time.time() - T; k = 0; tot = 0.0
for j in jobs:
    r = j["r"]; d = f"{a.out}/s{r['id']:03d}"; os.makedirs(f"{d}/turns", exist_ok=True); tl = []
    for i, u in enumerate(r["utterances"]):
        w, sent = res[k]; k += 1; sf.write(f"{d}/turns/turn{i:02d}.wav", w, 24000); tl.append({**u, "text_sent": sent, "delivery": "drama3:" + (DIRECT.get(u["emotion"]) or "none"), "persona_ref": j["refs"][u["speaker"]]["ref_id"]})
    dur = sum(len(sf.read(f"{d}/turns/turn{i:02d}.wav")[0]) for i in range(len(tl))) / 24000; tot += dur
    json.dump(dict(id=r["id"], policy_id=r["policy_id"], intent=r["intent"], arc=r["arc"], advisor=r["advisor"], customer=r["customer"],
                   refs={sp: dict(ref_id=j["refs"][sp]["ref_id"], gender=j["refs"][sp]["gender"], age_group=j["refs"][sp]["age_group"], accent=j["refs"][sp]["accent"]) for sp in j["refs"]},
                   duration_s=round(dur, 1), timeline=tl), open(f"{d}/timeline.json", "w"), ensure_ascii=False, indent=1)
    print(f"s{r['id']:03d}: {len(tl)} turns, S1={j['refs']['S1']['ref_id']} S2={j['refs']['S2']['ref_id']} refs {j['b64']['S1'][1][:0]}", flush=True)
print(f"DONE {len(items)} turns in {wall:.0f}s | speech {tot / 60:.1f} min ({tot / wall:.1f}x real-time on speech seconds)", flush=True)
