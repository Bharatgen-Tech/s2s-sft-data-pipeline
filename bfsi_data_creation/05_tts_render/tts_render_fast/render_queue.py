"""Streaming render driver for tts_render_fast (24 Dec 2026, Dhruv).

    python render_queue.py <jobs.tsv> <input dir> <personas.json> <out dir> --servers URL,URL,... [--per-server 16] [--workers 32]

jobs.tsv: name, agent voice, customer voice[, url ignored]. Keeps --per-server calls in flight on every Drama 3 server and
starts the next call on the least-busy server as soon as one finishes. Calls therefore sit in different steps at the same
moment (voicing, Whisper take picking, prosody), so the GPUs never wait for a whole batch to move on. Calls that already
have a dialogue.wav are skipped; a failed call is retried once on another server. Prints progress every minute and, at the
end, the speed over the steady part of the run (after the first 15% of calls and before the last 10%).
"""
import argparse, glob, os, subprocess, sys, threading, time
import soundfile as sf

ap = argparse.ArgumentParser()
ap.add_argument("jobs"); ap.add_argument("input"); ap.add_argument("personas"); ap.add_argument("out")
ap.add_argument("--servers", required=True); ap.add_argument("--per-server", type=int, default=16)
ap.add_argument("--workers", type=int, default=32); ap.add_argument("--code", default=os.path.dirname(os.path.abspath(__file__)))
a = ap.parse_args()
PY = sys.executable
servers = [s.strip() for s in a.servers.split(",") if s.strip()]
busy = {s: 0 for s in servers}
lock = threading.Lock(); cv = threading.Condition(lock)
os.makedirs(f"{a.out}/logs", exist_ok=True)
jobs = [l.rstrip("\n").split("\t")[:3] for l in open(a.jobs) if l.strip()]


def done_wav(name):
    w = glob.glob(f"{a.out}/audio/**/{name}*/dialogue.wav", recursive=True) or glob.glob(f"{a.out}/audio/**/{name}/**/dialogue.wav", recursive=True)
    return w[0] if w else None


todo = [j for j in jobs if not done_wav(j[0])]
print(f"{len(jobs)} calls, {len(jobs) - len(todo)} already done, {len(todo)} to render on {len(servers)} servers, "
      f"{a.per_server} per server in flight", flush=True)
finished = []          # (time, audio seconds)
failed = []
t0 = time.time()


def run(job, tries=2):
    name, av, cvoice = job
    for k in range(tries):
        with cv:
            while True:
                free = [s for s in servers if busy[s] < a.per_server]
                if free: break
                cv.wait()
            s = min(free, key=lambda x: busy[x]); busy[s] += 1
        try:
            with open(f"{a.out}/logs/{name}.txt", "a") as log:
                r = subprocess.run([PY, "dialogues_to_audio.py", f"{a.input}/{name}", f"{a.out}/audio", "--work", f"{a.out}/_work/{name}",
                                    "--personas", a.personas, "--workers", str(a.workers), "--agent-voice", av, "--customer-voice", cvoice,
                                    "--servers", f"url:{s}", "--python", PY], cwd=a.code, stdout=log, stderr=subprocess.STDOUT)
        finally:
            with cv:
                busy[s] -= 1; cv.notify_all()
        w = done_wav(name)
        if r.returncode == 0 and w:
            with lock: finished.append((time.time(), sf.info(w).duration))
            return
    with lock: failed.append(name)


def report():
    while True:
        time.sleep(60)
        with lock:
            el = time.time() - t0; n = len(finished); h = sum(d for _, d in finished) / 3600
            last = [d for t, d in finished if t > time.time() - 600]
            win = min(600, el)
        print(f"{el/60:5.1f} min  {n}/{len(todo)} calls  {h:.2f} audio h  overall {h/(el/3600):.0f} h/h  "
              f"last {win/60:.0f} min {sum(last)/3600/(win/3600):.0f} h/h  failed {len(failed)}", flush=True)


threading.Thread(target=report, daemon=True).start()
ths = []
for j in todo:                       # one thread per call; each waits for a free slot, so at most servers x per-server run
    th = threading.Thread(target=run, args=(j,)); th.start(); ths.append(th)
for th in ths: th.join()
el = time.time() - t0
h = sum(d for _, d in finished) / 3600
print(f"done: {len(finished)} calls, {h:.2f} audio h in {el/60:.1f} min = {h/(el/3600):.0f} audio h per wall h; failed {len(failed)} {failed[:10]}", flush=True)
f = sorted(finished)
if len(f) >= 20:
    lo, hi = f[int(len(f) * 0.15)], f[int(len(f) * 0.9)]
    mid = sum(d for t, d in f if lo[0] < t <= hi[0]) / 3600
    print(f"steady part ({int(len(f)*0.15)}..{int(len(f)*0.9)} calls): {mid/((hi[0]-lo[0])/3600):.0f} audio h per wall h", flush=True)
