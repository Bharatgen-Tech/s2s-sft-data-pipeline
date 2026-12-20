#!/usr/bin/env python3
"""Bulk audio for the Q&A SFT text rows: text rows -> render-time fixes -> Drama 3 (live server list) -> student backchannels -> S3, chunk by chunk.

  python3 render_full.py --datasets 17B-ortho_tasks-long,... [--splits test,train] [--chunk 2000] [--workers 3] [--limit N] [--no-upload]

Per conversation, uploaded to <s3>/<dataset>/<split>/<id>/:
  dialogue.wav       stereo, student (S1) left, teacher (S2) right, backchannels mixed into the student channel
  dialogue_mono.wav  both channels mixed
  dialogue.json      everything about the row: original question / thinking / answer as they were, our spoken text, the exact input
                     sent to the TTS, voices, every turn and backchannel with start/end seconds on the final audio, settings
Render-time fixes (rows were written before these existed): long-thinking hold phrase, no cut-off 1-3 word pieces, varied check-in
with a student reply (also mid-answer ones), varied 'Good question.' (removed mid-answer), no repeated cue word, dollars -> rupees.
Resumable: ids already uploaded are listed in <work>/done/<dataset>__<split>.txt and skipped. Servers are read from the live list
(drama3_servers.txt), so GPUs can be added or removed while it runs (see elastic/add_drama3_node.sh, remove_drama3_node.sh).
"""
import argparse, glob, hashlib, json, os, random as _rnd, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); RENDER = f"{H}/render"
ap = argparse.ArgumentParser()
ap.add_argument("--root", default="/nvme/dhruv.patil_text_data/sft_text_full")
ap.add_argument("--datasets", default="17B-ortho_tasks-long,1b_bgen_1b-long,1b_bgen_reasoning-long,17B-general_reasoning-long")
ap.add_argument("--splits", default="test,train")
ap.add_argument("--work", default="/nvme/dhruv.patil_text_data/qna_render")
ap.add_argument("--s3", default="s3://bg-speech-data/admin/Text-QnA")
ap.add_argument("--servers", default="/nvme/dhruv.patil_text_data/sft_text_full/drama3_servers.txt")
ap.add_argument("--pools", default="/nvme/dhruv.patil_text_data/voice_scoring/voice_pools_moderate.env")
ap.add_argument("--chunk", type=int, default=2000); ap.add_argument("--workers", type=int, default=3, help="chunks in progress at once (TTS of one overlaps mixing/upload of another)")
ap.add_argument("--procs", type=int, default=6, help="renderer processes per chunk"); ap.add_argument("--per-server", type=int, default=48, help="requests in flight per server, over all chunks")
ap.add_argument("--mix-procs", type=int, default=48); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--no-upload", action="store_true")
ap.add_argument("--python", default="/nvme/dhruv.patil_text_data/venv/bin/python")
a = ap.parse_args()

# ---- render-time fixes, taken from the pipeline source so there is one definition
src = open(f"{H}/sft_qna_pipeline.py").read(); FX = {"re": re, "_rnd": _rnd, "hashlib": hashlib}
for name in ("SHORT_CUES", "CHECKIN"): exec(re.search(rf"^{name} = .*$", src, re.M).group(0), FX)
exec(src[src.index("CHECK_VARIANTS ="):src.index("def sent_split")], FX)
FIXES = ["vary_hold", "merge_stub_pieces", "fix_mid_checkins", "vary_checkin", "vary_opener", "dedupe_cue", "to_rupees"]
def fix(utts, rid, tw):
    u = FX["vary_hold"](utts, rid, tw); u = FX["merge_stub_pieces"](u); u = FX["fix_mid_checkins"](u, rid); u = FX["vary_checkin"](u, rid); u = FX["vary_opener"](u, rid); u = FX["dedupe_cue"](u); return FX["to_rupees"](u)

P = dict(l.strip().split("=", 1) for l in open(a.pools) if "=" in l and not l.startswith("#"))
TEACH = P["AGENT_F"] + "," + P["AGENT_M"]; STUD = P["CUST_F"] + "," + P["CUST_M"]
BANKS = f"{a.work}/banks"; os.makedirs(f"{a.work}/done", exist_ok=True); os.makedirs(f"{a.work}/chunks", exist_ok=True); LOG = open(f"{a.work}/render_full.log", "a")
def log(*x):
    m = time.strftime("%m-%d %H:%M:%S ") + " ".join(map(str, x)); print(m, flush=True); LOG.write(m + "\n"); LOG.flush()
_dl = threading.Lock()

def kept_ids(ds, sp):
    seen = {}
    for f in sorted(glob.glob(f"{a.root}/{ds}/{sp}/index*.jsonl")):
        for l in open(f):
            try: r = json.loads(l)
            except Exception: continue
            if r.get("status") == "no_audio" and r.get("source_ref") not in seen: seen[r.get("source_ref")] = r["id"]
    return sorted(seen.values())

def record(ds, sp, rid, mix, tts_tl, utts, tw):
    d = f"{a.root}/{ds}/{sp}/{rid}"; f2 = json.load(open(f"{d}/2_filtered.json")); f3 = json.load(open(f"{d}/3_normalized.json")) if os.path.exists(f"{d}/3_normalized.json") else {}
    src_ = json.load(open(f"{d}/1_source.json")); refs = tts_tl.get("refs", {})
    B = lambda t: re.sub(r"\[[^\]]*\]\s*", "", t).strip()
    turns = [dict(speaker=u["speaker"], role="student" if u["speaker"] == "S1" else "teacher", channel="left" if u["speaker"] == "S1" else "right",
                  start=u["start"], end=u["end"], text=B(u["text"]), text_tagged=u["text"], tts_input=u.get("text_sent"), voice=u.get("persona_ref"),
                  pause_after_ms=u.get("pause_ms")) for u in mix["timeline"]]
    bcs = [dict(b, voice=refs.get("S1", {}).get("ref_id"), channel="left", role="student") for b in mix["backchannels"]]
    return dict(id=rid, dataset=ds, split=sp, source_ref=src_.get("source_ref"), source_file=src_.get("source_file"),
                original=dict(messages=src_.get("messages"), system_instruction=f2.get("system_instruction"), question=f2.get("question"), thinking=f2.get("thinking"),
                              answer=f2.get("answer"), thinking_words=tw),
                spoken=dict(question=f3.get("question_spoken"), answer=f3.get("answer_spoken"), question_status=f3.get("question_status"), answer_status=f3.get("answer_status")),
                voices=dict(S1=dict(refs.get("S1", {}), role="student", channel="left"), S2=dict(refs.get("S2", {}), role="teacher", channel="right")),
                audio=dict(sample_rate=24000, duration_s=mix["duration_s"], stereo="dialogue.wav (left = student S1, right = teacher S2)", mono="dialogue_mono.wav", tts="fishaudio/drama-3"),
                turns=turns, backchannels=bcs, events=sorted([dict(kind="turn", speaker=t["speaker"], start=t["start"], end=t["end"], text=t["text"]) for t in turns] +
                                                            [dict(kind="backchannel", speaker="S1", start=b["start"], end=b["end"], text=b["text"]) for b in bcs], key=lambda e: e["start"]),
                backchannel_settings=mix["backchannel_settings"], render_input=utts, render_fixes=FIXES, created=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

ONE_THREAD = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")      # 100+ mixers at once: one thread each, no oversubscription
MIXPOOL = None
def mix_one(job):
    rid, base, out = job; tl = json.load(open(f"{base}/timeline.json")); stud = tl["refs"]["S1"]["ref_id"]; seed = int(hashlib.md5(("bc" + rid).encode()).hexdigest(), 16) % 10 ** 9
    r = subprocess.run([a.python, "-I", f"{RENDER}/mix_backchannels.py", base, f"{BANKS}/bank_{stud}", out, "--placement", "pause", "--diverse", "--seed", str(seed)], capture_output=True, text=True, env=ONE_THREAD)
    return rid, r.returncode == 0, r.stderr[-300:]

def do_chunk(ds, sp, k, ids):
    cdir = f"{a.work}/chunks/{ds}__{sp}__{k}"                    # named after its first id, so a resumed run never reuses a folder
    shutil.rmtree(cdir, ignore_errors=True); os.makedirs(f"{cdir}/src"); t0 = time.time(); meta = {}
    for rid in ids:
        x = json.load(open(f"{a.root}/{ds}/{sp}/{rid}/4_final_input.json")); tw = int(x.get("thinking_words") or 0); u = fix(x["utterances"], rid, tw); meta[rid] = (u, tw)
        json.dump(dict(ok=True, id=1, arc="linguist", utterances=u), open(f"{cdir}/src/{rid}.json", "w"), ensure_ascii=False)
    r = subprocess.run([a.python, "-I", f"{RENDER}/dialogues_to_audio.py", f"{cdir}/src", f"{cdir}/tts", "--servers", f"file:{a.servers}", "--procs", str(a.procs),
                        "--per-server", str(max(4, a.per_server // a.workers)), "--python", a.python, "--agent-voice", TEACH, "--customer-voice", STUD, "--out-pause", "1.0", "--out-keep", "0.7"],
                       capture_output=True, text=True, env=dict(os.environ, TAGMODE="exact"))
    if r.returncode: log(f"{cdir}: TTS failed: {(r.stdout + r.stderr)[-400:]}"); return 0
    jobs = [(rid, f"{cdir}/tts/{rid}", f"{cdir}/mix_{rid}") for rid in ids if os.path.exists(f"{cdir}/tts/{rid}/dialogue.wav")]
    res = list(MIXPOOL.map(mix_one, jobs))
    okn = 0; hours = 0.0
    for rid, ok, err in res:
        if not ok: log(f"mix failed {rid}: {err}"); continue
        o = f"{cdir}/final/{rid}"; os.makedirs(o, exist_ok=True); m = json.load(open(f"{cdir}/mix_{rid}.json"))
        os.replace(f"{cdir}/mix_{rid}.wav", f"{o}/dialogue.wav"); os.replace(f"{cdir}/mix_{rid}_mono.wav", f"{o}/dialogue_mono.wav")
        rec = record(ds, sp, rid, m, json.load(open(f"{cdir}/tts/{rid}/timeline.json")), *meta[rid]); json.dump(rec, open(f"{o}/dialogue.json", "w"), ensure_ascii=False, indent=1)
        okn += 1; hours += m["duration_s"] / 3600
    if not a.no_upload:
        u = subprocess.run(["aws", "s3", "sync", "--only-show-errors", f"{cdir}/final", f"{a.s3}/{ds}/{sp}/"], capture_output=True, text=True)
        if u.returncode: log(f"{cdir}: upload failed: {u.stderr[-400:]}"); return 0
    done = [rid for rid in ids if os.path.exists(f"{cdir}/final/{rid}/dialogue.json")]
    with _dl: open(f"{a.work}/done/{ds}__{sp}.txt", "a").write("\n".join(done) + "\n")
    if not a.no_upload: shutil.rmtree(cdir, ignore_errors=True)
    log(f"{ds}/{sp} chunk {k}: {okn}/{len(ids)} ok, {hours:.1f} h audio, {(time.time() - t0) / 60:.1f} min" + ("" if not a.no_upload else f" (kept in {cdir}/final)"))
    return hours

total = 0.0; allc = []
for ds in a.datasets.split(","):                                   # one global queue of chunks over all datasets/splits (small ones first), so every worker is always busy
    for sp in a.splits.split(","):
        if not os.path.isdir(f"{a.root}/{ds}/{sp}"): continue
        done_f = f"{a.work}/done/{ds}__{sp}.txt"; done = set(open(done_f).read().split()) if os.path.exists(done_f) else set()
        todo = [i for i in kept_ids(ds, sp) if i not in done]
        if a.limit: todo = todo[:a.limit]
        log(f"{ds}/{sp}: {len(done)} done, {len(todo)} to render")
        allc += [(ds, sp, todo[i:i + a.chunk]) for i in range(0, len(todo), a.chunk)]
MIXPOOL = ThreadPoolExecutor(a.mix_procs); log(f"{len(allc)} chunks queued, {a.workers} at a time, {a.mix_procs} mixers shared")
with ThreadPoolExecutor(a.workers) as ex: total = sum(ex.map(lambda c: do_chunk(c[0], c[1], c[2][0], c[2]), allc))
log(f"ALL_DONE {total:.1f} h audio this run")
