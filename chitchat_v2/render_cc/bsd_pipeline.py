"""Behavior-SD -> Indian English duplex dialogues, end to end, resumable. Runs inside a python:3.12 container on the node.
  text : gen3 outputs  -> render scripts (voices, backchannels chosen + anchored, conversation-level emotions)
  audio: render scripts -> two-channel audio (render3 -> barge -> relayout -> denoise), saved as FLAC + timeline + script
Usage:
  python bsd_pipeline.py text  --gen G --scripts S --pace pace_all.json --workers 64     (env LLM_URLS=url1,url2,...)
  python bsd_pipeline.py audio --scripts S --audio A --registry voice_registry.jsonl --servers drama3_servers.txt --per-server 4
Both modes poll for new input until a file DONE appears in their input dir and nothing is left."""
import sys, os, re, json, glob, time, random, threading, subprocess, collections, tempfile, traceback, argparse
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("--gen"); ap.add_argument("--scripts"); ap.add_argument("--audio"); ap.add_argument("--pace")
ap.add_argument("--registry"); ap.add_argument("--servers"); ap.add_argument("--workers", type=int, default=64); ap.add_argument("--per-server", type=int, default=4); ap.add_argument("--shard", default="0/1")
a = ap.parse_args(); PY = sys.executable
def log(*x): print(time.strftime("%H:%M:%S"), *x, flush=True)
def run(cmd, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(env or {})})
    if r.returncode: raise RuntimeError(f"{os.path.basename(cmd[1])} failed: {(r.stderr or r.stdout)[-600:]}")
    return r.stdout

# ---------------- text ----------------
REGION_ACC = {"North": ["hindi", "dogri", "kashmiri", "maithili", "sindhi"], "Punjabi/Sikh": ["punjabi", "dogri", "hindi"], "Gujarati/Marathi": ["gujarati", "marathi", "konkani"],
              "Bengali/Odia/East": ["bengali", "odia", "maithili"], "Tamil": ["tamil"], "Telugu/Kannada": ["telugu", "kannada"], "Malayali": ["malayalam"],
              "Muslim": ["urdu", "hindi", "kashmiri"], "Christian/Goan": ["konkani", "malayalam", "other"], "Northeast": ["bodo", "bengali"]}
LAUGH = re.compile(r"\[laugh\w*\]|</?laughter>|\(laugh\w*\)", re.I); VLOCK = threading.Lock(); vused = collections.Counter()
def pick_voice(gender, region, avoid):
    # natural pace 2.3-2.8 words/s (never faster than the approved demo voices); prefer the region's accents,
    # but only voices not already used more than ~20% above the average, so no single voice dominates the set
    P = [v for v in PACE if v["g"] == gender and v["ds"] in ("SIES", "Svarah") and 2.3 <= v["wps"] <= 2.8 and v["id"] != avoid]
    with VLOCK:
        cap = 1.2 * sum(vused[v["id"]] for v in P) / len(P) + 5
        best = [v for v in P if v["acc"] in REGION_ACC.get(region, []) and vused[v["id"]] <= cap] or P
        m = min(vused[v["id"]] for v in best); v = random.choice([v for v in best if vused[v["id"]] == m]); vused[v["id"]] += 1
    return v
def make_script(g):
    rw, plan = g["rewrite"], g["plan"]; spk = {}; prev = None
    for s in rw["speakers"]:
        v = pick_voice(s["gender"], plan["speakers"].get(s["was"], {}).get("region", ""), prev); prev = v["id"]
        spk[s["name"]] = dict(was=s["was"], gender=s["gender"], voice=v["id"], wps=v["wps"], accent=v["acc"])
    U = []
    for u in rw["utterances"]:
        t = u["text"]; laugh = bool(LAUGH.search(t)); t = re.sub(r"\s+", " ", LAUGH.sub(" ", t)).strip()
        if not t: t = "Haha, yes!"
        U.append(dict(sp=u["speaker"], emo=u.get("emotion") or "neutral", interrupt=bool(u.get("interrupts")), text=("[laughing] " if laugh else "") + t,
                      bc=[dict(text=b.get("text", "Mm."), emo=b.get("emotion") or "neutral") for b in u.get("backchannels", [])]))
    return dict(source=g["source"]["file"], narrative=rw["narrative"], code_switch=plan["code_switch"], city=plan.get("setting_city"), speakers=spk, utterances=U)
def drop_question_bcs(S, B):
    for i, u in enumerate(S["utterances"]):
        t = re.sub(r"\[[^\]]*\]", "", u["text"]).strip(); keep = []
        for z in B["bc"][i]:
            if "after" not in z: continue
            j = t.lower().find(z["after"].lower())
            if j < 0: continue
            rest = t[j + len(z["after"]):]; m = re.search(r"[.!?…]", rest)
            if (m and m.group(0) == "?") or (not m and t.rstrip().endswith("?")) or rest.lstrip().startswith(("or…", "or...")): continue
            keep.append(z)
        B["bc"][i] = keep
def text_one(f):
    for t in range(3):
        try: return text_once(f)
        except Exception:
            if t == 2: raise
def text_once(f):
    k = os.path.basename(f)[:-5]; out = f"{a.scripts}/{k}.json"
    if os.path.exists(out): return "skip"
    g = json.load(open(f))
    if [e for e in g.get("problems_left", []) if "speaker" in e or "need" in e]: return "bad"
    with tempfile.TemporaryDirectory() as td:
        S = make_script(g); sp = f"{td}/s.json"; json.dump(S, open(sp, "w"), ensure_ascii=False)
        run([PY, "-I", f"{H}/bc_llm.py", sp, S["code_switch"], f"{td}/bc.json", "--url", os.environ["LLM_URLS"]])
        run([PY, "-I", f"{H}/anchor_llm.py", sp, f"{td}/bc.json"])
        run([PY, "-I", f"{H}/emo_llm.py", sp, f"{td}/emo.json"])
        B = json.load(open(f"{td}/bc.json")); drop_question_bcs(S, B); E = json.load(open(f"{td}/emo.json"))["emo"]
    for u, e, b in zip(S["utterances"], E, B["bc"]):
        u["emo"] = f"{e['emotion']}|{e['level']}"; u["bc"] = [dict(text=z["text"], emo=z["tone"], after=z["after"]) for z in b]
    json.dump(S, open(out + ".tmp", "w"), indent=1, ensure_ascii=False); os.replace(out + ".tmp", out); return "ok"

# ---------------- audio ----------------
def audio_one(sp, url):
    for t in range(2):
        try: return audio_once(sp, url)
        except Exception:
            if t == 1: raise
def audio_once(sp, url):
    k = os.path.basename(sp)[:-5]; od = f"{a.audio}/{k[:4]}/{k}"
    if os.path.exists(f"{od}/timeline.json"): return "skip"
    S = json.load(open(sp)); seed = str(int(k) % 1000)
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR", "/tmp")) as td:
        run([PY, "-I", f"{H}/render3.py", sp, S["source"], a.registry, f"{td}/r", "--url", url])
        run([PY, "-I", f"{H}/barge.py", sp, f"{td}/r", a.registry, f"{td}/b", "--seed", seed, "--url", url])
        run([PY, "-I", f"{H}/relayout.py", f"{td}/b", f"{td}/l", "--seed", seed])
        run([PY, "-I", f"{H}/denoise_full.py", f"{td}/l", f"{td}/d", "1.0"])
        import soundfile as sf
        w, sr = sf.read(f"{td}/d/dialogue_stereo.wav"); os.makedirs(od, exist_ok=True)
        sf.write(f"{od}/dialogue_stereo.flac", w, sr, subtype="PCM_16")
        t = json.load(open(f"{td}/d/timeline.json"))
        for e in t["timeline"]:  # move the voice direction out of the spoken text
            tags = re.findall(r"\[([^\]]*accent[^\]]*)\]", e.get("text", ""))
            if tags: e["direction"] = tags[0]; e["text"] = re.sub(r"\s*(?:/\s*)?\[[^\]]*accent[^\]]*\]\s*", " ", e["text"]).strip()
        json.dump(t, open(f"{od}/timeline.json.tmp", "w"), indent=1, ensure_ascii=False)
        json.dump(S, open(f"{od}/script.json", "w"), indent=1, ensure_ascii=False); os.replace(f"{od}/timeline.json.tmp", f"{od}/timeline.json")
    return round(t["duration_s"], 1)

def loop(inputs, fn, workers, done_flag, assign=None):
    seen = set(); stats = collections.Counter(); hours = [0.0]; t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        futs = {}
        while True:
            new = [p for p in sorted(inputs()) if p not in seen]
            for p in new:
                seen.add(p); futs[ex.submit(fn, p, *(assign(p),) if assign else ())] = p
            for fu in [f for f in futs if f.done()]:
                p = futs.pop(fu)
                try:
                    r = fu.result(); stats["ok" if isinstance(r, float) or r == "ok" else r] += 1
                    if isinstance(r, float): hours[0] += r / 3600
                except Exception as e: stats["error"] += 1; log("ERR", os.path.basename(p), str(e)[:400])
            n = sum(stats.values())
            if n and n % 50 == 0 or not futs: log(dict(stats), f"{hours[0]:.1f} h audio" if hours[0] else "", f"{n / max(time.time() - t0, 1) * 3600:.0f}/h", "in flight", len(futs))
            if not futs and os.path.exists(done_flag) and not [p for p in inputs() if p not in seen]: break
            time.sleep(30 if not new else 5)
    log("FINISHED", dict(stats))

if a.mode == "text":
    PACE = json.load(open(a.pace)); os.makedirs(a.scripts, exist_ok=True)
    for f in glob.glob(f"{a.scripts}/*.json"):  # count voices already given out, so the balance holds across restarts
        try: vused.update(s["voice"] for s in json.load(open(f))["speakers"].values())
        except Exception: pass
    log("voice counts seeded from", sum(vused.values()), "speakers")
    loop(lambda: glob.glob(f"{a.gen}/*.json"), text_one, a.workers, f"{a.gen}/DONE")
    open(f"{a.scripts}/DONE", "w").close()
else:
    os.makedirs(a.audio, exist_ok=True); urls = [l.strip() for l in open(a.servers) if l.strip()]; rr = [0]
    def assign(p): rr[0] += 1; return urls[rr[0] % len(urls)]
    SK, SN = map(int, a.shard.split("/"))
    loop(lambda: [p for p in glob.glob(f"{a.scripts}/*.json") if int(os.path.basename(p)[:-5]) % SN == SK], audio_one, len(urls) * a.per_server, f"{a.scripts}/DONE", assign)
