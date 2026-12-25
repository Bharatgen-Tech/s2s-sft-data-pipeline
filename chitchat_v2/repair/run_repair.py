"""Run repair_review.py over every chit-chat dialogue with writer_status "review". Resumable (skips ids with <id>.review1.json).
Usage: python run_repair.py <dialogues_dir> <in_dir> <bsd_root> --url URL --slots N [--limit N] [--gen gen_chat2.py]
Slots can be changed live in <dialogues_dir>/repair_slots.txt. Log: <dialogues_dir>/repair_driver.log"""
import sys, os, re, json, subprocess, threading, time, collections
D, ind, bsd = sys.argv[1:4]; a = sys.argv
url = a[a.index("--url") + 1]; slots = int(a[a.index("--slots") + 1]); lim = int(a[a.index("--limit") + 1]) if "--limit" in a else 0
gen = ["--gen", a[a.index("--gen") + 1]] if "--gen" in a else []
H = os.path.dirname(os.path.abspath(__file__)); LOG = open(f"{D}/repair_driver.log", "a"); st = collections.Counter(); lock = threading.Lock()
SL = f"{D}/repair_slots.txt"
if not os.path.exists(SL): open(SL, "w").write(str(slots))
def todo_of(sub):
    r = []
    for f in sorted(os.listdir(f"{D}/{sub}")):
        if not f.endswith(".json") or f.endswith((".plan.json", ".v1.json", ".review1.json")): continue
        p = f"{D}/{sub}/{f}"
        if os.path.exists(p[:-5] + ".review1.json"): continue
        try:
            with open(p) as h: s = h.read(4000) + h.read()[-600:]
        except Exception: continue
        if '"writer_status": "review"' in s: r.append(p)
    return r
subs = sorted(x for x in os.listdir(D) if re.fullmatch(r"\d{4}", x))
todo = [p for s in subs for p in todo_of(s)]
if lim: todo = todo[:lim]
print(time.strftime("%F %T"), "to repair", len(todo), file=LOG, flush=True)
def one(f):
    k = os.path.basename(f)[:-5]
    try:
        src = json.load(open(f"{ind}/{k}.json"))["source"].replace("/nvme/dhruv.patil_domains/open_dialog/behavior_sd_json", bsd)
        r = subprocess.run([sys.executable, "-I", f"{H}/repair_review.py", f, f"{ind}/{k}.json", src, "--url", url, "--src", f"{D}/src"] + gen,
                           capture_output=True, text=True, timeout=3600)
        res = r.stdout.split()[1] if r.returncode == 0 and len(r.stdout.split()) > 1 else "error"
        if res == "error": print(k, "ERR", (r.stderr or r.stdout)[-300:].replace("\n", " "), file=LOG, flush=True)
    except Exception as e: res = "error"; print(k, "ERR", repr(e)[:200], file=LOG, flush=True)
    with lock: st[res] += 1
it = iter(todo); th = []; last = 0
while True:
    th = [t for t in th if t.is_alive()]
    try: slots = int(open(SL).read().strip())
    except Exception: pass
    while len(th) < slots:
        f = next(it, None)
        if f is None: break
        t = threading.Thread(target=one, args=(f,), daemon=True); t.start(); th.append(t)
    if time.time() - last > 300: print(time.strftime("%F %T"), "in flight", len(th), dict(st), file=LOG, flush=True); last = time.time()
    if not th and sum(st.values()) >= len(todo): break
    time.sleep(1)
print(time.strftime("%F %T"), "FINISHED", dict(st), file=LOG, flush=True)
