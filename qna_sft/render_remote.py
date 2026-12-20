#!/usr/bin/env python3
"""Bulk Q&A audio, with the work done ON the GPU nodes: this host only prepares text chunks. Each GPU node gets its own chunks and runs
TTS on its own Drama 3 servers, the backchannel mixing on its own CPUs, and uploads to S3 itself (render/remote_chunk.py in a container).
Nodes come and go with the live server list (drama3_servers.txt): a node with servers in the list gets chunks, one removed stops getting them.

  nohup python3 render_remote.py [--chunk 1000] [--per-node 2] > qna_render/remote_nohup.log &

Same output, S3 layout, render-time fixes and done/ files as render_full.py (both can resume each other's work, never run both at once).
"""
import argparse, collections, glob, hashlib, json, os, queue, random as _rnd, re, shlex, shutil, subprocess, sys, tarfile, threading, time
H = os.path.dirname(os.path.abspath(__file__)); RENDER = f"{H}/render"
ap = argparse.ArgumentParser()
ap.add_argument("--root", default="/nvme/dhruv.patil_text_data/sft_text_full")
ap.add_argument("--datasets", default="17B-ortho_tasks-long,1b_bgen_1b-long,1b_bgen_reasoning-long,17B-general_reasoning-long")
ap.add_argument("--splits", default="test,train")
ap.add_argument("--work", default="/nvme/dhruv.patil_text_data/qna_render")
ap.add_argument("--s3", default="s3://bg-speech-data/admin/Text-QnA")
ap.add_argument("--servers", default="/nvme/dhruv.patil_text_data/sft_text_full/drama3_servers.txt")
ap.add_argument("--pools", default="/nvme/dhruv.patil_text_data/voice_scoring/voice_pools_moderate.env")
ap.add_argument("--chunk", type=int, default=500); ap.add_argument("--per-node", type=int, default=2, help="TTS chunks running at once per node (GPU stage)"); ap.add_argument("--mix-per-node", type=int, default=2, help="chunks mixing/uploading at once per node (CPU stage, separate from TTS)")
ap.add_argument("--mix-procs", type=int, default=64, help="mixers per chunk on the node"); ap.add_argument("--per-server", type=int, default=40)
ap.add_argument("--limit", type=int, default=0); ap.add_argument("--no-upload", action="store_true", help="test: render on the node, keep the result there, upload nothing"); ap.add_argument("--only-node", default="", help="test on one node (ip)")
ap.add_argument("--rdir", default="/opt/dlami/nvme/dhruv.patil/qna"); ap.add_argument("--image", default="pytorch/pytorch:2.6.0-cuda12.6-cudnn9-devel")
a = ap.parse_args()

src = open(f"{H}/sft_qna_pipeline.py").read(); FX = {"re": re, "_rnd": _rnd, "hashlib": hashlib}
for name in ("SHORT_CUES", "CHECKIN"): exec(re.search(rf"^{name} = .*$", src, re.M).group(0), FX)
exec(src[src.index("CHECK_VARIANTS ="):src.index("def sent_split")], FX)
def fix(utts, rid, tw):
    u = FX["vary_hold"](utts, rid, tw); u = FX["merge_stub_pieces"](u); u = FX["fix_mid_checkins"](u, rid); u = FX["vary_checkin"](u, rid); u = FX["vary_opener"](u, rid); u = FX["dedupe_cue"](u); return FX["to_rupees"](u)
P = dict(l.strip().split("=", 1) for l in open(a.pools) if "=" in l and not l.startswith("#"))
TEACH = P["AGENT_F"] + "," + P["AGENT_M"]; STUD = P["CUST_F"] + "," + P["CUST_M"]
os.makedirs(f"{a.work}/done", exist_ok=True); os.makedirs(f"{a.work}/stage", exist_ok=True); LOG = open(f"{a.work}/render_remote.log", "a"); _ll = threading.Lock()
def log(*x):
    m = time.strftime("%m-%d %H:%M:%S ") + " ".join(map(str, x))
    with _ll: print(m, flush=True); LOG.write(m + "\n"); LOG.flush()
def sh(host, cmd, timeout=None, inp=None):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=30", host, cmd], input=inp, capture_output=True, timeout=timeout)

def kept_ids(ds, sp):
    seen = {}
    for f in sorted(glob.glob(f"{a.root}/{ds}/{sp}/index*.jsonl")):
        for l in open(f):
            try: r = json.loads(l)
            except Exception: continue
            if r.get("status") == "no_audio" and r.get("source_ref") not in seen: seen[r.get("source_ref")] = r["id"]
    return sorted(seen.values())

# ---- the work queue: chunks over all datasets/splits, small ones first
Q = queue.Queue(); nchunks = 0
for ds in a.datasets.split(","):
    for sp in a.splits.split(","):
        if not os.path.isdir(f"{a.root}/{ds}/{sp}"): continue
        df = f"{a.work}/done/{ds}__{sp}.txt"; done = set(open(df).read().split()) if os.path.exists(df) else set()
        todo = [i for i in kept_ids(ds, sp) if i not in done]
        if a.limit: todo = todo[:a.limit]
        log(f"{ds}/{sp}: {len(done)} done, {len(todo)} to render")
        for i in range(0, len(todo), a.chunk): Q.put((ds, sp, todo[i:i + a.chunk])); nchunks += 1
log(f"{nchunks} chunks of {a.chunk} queued")

def stage(ds, sp, ids):
    """text -> fixes -> <stage>/<name>.tar (src/<id>.json for the TTS + meta.jsonl with the original row for dialogue.json)"""
    name = f"{ds}__{sp}__{ids[0]}"; d = f"{a.work}/stage/{name}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(f"{d}/src")
    with open(f"{d}/meta.jsonl", "w") as mf:
        for rid in ids:
            rd = f"{a.root}/{ds}/{sp}/{rid}"; x = json.load(open(f"{rd}/4_final_input.json")); tw = int(x.get("thinking_words") or 0); u = fix(x["utterances"], rid, tw)
            json.dump(dict(ok=True, id=1, arc="linguist", utterances=u), open(f"{d}/src/{rid}.json", "w"), ensure_ascii=False)
            norm = json.load(open(f"{rd}/3_normalized.json")) if os.path.exists(f"{rd}/3_normalized.json") else {}
            mf.write(json.dumps(dict(id=rid, dataset=ds, split=sp, src=json.load(open(f"{rd}/1_source.json")), filt=json.load(open(f"{rd}/2_filtered.json")), norm=norm, utts=u, tw=tw), ensure_ascii=False) + "\n")
    with tarfile.open(f"{d}.tar", "w") as t: t.add(d, arcname=name)
    shutil.rmtree(d); return name, f"{d}.tar"

# ---- node set-up: code + backchannel banks copied once per node
CODE = ["speech_norm.py", "dialogues_to_audio.py", "drama3_render.py", "reassemble.py", "linguist_to_dialogues.py", "mix_backchannels.py", "bank_phrases.json",
        "voice_registry.jsonl", "voice_pool_new.jsonl", "qna_record.py", "remote_chunk.py"]
_ready = set(); _rl = threading.Lock()
def setup(host):
    with _rl:
        if host in _ready: return True
        tmp = f"{a.work}/stage/_code.tar"
        with tarfile.open(tmp, "w", dereference=True) as t:
            for f in CODE: t.add(f"{RENDER}/{f}", arcname=f"code/{f}")
            t.add(f"{a.work}/banks", arcname="code/banks")
        r = sh(host, f"mkdir -p {a.rdir}/chunks && docker run --rm --label owner=dhruv.patil -v {a.rdir}:/q {a.image} rm -rf /q/code /q/code.new && mkdir {a.rdir}/code.new && tar -C {a.rdir}/code.new -xf - && mv {a.rdir}/code.new/code {a.rdir}/code && rmdir {a.rdir}/code.new",
               timeout=600, inp=open(tmp, "rb").read())
        if r.returncode: log(f"{host}: setup failed {r.stderr[-300:]}"); return False
        _ready.add(host); log(f"{host}: code + banks copied"); return True

def node_urls(ip): return [u.strip() for u in open(a.servers) if f"//{ip}:" in u]
def host_of(ip): return "ip-" + ip.replace(".", "-")

stats = collections.Counter(); T0 = time.time()
MQ = collections.defaultdict(queue.Queue)                     # per node: chunks whose TTS is done, waiting for the CPU stage
def M_(): return (f"-v {a.rdir}:{a.rdir} -v /fsx/speech_data:/fsx/speech_data:ro -v /opt/dlami/nvme/dhruv.patil/d3/venvs:/nvme/dhruv_models/venvs:ro "
                  f"-v /opt/dlami/nvme/dhruv.patil/d3/uvpython:/root/.local/share/uv/python:ro")
def in_container(host, name, step, args, cpus, timeout):
    cname = f"dhruv.patil-qna-{step}-" + hashlib.md5(name.encode()).hexdigest()[:10]; C = f"{a.rdir}/chunks/{name}"
    r = sh(host, f"docker rm -f {cname} >/dev/null 2>&1; docker run --rm --name {cname} --label owner=dhruv.patil --network host --cpus {cpus} -e PYTHONDONTWRITEBYTECODE=1 {M_()} {a.image} "
                 f"/nvme/dhruv_models/venvs/drama3_033/bin/python -I {a.rdir}/code/remote_chunk.py {C} --step {step} {args}", timeout=timeout)
    out = r.stdout.decode(errors="replace")
    return (r.returncode == 0 and "DONE" in out), out + r.stderr.decode(errors="replace")
def cleanup(host, name): sh(host, f"docker run --rm --label owner=dhruv.patil -v {a.rdir}/chunks:/c {a.image} rm -rf /c/{name}", timeout=600)   # root-owned files

def tts_chunk(ip, ds, sp, ids):
    """GPU stage: copy the text chunk to the node and run TTS there; on success hand it to the node's CPU stage"""
    host = host_of(ip); urls = node_urls(ip)
    if not urls: return "no_servers"
    if not setup(host): return "setup"
    name, tar = stage(ds, sp, ids); C = f"{a.rdir}/chunks/{name}"; t0 = time.time()
    try:
        r = sh(host, f"rm -rf {C} ; tar -C {a.rdir}/chunks -xf - && printf '%s\\n' {' '.join(urls)} > {C}/urls.txt", timeout=600, inp=open(tar, "rb").read())
        if r.returncode: log(f"{host}: copy failed {r.stderr[-200:]}"); return "copy"
    finally: os.remove(tar)
    ok, out = in_container(host, name, "tts", f"--servers file:{C}/urls.txt --teach {TEACH} --stud {STUD} --procs 2 --per-server {max(8, a.per_server // a.per_node)}", 16, 6 * 3600)
    if not ok: log(f"{host} {name}: TTS failed {out[-500:]}"); cleanup(host, name); return "tts"
    MQ[ip].put((ds, sp, ids, name, t0)); stats["tts_chunks"] += 1; return "ok"

def mix_chunk(ip, ds, sp, ids, name, t0):
    """CPU stage on the same node: backchannels + dialogue.json -> upload to S3 from the node -> delete from the node"""
    host = host_of(ip); C = f"{a.rdir}/chunks/{name}"
    ok, out = in_container(host, name, "mix", f"--mix-procs {a.mix_procs}", a.mix_procs, 6 * 3600)
    if not ok: log(f"{host} {name}: mixing failed {out[-500:]}"); cleanup(host, name); return False
    for l in out.splitlines():
        if l.startswith("MIX_FAILED"): log(f"{host} {l[:200]}")
    s = json.loads(sh(host, f"cat {C}/summary.json", timeout=60).stdout)
    if a.no_upload: log(f"{host} {name}: TEST, {len(s['ok'])}/{len(ids)} ok, {s['hours']:.2f} h, tts {s['tts_s']}s mix {s['mix_s']}s, kept on the node in {C}/final"); return True
    u = sh(host, f"aws s3 sync --only-show-errors {C}/final {a.s3}/{ds}/{sp}/", timeout=3 * 3600)
    if u.returncode:                                                   # node without working S3 credentials: bring final/ here and upload from this host
        loc = f"{a.work}/stage/relay_{name}"; shutil.rmtree(loc, ignore_errors=True); os.makedirs(loc)
        t = subprocess.run(f"ssh -o BatchMode=yes {host} 'tar -C {C} -cf - final' | tar -C {loc} -xf -", shell=True, capture_output=True)
        u2 = subprocess.run(["aws", "s3", "sync", "--only-show-errors", f"{loc}/final", f"{a.s3}/{ds}/{sp}/"], capture_output=True) if t.returncode == 0 else t
        shutil.rmtree(loc, ignore_errors=True)
        if u2.returncode: log(f"{host} {name}: upload failed {u.stderr.decode(errors='replace')[-200:]} / relay {u2.stderr.decode(errors='replace')[-200:]}"); cleanup(host, name); return False
        stats["relayed"] += 1
    with _ll: open(f"{a.work}/done/{ds}__{sp}.txt", "a").write("\n".join(s["ok"]) + "\n")
    cleanup(host, name)
    stats["conv"] += len(s["ok"]); stats["hours"] += s["hours"]; stats["chunks"] += 1; el = (time.time() - T0) / 3600
    log(f"{host} {name}: {len(s['ok'])}/{len(ids)} ok, {s['hours']:.1f} h audio, tts {s['tts_s']}s mix {s['mix_s']}s, {(time.time() - t0) / 60:.1f} min end to end"
        f" | run: {stats['conv']} conv, {stats['hours']:.0f} h audio, {stats['conv'] / max(el, 1e-6):.0f} conv/h, {stats['hours'] / max(el, 1e-6):.0f} h audio/h")
    return True

def tts_worker(ip, slot):
    while True:
        if not node_urls(ip): log(f"{ip} tts {slot}: no servers in the list any more, stopping"); return
        if MQ[ip].qsize() > 2 * a.mix_per_node: time.sleep(10); continue          # CPU stage far behind: don't pile up audio on the node
        try: job = Q.get(timeout=5)
        except queue.Empty: return
        try: res = tts_chunk(ip, *job)
        except Exception as e: res = f"error {e!r}"[:200]
        if res != "ok": Q.put(job); log(f"{ip} tts {slot}: chunk {job[2][0]} back in the queue ({res}); paused 5 min"); time.sleep(300)

def mix_worker(ip, slot):
    while True:
        try: job = MQ[ip].get(timeout=30)
        except queue.Empty:
            if Q.empty() and not any(t.is_alive() for k, t in running.items() if k[0] == ip and k[1] == "tts"): return
            continue
        try: good = mix_chunk(ip, *job)
        except Exception as e: good = False; log(f"{ip} mix {slot}: error {e!r}"[:300])
        if not good: Q.put(job[:3])                                                  # whole chunk goes back for TTS again

running = {}
while True:                                                   # per node: TTS workers (GPU) and separate mix/upload workers (CPU); nodes join as they appear in the list
    ips = sorted({re.search(r"//([\d.]+):", u).group(1) for u in open(a.servers) if "//" in u})
    if a.only_node: ips = [i for i in ips if i == a.only_node]
    for ip in ips:
        for kind, n, fn in (("tts", a.per_node, tts_worker), ("mix", a.mix_per_node, mix_worker)):
            for s_ in range(n):
                k = (ip, kind, s_)
                if k in running and running[k].is_alive(): continue
                if kind == "tts" and Q.empty(): continue
                if kind == "mix" and Q.empty() and MQ[ip].empty(): continue
                running[k] = threading.Thread(target=fn, args=(ip, s_), daemon=True); running[k].start()
    if Q.empty() and all(m.empty() for m in MQ.values()) and not any(t.is_alive() for t in running.values()): break
    time.sleep(20)
log(f"ALL_DONE {stats['conv']} conversations, {stats['hours']:.1f} h audio this run")
