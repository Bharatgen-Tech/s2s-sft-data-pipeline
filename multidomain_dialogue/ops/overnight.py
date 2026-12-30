"""Overnight multi-domain duplex dialogue TEXT run (26-27 Dec 2026).
- One gen_dom.py process per rubric domain (14), equal workers, so domains grow evenly. Goal: >=2,000 passing dialogues per domain first,
  then keep going toward 2,000 h per domain until the deadline.
- LLM: gpt-oss servers listed in urls.txt (re-read by gen_dom every 5 min). Every 10 min: drop dead servers; add any node that is
  completely free (all 8 GPUs < 1 GB, no one else's GPU containers), after writing it into night/taken_by_other.txt; restart our own
  6 gpt-oss nodes if their servers went down and the node is free.
- Every 90 min: repair pass on failed dialogues (rewrite flagged turns once).
- Deadline: stop generation, last repair, free every node this script started (and our 6 shared nodes, once the night chain no longer
  uses them), write per-domain metrics.
Log: overnight.log; state: state.json."""
import json, os, subprocess, time, glob, re, collections, datetime
H = "/nvme/dhruv.patil_text_data/multidomain_night"; CODE = H + "/code"; OUT = H + "/out_judged"; URLS = H + "/urls.txt"
TAKEN = "/nvme/dhruv.patil_text_data/night/taken_by_other.txt"; START = "/fsx/speech_data/team_folders/dhruv.patil/BFSI_v3/scripts/night/start_gptoss_node.sh"
DEADLINE = datetime.datetime(2027, 1, 3, 9, 0)            # IST; run stops earlier once every domain has TARGET_H passing hours
TARGET_H = 1000
FIRST_H = 1000
SKIP = {"BFSI", "QnA education"}   # user 27 Dec: we already have these sets; keep what was made, generate no more
OURS = ["10.20.235.133"]   # 28 Dec 14:30: 205.50 (node-32) and 218.142 (node-34) became Qwen judges reading the model from /fsx
NEVER = {"10.20.181.135", "10.20.193.129", "10.20.196.218", "10.20.218.215", "10.20.222.235", "10.20.204.252", "10.20.198.82", "10.20.144.213", "10.20.229.109", "10.20.173.10", "10.20.183.3", "10.20.188.73", "10.20.197.208", "10.20.239.233"}   # this machine, no-go, vansh
NODES = [l.split("\t")[0] for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/docs/node_names.tsv").read().splitlines()[1:]]
WORKERS = int(os.environ.get("WORKERS", "150"))
DOMS = list(json.load(open(CODE + "/situations.json")))
slug = lambda d: re.sub(r"[^a-z]+", "_", d.lower()).strip("_")
def log(*m):
    with open(H + "/overnight.log", "a") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S IST ") + " ".join(map(str, m)) + "\n")
def sh(c, t=60):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout
    except Exception as e: return ""
def ssh(h, c, t=40): return sh(f"ssh -n -o ConnectTimeout=8 -o BatchMode=yes {h} {json.dumps(c)}", t)
state = json.load(open(H + "/state.json")) if os.path.exists(H + "/state.json") else dict(started_nodes=[], last_repair=0)
def save(): json.dump(state, open(H + "/state.json", "w"), indent=1)
def live_urls(hosts):
    U = []
    for h in hosts:
        for p in range(8100, 8108):
            if "gpt-oss" in sh(f"curl -s -m 3 http://{h}:{p}/v1/models", 10): U.append(f"http://{h}:{p}/v1/chat/completions")
    return U
def node_free(h):
    o = ssh(h, "nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits; echo ---; docker ps --format '{{.Names}}'")
    if "---" not in o: return False
    mem, names = o.split("---", 1); m = [int(x) for x in mem.split() if x.strip().isdigit()]
    if not (len(m) == 8 and max(m) < 1000): return False
    others = [l for l in sh(f"squeue -h -w ip-{h.replace('.', '-')} -o '%u'").split() if l != "dhruv.patil"]   # 27 Dec: GPUs idle but SLURM gave the node to someone -> not free
    return not others
def gen_running(d): return sh(f"pgrep -f '[g]en_dom.py {OUT}/{slug(d)} .*--domains'").strip() != ""
WK = {}
def running_workers(d):
    m = re.search(r'--workers (\d+)', sh(f"pgrep -af '[g]en_dom.py {OUT}/{slug(d)} .*--domains'")); return int(m.group(1)) if m else 0
def start_gen(d, k):
    os.makedirs(f"{OUT}/{slug(d)}", exist_ok=True)
    sh(f"cd {CODE} && JTHINK=1 JMAX=24000 JBUD=3000 CBUD=2000 CREM=1 TMIX=1 MOBILE=1 TURNX=1.5 JROUNDS=3 nohup python3 gen_dom.py {OUT}/{slug(d)} --url @{URLS} --domains {json.dumps(d)} --per 220000 --workers {WK.get(d, WORKERS)} "
       f"--scenarios {H}/scenarios_v3/{slug(d)}.jsonl --seed {1000 + k} --start {k * 10000000 + 7000000} --judge-url @{H}/judge_urls.txt --compose >> {H}/logs/{slug(d)}.log 2>&1 &")   # 27 Dec: one dialogue per scenario row; ids k*1e7+5e6+row
def progress():
    rows = []
    for d in DOMS:
        n = ok = 0; s = 0.0
        for f in glob.glob(f"{OUT}/{slug(d)}/*.json"):
            n += 1
            try: j = json.load(open(f))
            except Exception: continue
            if j.get("status") == "pass": ok += 1; s += j.get("est_seconds", 0)
        rows.append((d, n, ok, s / 3600))
    return rows
os.makedirs(H + "/logs", exist_ok=True); log("overnight.py start; workers/domain", WORKERS, "deadline", DEADLINE)
while datetime.datetime.now() < DEADLINE:
    # 1. servers: keep the live list, restart our nodes if they went down and are free, add fully free nodes
    hosts = OURS + state["started_nodes"]; U = live_urls(hosts)
    for h in OURS + state["started_nodes"]:
        if not any(f"//{h}:" in u for u in U) and h not in open(TAKEN).read() and not os.path.exists(H + "/hands_off") and node_free(h):
            log("gpt-oss down on", h, "and node free: starting"); log(sh(f"bash {START} {h}", 1500).strip()[-200:])
    for h in []:   # 29 Dec: automatic node taking switched OFF (it queued judges on 14 nodes minutes before supreet's training started); nodes are only added by hand after a check
        if h in NEVER or h in hosts or h in state.get("judge_nodes", []) or h in open(TAKEN).read(): continue
        if node_free(h):
            with open(TAKEN, "a") as f: f.write(f"{h}   # dhruv.patil multi-domain overnight text run took it {time.strftime('%d %b %H:%M')}\n")
            free_gb = sh(f"ssh -n -o BatchMode=yes -o ConnectTimeout=8 {h} \"df -BG /opt/dlami/nvme | tail -1 | awk '{{print \\$4}}' | tr -d G\"").strip()
            if free_gb.isdigit() and int(free_gb) >= 450:   # 27 Dec: the judge is the bottleneck -> nodes with disk become judges
                state.setdefault("judge_nodes", []).append(h); save(); log("free node", h, f"({free_gb} GB free) -> starting Qwen judge")
                sh(f"nohup bash {H}/start_judge_node.sh {h} >> {H}/logs/judge_{h}.log 2>&1 &"); continue
            state["started_nodes"].append(h); save(); log("free node", h, "-> starting gpt-oss"); log(sh(f"bash {START} {h}", 1500).strip()[-200:])
            pass   # 29 Dec: user: no SLURM for our processes, docker only
    U = live_urls(OURS + state["started_nodes"])
    if U: open(URLS + ".tmp", "w").write(",".join(U)); os.replace(URLS + ".tmp", URLS)
    # 2. generators
    nj = len([u for u in open(H + "/judge_urls.txt").read().split(",") if u.strip()])
    want = max(50, round(nj * (470 if os.path.exists(H + "/int4_ready") else 160) / 12 / 0.58))   # 27 Dec: ~160 seqs per FP8-KV judge (KV-bound); ~58% of a worker's time is on the judge          # workers per domain follow the number of live servers (48 servers -> 150)
    if want != state.get("workers", WORKERS) and (want > 2.2 * state.get("workers", WORKERS) or want < state.get("workers", WORKERS) / 2.2):
        sh(f"pkill -f '[g]en_dom.py {OUT}/[a-z_]* --url'"); time.sleep(10); state["workers"] = want; log("servers", len(U), "-> workers/domain", want)
    state.setdefault("workers", want); WORKERS = state["workers"]; save()   # 29 Dec: borrowed nodes come and go; keep the worker count unless the need changes >2.2x (a restart costs ~20 min of output)
    R = progress(); TOP = json.load(open(H + "/export/topup.json")) if os.path.exists(H + "/export/topup.json") else {}; done = {d for d, n, ok, h in R if h >= TOP.get(d, TARGET_H)} | SKIP   # 30 Dec: raw hours needed so the CLEANED set has 1,000 h per domain
    # 30 Dec: first bring every domain to FIRST_H. Domains already there pause; the rest share all workers by how far behind they are (Retail alone would have needed 12 more hours)
    need = {d: FIRST_H - h for d, n, ok, h in R if d not in done and h < FIRST_H}
    if need:
        done |= {d for d, n, ok, h in R if h >= FIRST_H}; tot = 12 * WORKERS; s = sum(max(v, 60) for v in need.values())
        WK.clear(); WK.update({d: int(max(300, min(2400, tot * max(v, 60) / s))) for d, v in need.items()})
        for d in need:   # restart a generator only when its share is far off, one per round
            w = running_workers(d)
            if w and not .5 < w / WK[d] < 2: sh(f"pkill -f '[g]en_dom.py {OUT}/{slug(d)} '"); log("new share", d, w, "->", WK[d]); time.sleep(3); break
    else: WK.clear()
    for k, d in enumerate(DOMS):
        if d in done:
            if gen_running(d): sh(f"pkill -f '[g]en_dom.py {OUT}/{slug(d)} '"); log("target reached, stopped", d)
        elif not gen_running(d) and U and os.path.exists(f"{H}/scenarios_v3/{slug(d)}.jsonl"): start_gen(d, k); log("started generator", d)
    if len(done) == len(DOMS): log("all domains reached", TARGET_H, "h"); break
    # 3. repair pass every 90 min
    if False:   # 27 Dec: old gpt-oss repair disabled on the judged pool (it crashed on compose output and passed dialogues without the Qwen judge)
        for d in DOMS: sh(f"cd {CODE} && nohup python3 gen_dom.py {OUT}/{slug(d)} --url @{URLS} --repair --workers 20 >> {H}/logs/repair_{slug(d)}.log 2>&1 &")
        state["last_repair"] = time.time(); save(); log("repair pass started")
    log("servers", len(U), "| " + " | ".join(f"{d[:12]} {ok}/{n} {h:.0f}h" for d, n, ok, h in R), "| total", sum(r[2] for r in R), "passed", f"{sum(r[3] for r in R):.0f} h")
    time.sleep(240)
# deadline
log("deadline: stopping generators"); sh(f"pkill -f '[g]en_dom.py {OUT}/'"); time.sleep(20)
for d in []: sh(f"cd {CODE} && timeout 2400 python3 gen_dom.py {OUT}/{slug(d)} --url @{URLS} --repair --workers 40 >> {H}/logs/repair_{slug(d)}.log 2>&1 &")
time.sleep(60)
while sh("pgrep -f '[g]en_dom.py .*--repair'").strip(): time.sleep(60)
def busy(h):   # requests in flight on the node's servers (anyone's)
    n = 0
    for q in range(8100, 8108):
        m = re.search(r'^vllm:num_requests_running\{[^}]*\} ([0-9.]+)', sh(f"curl -s -m 3 http://{h}:{q}/metrics", 10), re.M); n += float(m.group(1)) if m else 0
    return n
def free(h):   # cancel our SLURM hold on the node first (its exit trap removes the gpt-oss containers), then stop any left
    sh(f"scancel -u $USER -n dhruv.patil-gptoss -w ip-{h.replace('.', '-')} 2>/dev/null"); time.sleep(30)
    ssh(h, "for c in $(docker ps -q --filter label=owner=dhruv.patil --filter name=dhruv.patil-gptoss-); do docker update --restart=no $c >/dev/null; docker stop -t 20 $c >/dev/null; done", 120); log("freed", h)
for h in state["started_nodes"]: free(h)
left = [h for h in OURS if h != "10.20.235.133" and not os.path.exists(H + "/hands_off")]   # speech_node-39 serves the render session: never stop it
for _ in range(36):            # our 6 shared nodes: free each once nobody uses it (night chain may still run), up to 6 h
    for h in list(left):
        if busy(h) == 0 and (time.sleep(60) or busy(h) == 0): free(h); left.remove(h)
    if not left: break
    time.sleep(240)
if left: log("still in use by the night chain, left up:", left)
for d in DOMS: sh(f"cd {CODE} && python3 eval_duplex.py {OUT}/{slug(d)} > {H}/metrics_{slug(d)}.txt 2>&1", 1200)
R = progress(); log("FINAL", " | ".join(f"{d} {ok}/{n} {h:.1f}h" for d, n, ok, h in R)); log("OVERNIGHT_DONE")
