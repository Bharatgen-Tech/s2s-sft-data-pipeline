"""Multi-node chit-chat v2 render with S3 upload (24 Dec 2026, Dhruv). Same queue as render_full.py (BFSI); one copy per node,
run inside the dhruv.patil-bsd:1 image. Per dialogue it runs the chit-chat pipeline unchanged (bsd_pipeline.py audio_once):
render3.py -> barge.py -> relayout.py -> denoise_full.py, then writes the BFSI layout: dialogue.json (the script),
dialogue.wav (stereo), dialogue_mono.wav (downmix), timeline.json (voice direction moved out of the text into "direction").

    python render_cc.py <root> --node <name> --s3 s3://bucket/prefix --local <node-local dir> --servers URL,... \
        --llm URL [--per-server 8] [--stale-min 15] [--aws <aws cli>] [--registry voice_registry.jsonl]

<root> (shared disk, made by prep_cc.py) holds jobs.tsv (part, id, voice 1, voice 2) and input/<part>/<id>.json.
barge.py asks gpt-oss (--llm, an OpenAI chat-completions URL) for the words after each cut, and runs Whisper large-v3 on the CPU. All nodes share ONE queue through files under <root>:
  claims/<call>  created atomically (O_EXCL) by the node rendering the call. The node refreshes it every minute (a lease).
  done/<call>    written once the call's 4 files are on S3 (<s3>/<part>/<call>/: dialogue.json, dialogue.wav,
                 dialogue_mono.wav, timeline.json); the local copy is then deleted.
  failed/<call>  the dialogue failed twice (log tail inside); not retried automatically.

Nodes can be added or removed at any time:
  - a new node just starts and takes the next unclaimed dialogues;
  - a node that is stopped or dies stops refreshing its claims; after --stale-min minutes any live node takes those
    dialogues over and renders them again (a half-uploaded dialogue is simply overwritten on S3);
  - a node restarted under the same name takes its own unfinished dialogues back at once.
Every node keeps going until every dialogue is done or failed.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, threading, time
import numpy as np
import soundfile as sf

ap = argparse.ArgumentParser()
ap.add_argument("root"); ap.add_argument("--node", required=True); ap.add_argument("--s3", required=True)
ap.add_argument("--local", required=True); ap.add_argument("--servers", required=True)
ap.add_argument("--per-server", type=int, default=8); ap.add_argument("--llm", required=True)
ap.add_argument("--registry", default="/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl")
ap.add_argument("--max-fail-row", type=int, default=20)
ap.add_argument("--stale-min", type=float, default=15); ap.add_argument("--aws", default="/usr/local/aws-cli/v2/current/bin/aws")
ap.add_argument("--code", default=os.path.dirname(os.path.abspath(__file__)))
a = ap.parse_args()
import faulthandler, signal
faulthandler.register(signal.SIGUSR1, all_threads=True)   # kill -USR1 <pid>: every thread's stack to stderr (docker logs)
R, PY = a.root, sys.executable
CL, DN, FL = f"{R}/claims", f"{R}/done", f"{R}/failed"
for d in (CL, DN, FL, f"{R}/logs"):
    os.makedirs(d, exist_ok=True)
os.makedirs(f"{a.local}/audio", exist_ok=True); os.makedirs(f"{a.local}/logs", exist_ok=True)
jobs = [l.rstrip("\n").split("\t") for l in open(f"{R}/jobs.tsv") if l.strip()]
JOB = {j[1]: j for j in jobs}
lock = threading.RLock()            # re-entrant: log() is also called while the lock is held
active = set()                                   # dialogues this process is rendering now (their claims get refreshed)
stats = dict(done=0, sec=0.0, failed=0, upload_fail=0, taken_over=0, fail_row=0); t0 = time.time()
LOG = open(f"{R}/logs/{a.node}.log", "a")


def log(*x):
    s = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(y) for y in x)
    with lock:
        LOG.write(s + "\n"); LOG.flush(); print(s, flush=True)


def ls(d):
    return {f for f in os.listdir(d) if not f.startswith(".")}


def owner(name):
    try:
        return open(f"{CL}/{name}").read().split()[0]
    except Exception:
        return None


def new_claim(name):
    try:
        fd = os.open(f"{CL}/{name}", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, f"{a.node} {time.time():.0f}\n".encode()); os.close(fd); return True
    except FileExistsError:
        return False


def take_over(name):
    """Take a claim from a dead node: rename is atomic, so only one live node wins."""
    tmp = f"{CL}/.old.{name}.{a.node}"
    try:
        os.rename(f"{CL}/{name}", tmp)
    except OSError:
        return False
    os.remove(tmp)
    return new_claim(name)


# start-up: one directory listing each, so joining late does not open every claim file
done0, failed0, claims0 = ls(DN), ls(FL), ls(CL)
own = [n for n in sorted(claims0 - done0 - failed0) if n in JOB and owner(n) == a.node]
OWN = set(own)
queue = own + [j[1] for j in jobs if j[1] not in claims0 and j[1] not in done0 and j[1] not in failed0]
qi = 0
last_scan = 0.0
all_done = False                                 # set once a scan finds every dialogue done or failed: all threads stop


def next_job():
    """Next dialogue for this node: our own unfinished claims, then unclaimed dialogues, then dialogues of dead nodes."""
    global qi, last_scan, all_done
    while True:
        with lock:
            if all_done:
                return None
            while qi < len(queue):
                n = queue[qi]; qi += 1
                if n in OWN or new_claim(n):
                    active.add(n); return JOB[n]
            if time.time() - last_scan > 120:            # the queue is empty: look for dialogues whose node stopped
                last_scan = time.time()
                d, f, c = ls(DN), ls(FL), ls(CL)
                if len(d) + len(f) >= len(JOB) and not active:
                    all_done = True; return None         # everything is done or failed
                stale = []
                for n in sorted(c - d - f):
                    if n in active or n not in JOB:
                        continue
                    try:
                        age = time.time() - os.stat(f"{CL}/{n}").st_mtime
                    except OSError:
                        continue
                    if age > a.stale_min * 60:
                        stale.append(n)
                unc = sorted(set(JOB) - c - d - f)     # unclaimed (released by hand, or lost in a take-over race): queue them ALL
                if unc:                                # (before 24 Dec 21:20 one was taken per scan, i.e. 1 per node per 2 min)
                    queue.extend(unc); log("queued", len(unc), "unclaimed"); continue
                taken = [n for n in stale if take_over(n)]
                if taken:
                    OWN.update(taken); queue.extend(taken); stats["taken_over"] += len(taken)
                    log("took over", len(taken), "from stopped nodes"); continue
                if len(d) + len(f) >= len(JOB):
                    all_done = True; return None
        time.sleep(30)


def heartbeat():
    while True:
        time.sleep(60)
        with lock:
            names = list(active)
        for n in names:
            try:
                if owner(n) == a.node: os.utime(f"{CL}/{n}")
            except OSError:
                pass


def run(cmd, lg, env):
    r = subprocess.run(cmd, stdout=lg, stderr=subprocess.STDOUT, env=env)
    if r.returncode: raise RuntimeError(f"{os.path.basename(cmd[2])} exit {r.returncode}")


def render(job, url):
    part, name = job[0], job[1]
    sp = f"{R}/input/{part}/{name}.json"; out = f"{a.local}/audio/{name}.d/{name}"; seed = str(int(name) % 1000)
    shutil.rmtree(f"{a.local}/audio/{name}.d", ignore_errors=True); os.makedirs(f"{a.local}/tmp", exist_ok=True)
    env = {**os.environ, "LLM_URLS": a.llm, "TMPDIR": f"{a.local}/tmp", "NUMBA_CACHE_DIR": f"{a.local}/tmp", "OMP_NUM_THREADS": "4"}
    with open(f"{a.local}/logs/{name}.txt", "a") as lg:
        try:
            S = json.load(open(sp))
            with tempfile.TemporaryDirectory(dir=f"{a.local}/tmp") as td:
                run([PY, "-I", f"{a.code}/render3.py", sp, S["source"], a.registry, f"{td}/r", "--url", url], lg, env)
                run([PY, "-I", f"{a.code}/barge.py", sp, f"{td}/r", a.registry, f"{td}/b", "--seed", seed, "--url", url], lg, env)
                run([PY, "-I", f"{a.code}/relayout.py", f"{td}/b", f"{td}/l", "--seed", seed], lg, env)
                run([PY, "-I", f"{a.code}/denoise_full.py", f"{td}/l", f"{td}/d", "1.0"], lg, env)
                w, sr = sf.read(f"{td}/d/dialogue_stereo.wav"); os.makedirs(out, exist_ok=True)
                sf.write(f"{out}/dialogue.wav", w, sr, subtype="PCM_16")
                sf.write(f"{out}/dialogue_mono.wav", np.asarray(w).mean(1), sr, subtype="PCM_16")
                t = json.load(open(f"{td}/d/timeline.json"))
                for e in t["timeline"]:  # move the voice direction out of the spoken text (as bsd_pipeline.py)
                    tags = re.findall(r"\[([^\]]*accent[^\]]*)\]", e.get("text", ""))
                    if tags: e["direction"] = tags[0]; e["text"] = re.sub(r"\s*(?:/\s*)?\[[^\]]*accent[^\]]*\]\s*", " ", e["text"]).strip()
                json.dump(t, open(f"{out}/timeline.json", "w"), indent=1, ensure_ascii=False)
                json.dump(S, open(f"{out}/dialogue.json", "w"), indent=1, ensure_ascii=False)
        except Exception as e:
            print("ERROR", repr(e), file=lg, flush=True); return False
    return all(os.path.exists(f"{out}/{f}") for f in ("dialogue.json", "dialogue.wav", "dialogue_mono.wav", "timeline.json"))


def upload(job):
    part, name = job[0], job[1]
    for k in range(3):
        r = subprocess.run([a.aws, "s3", "cp", "--recursive", "--only-show-errors", f"{a.local}/audio/{name}.d/{name}", f"{a.s3.rstrip('/')}/{part}/{name}/"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return True
        log("upload retry", name, r.stderr[-300:]); time.sleep(5 * (k + 1))
    return False


def worker(url):
    while True:
        job = next_job()
        if job is None:
            return
        name = job[1]; ts = time.time()
        try:
            ok = render(job, url) or render(job, url)
            if not ok:
                tail = open(f"{a.local}/logs/{name}.txt").read()[-2000:] if os.path.exists(f"{a.local}/logs/{name}.txt") else ""
                open(f"{FL}/{name}", "w").write(f"{a.node} {url}\n{tail}")
                with lock:
                    stats["failed"] += 1; stats["fail_row"] += 1; bad = stats["fail_row"] >= a.max_fail_row
                log("FAILED", name)
                if bad:                  # something is wrong with this node: stop taking work, leave the rest to the others
                    global all_done
                    with lock: all_done = True
                    log(f"STOPPING: {stats['fail_row']} failures in a row on this node")
                continue
            dur = sf.info(f"{a.local}/audio/{name}.d/{name}/dialogue.wav").duration
            if not upload(job):
                with lock: stats["upload_fail"] += 1
                log("UPLOAD FAILED (kept locally, claim left to expire)", name); continue
            open(f"{DN}/{name}", "w").write(f"{a.node} {dur:.1f} {time.time() - ts:.0f}\n")
            shutil.rmtree(f"{a.local}/audio/{name}.d", ignore_errors=True); shutil.rmtree(f"{a.local}/_work/{name}", ignore_errors=True)
            try: os.remove(f"{a.local}/logs/{name}.txt")
            except OSError: pass
            with lock: stats["done"] += 1; stats["sec"] += dur; stats["fail_row"] = 0
        finally:
            with lock: active.discard(name)


def report():
    while True:
        time.sleep(300)
        el = time.time() - t0; h = stats["sec"] / 3600
        log(f"{el/60:.0f} min: {stats['done']} dialogues, {h:.2f} audio h ({h/(el/3600):.0f} h/h on this node), in flight {len(active)}, "
            f"failed {stats['failed']}, upload failed {stats['upload_fail']}, taken over {stats['taken_over']}")


servers = [s.strip() for s in a.servers.split(",") if s.strip()]
log(f"start: node {a.node}, {len(servers)} servers x {a.per_server}; {len(JOB)} dialogues, {len(done0)} done, {len(failed0)} failed, "
    f"{len(own)} own unfinished, {len(queue) - len(own)} unclaimed")
threading.Thread(target=report, daemon=True).start(); threading.Thread(target=heartbeat, daemon=True).start()
ths = [threading.Thread(target=worker, args=(s,)) for s in servers for _ in range(a.per_server)]
for th in ths: th.start()
for th in ths: th.join()
el = time.time() - t0
log(f"finished: {stats['done']} dialogues, {stats['sec']/3600:.2f} audio h in {el/3600:.2f} h, failed {stats['failed']}, "
    f"upload failed {stats['upload_fail']}, taken over {stats['taken_over']}")
