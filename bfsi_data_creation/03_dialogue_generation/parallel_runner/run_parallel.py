#!/usr/bin/env python3
"""Parallel driver for the BFSI dialogue run (prompt_gen_v3), 23 Dec 2026.

Why: generate_dialogues.py works in lock-step. Within a batch, every call does turn 1, then all wait for the slowest before
turn 2, and agent and caller turns go one after the other. One process therefore keeps only a few requests at the server,
and the GPUs sit idle (5 requests on 4 model copies in the 18-call test). This driver keeps every server full by running
many small processes at once: each part is cut into --shards pieces (generate_dialogues.py --shard i/N), and every server
has a number of slots; a free slot takes the next piece. Requests in flight at a server are about slots x batch size / 2.

The dialogue logic is untouched: every piece runs generate_dialogues.py with the same settings as run_generation.sh
(--split, efforts low/medium/medium, max-tokens 6000, temperature 0.7, retries 3, turn-retries 3, seed 7).
Only --batch-size (small, so no batch waits long on a slow call) and --workers differ.

    python3 run_parallel.py --scripts-root <.../scenarios_110k_flow_2026-12-21/scripts> --out-root <.../dialogues> \\
        --servers http://<node-a>:8100/v1=192,http://<node-b>:8100/v1=192 [--parts 10k,20k] [--shards 64]

Run it again after a stop: pieces marked done in <out-root>/.pieces_done are skipped, and inside a piece the finished
calls are skipped by generate_dialogues.py itself. Progress: <out-root>/driver.log, or python3 progress.py --out <out-root>/<part> --scripts <scripts-root>/<part>.
"""
import argparse, fcntl, glob, json, os, queue, re, subprocess, sys, threading, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = "openai/gpt-oss-120b"
# the settings of run_generation.sh (22 Dec 2026)
FIXED = ["--split", "--backend", "api", "--model", MODEL, "--reasoning-effort", "low", "--agent-effort", "medium",
         "--judge-effort", "medium", "--max-tokens", "6000", "--temperature", "0.7", "--retries", "3", "--turn-retries", "3",
         "--seed", "7"]


def part_key(p):
    m = re.match(r"(\d+)", p)
    return (int(m.group(1)) if m else 10**9, p)


def server_ok(url):
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/models", timeout=10) as r:
            return MODEL in r.read().decode()
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scripts-root", required=True, help="folder with the parts (10k/, 20k/, ...), each with metadata/")
    ap.add_argument("--out-root", required=True, help="dialogues go to <out-root>/<part>/")
    ap.add_argument("--servers", required=True, help="url=slots,url=slots ... (slots: pieces running at once on that server)")
    ap.add_argument("--parts", help="comma-separated (default: every part in --scripts-root, in order)")
    ap.add_argument("--shards", type=int, default=64, help="pieces per part (default 64, about 160 calls each)")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--workers", type=int, default=8, help="parallel requests inside one piece")
    ap.add_argument("--max-tries", type=int, default=3, help="runs of a piece that stops with an error before giving up")
    ap.add_argument("--py", default=sys.executable)
    ap.add_argument("--old-flow", action="store_true", help="allow scripts made before the flow plan")
    ap.add_argument("extra", nargs="*", help="after --: more options for generate_dialogues.py, e.g. -- --per-scenario 1")
    a = ap.parse_args()

    servers = []
    for s in a.servers.split(","):
        url, _, n = s.partition("=")
        servers.append((url.strip(), int(n or 32)))
    parts = a.parts.split(",") if a.parts else sorted(
        (os.path.basename(os.path.dirname(d)) for d in glob.glob(os.path.join(a.scripts_root, "*", "metadata"))), key=part_key)
    if not parts:
        sys.exit(f"no parts with metadata/ in {a.scripts_root}")
    for p in parts:
        meta = glob.glob(os.path.join(a.scripts_root, p, "metadata", "*_meta.json"))
        if not meta:
            sys.exit(f"no metadata/ in {os.path.join(a.scripts_root, p)}")
        if not a.old_flow and not any(re.search(r'"flow":\s*{', open(m, encoding="utf-8").read()) for m in meta):
            sys.exit(f"{p}: scripts without the new call flow (FLOW_PLAN.md); --old-flow to use them anyway")
    if not os.path.exists(os.path.join(HERE, "..", "scenario_generation", "mapping", "emotions_spec.json")):
        sys.exit("missing ../scenario_generation/mapping/ next to this folder (see RUN_GUIDE.md)")

    os.makedirs(a.out_root, exist_ok=True)
    lock = open(os.path.join(a.out_root, ".driver.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(f"a driver is already writing to {a.out_root}")
    done_path = os.path.join(a.out_root, ".pieces_done")
    done = set(open(done_path).read().split()) if os.path.exists(done_path) else set()
    logf = open(os.path.join(a.out_root, "driver.log"), "a")
    io = threading.Lock()

    def log(msg):
        line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
        with io:
            print(line, flush=True)
            logf.write(line + "\n"); logf.flush()

    pieces = queue.Queue()
    total = 0
    for p in parts:                                  # part after part, so whole parts finish early
        for i in range(a.shards):
            key = f"{p}:{i}/{a.shards}"
            if key not in done:
                pieces.put((p, i, 0)); total += 1
    log(f"start: {len(parts)} parts ({','.join(parts)}), {total} pieces to do ({len(done)} done before), "
        f"servers {', '.join(f'{u} x{n}' for u, n in servers)}, batch {a.batch_size}, workers {a.workers}")
    for url, _ in servers:
        log(f"{url}: {'answers' if server_ok(url) else 'DOES NOT ANSWER (its slots wait for it)'}")

    stats = {"done": 0, "gave_up": 0, "running": 0}
    t0 = time.time()

    def slot(url, n, once=False):
        while True:
            try:
                p, i, tries = pieces.get_nowait()
            except queue.Empty:
                return
            while not server_ok(url):                 # a server that went away: wait, do not burn the piece
                time.sleep(60)
            out = os.path.join(a.out_root, p)
            os.makedirs(os.path.join(out, "logs"), exist_ok=True)
            cmd = [a.py, os.path.join(HERE, "generate_dialogues.py"), "--scripts", os.path.join(a.scripts_root, p),
                   "--out", out, "--base-url", url, *FIXED, "--workers", str(a.workers), "--batch-size", str(a.batch_size),
                   "--shard", f"{i}/{a.shards}", *a.extra]
            with io:
                stats["running"] += 1
            with open(os.path.join(out, "logs", f"shard{i}-of-{a.shards}.log"), "a") as fh:
                rc = subprocess.call(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=HERE)
            tail = open(os.path.join(out, "logs", f"shard{i}-of-{a.shards}.log")).read()[-400:]
            with io:
                stats["running"] -= 1
            key = f"{p}:{i}/{a.shards}"
            if rc == 0 or "no scripts to do" in tail:
                with io:
                    stats["done"] += 1
                    with open(done_path, "a") as fh:
                        fh.write(key + "\n")
                last = [l for l in tail.splitlines() if l.startswith("done:")]
                log(f"piece {key} done on {url} ({stats['done']}/{total}, {(time.time() - t0) / 3600:.2f} h) {last[-1] if last else ''}")
            elif tries + 1 < a.max_tries:
                log(f"piece {key} stopped (exit {rc}) on {url}; queued again. Last lines: {tail.strip().splitlines()[-1:]}")
                pieces.put((p, i, tries + 1))
            else:
                with io:
                    stats["gave_up"] += 1
                log(f"piece {key} GAVE UP after {a.max_tries} runs; see {out}/logs/shard{i}-of-{a.shards}.log")
            if once:
                return

    # 23 Dec 2026: slots can be changed while the run goes, without a restart: write {"<url>": <slots>, ...} to
    # <out-root>/slots.json. Retry rounds shrink each piece's batch (only the calls that failed are written again), so the
    # requests at a server fall over time; more slots put them back up. A slot above the new number stops after its piece.
    slots_path = os.path.join(a.out_root, "slots.json")
    want = {url: n for url, n in servers}
    json.dump(want, open(slots_path, "w"), indent=1)
    alive = {url: [] for url, _ in servers}
    threads = []

    def slot_loop(url, k):
        while k < want.get(url, 0) and not pieces.empty():
            slot(url, 1, once=True)

    def top_up():
        for url in want:
            alive[url] = [th for th in alive.get(url, []) if th.is_alive()]
            for k in range(len(alive[url]), want[url]):
                if pieces.empty():
                    return
                th = threading.Thread(target=slot_loop, args=(url, k), daemon=True)
                th.start(); alive[url].append(th); threads.append(th)
                time.sleep(0.1)                       # spread the starts: each piece reads its part's metadata

    top_up()
    last = 0
    while any(th.is_alive() for th in threads) or not pieces.empty():
        time.sleep(10)
        try:
            new = {u: int(n) for u, n in json.load(open(slots_path)).items()}
            if new != want:
                log(f"slots changed: {want} -> {new}")
                want.clear(); want.update(new)
        except Exception:
            pass
        top_up()
        if time.time() - last > 600:
            last = time.time()
            log(f"status: {stats['done']}/{total} pieces done, {stats['running']} running, {stats['gave_up']} given up, "
                f"{(time.time() - t0) / 3600:.2f} h")
    log(f"finished: {stats['done']}/{total} pieces done, {stats['gave_up']} given up, {(time.time() - t0) / 3600:.2f} h")
    for p in parts:
        subprocess.call([a.py, os.path.join(HERE, "progress.py"), "--out", os.path.join(a.out_root, p),
                         "--scripts", os.path.join(a.scripts_root, p)], cwd=HERE)
    sys.exit(1 if stats["gave_up"] else 0)


if __name__ == "__main__":
    main()
