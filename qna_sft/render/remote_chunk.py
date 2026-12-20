#!/usr/bin/env python3
"""Runs ON a GPU node (inside a throw-away container), one step of one prepared chunk:
  --step tts : src/*.json -> tts/<id>/{dialogue.wav, timeline.json} using this node's Drama 3 servers (GPU work)
  --step mix : tts/ -> backchannels on this node's CPUs -> final/<id>/{dialogue.wav, dialogue_mono.wav, dialogue.json} + summary.json
The host (render_remote.py) runs the two steps as separate queues per node, so TTS of the next chunk never waits for mixing, then
uploads final/ to S3 from the node and deletes the chunk from the node's NVMe."""
import argparse, json, hashlib, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from qna_record import record
ap = argparse.ArgumentParser(); ap.add_argument("chunk"); ap.add_argument("--step", choices=["tts", "mix"], required=True)
ap.add_argument("--servers", default=""); ap.add_argument("--teach", default=""); ap.add_argument("--stud", default="")
ap.add_argument("--mix-procs", type=int, default=64); ap.add_argument("--procs", type=int, default=2); ap.add_argument("--per-server", type=int, default=48)
a = ap.parse_args(); C = a.chunk; PY = sys.executable; t0 = time.time()
if a.step == "tts":
    r = subprocess.run([PY, "-I", f"{H}/dialogues_to_audio.py", f"{C}/src", f"{C}/tts", "--servers", a.servers, "--python", PY, "--procs", str(a.procs), "--per-server", str(a.per_server),
                        "--agent-voice", a.teach, "--customer-voice", a.stud, "--out-pause", "1.0", "--out-keep", "0.7"], capture_output=True, text=True, env=dict(os.environ, TAGMODE="exact"))
    if r.returncode: print("TTS_FAILED", (r.stdout + r.stderr)[-600:]); sys.exit(1)
    json.dump(dict(tts_s=round(time.time() - t0)), open(f"{C}/tts_done.json", "w"))
    print("DONE tts:", (r.stdout.strip().splitlines() or [""])[-1], flush=True); sys.exit(0)

meta = {m["id"]: m for m in map(json.loads, open(f"{C}/meta.jsonl"))}
ONE = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
def one(rid):
    base = f"{C}/tts/{rid}"
    if not os.path.exists(f"{base}/dialogue.wav"): return rid, False, "no tts"
    tl = json.load(open(f"{base}/timeline.json")); stud = tl["refs"]["S1"]["ref_id"]; seed = int(hashlib.md5(("bc" + rid).encode()).hexdigest(), 16) % 10 ** 9
    out = f"{C}/mix/{rid}"
    p = subprocess.run([PY, "-I", f"{H}/mix_backchannels.py", base, f"{H}/banks/bank_{stud}", out, "--placement", "pause", "--diverse", "--seed", str(seed)], capture_output=True, text=True, env=ONE)
    if p.returncode: return rid, False, p.stderr[-200:]
    o = f"{C}/final/{rid}"; os.makedirs(o, exist_ok=True); m = json.load(open(out + ".json"))
    os.replace(out + ".wav", f"{o}/dialogue.wav"); os.replace(out + "_mono.wav", f"{o}/dialogue_mono.wav")
    json.dump(record(meta[rid], m, tl), open(f"{o}/dialogue.json", "w"), ensure_ascii=False, indent=1)
    return rid, True, m["duration_s"]
os.makedirs(f"{C}/mix", exist_ok=True)
with ThreadPoolExecutor(a.mix_procs) as ex: res = list(ex.map(one, list(meta)))
ok = [x for x in res if x[1]]; hours = sum(x[2] for x in ok) / 3600
for rid, good, err in res:
    if not good: print("MIX_FAILED", rid, err)
tts_s = json.load(open(f"{C}/tts_done.json"))["tts_s"] if os.path.exists(f"{C}/tts_done.json") else -1
json.dump(dict(ok=[x[0] for x in ok], hours=round(hours, 3), tts_s=tts_s, mix_s=round(time.time() - t0)), open(f"{C}/summary.json", "w"))
print(f"DONE {len(ok)}/{len(meta)} ok, {hours:.2f} h audio, tts {tts_s}s, mix {time.time() - t0:.0f}s", flush=True)
