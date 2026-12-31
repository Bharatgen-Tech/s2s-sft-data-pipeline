"""Watchdog for the judged multi-domain run (27 Dec 2026). Every 20 min, no LLM calls:
- judge servers: health-check every judge host; restart a dead container; drop a URL that stays dead, re-add it when healthy
- generators: 12 running?
- data written in the window: crash share, pass rate, service-vs-chat mix (written and passed), top failure reasons, hours/day
- safety: any status=pass without a Qwen judge pass -> set to fail (and alert)
- writes watch_report.md (latest) and appends alerts to watch_alerts.log
Usage: nohup python3 watch.py > ../logs/watch.out 2>&1 &"""
import os
import json, glob, os, time, subprocess, collections, re
OK_SHARED = {"10.20.204.252", "10.20.176.23"}   # node-31: user OK alongside Vansh job (node-27 lost to vritika SLURM job 28 Dec 14:20)
H = "/nvme/dhruv.patil_text_data/multidomain_night"; OUT = H + "/out_judged"; JU = H + "/judge_urls.txt"; HOSTS = H + "/judge_hosts.txt"
EVERY = 300   # 28 Dec: 5 min, under the 10-min idle release of running holds
WIN = 1200   # stats window stays 20 min
def sh(c, t=60):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout
    except Exception: return ""
def alive(h): return '"judge"' in sh(f"curl -s -m6 {h}:8200/v1/models", 15)
def ts(): return time.strftime("%d %b %H:%M")
dead_since = {}; offs = {}
while True:
    t0 = time.time(); A = []; R = [f"# Watchdog report {ts()}"]
    # judges
    hosts = set(re.findall(r"//([\d.]+):8200", open(JU).read())) | set(open(HOSTS).read().split() if os.path.exists(HOSTS) else [])
    st = json.load(open(H + "/state.json")); pass   # 29 Dec: state.json judge_nodes brought back nodes we had left; judge_hosts.txt is the only list
    # 28 Dec: drop nodes now held by another user's SLURM job (our hold ended) or listed as taken; never restart a judge there
    other = set()   # 29 Dec: ask SLURM per node; the old node-list parse missed jobs on two or more nodes ("ip-10-20-[179-184,181-135]") and our judge sat on supreet's training for an hour
    for _h in sorted(hosts):
        _o = [l for l in sh(f"squeue -h -w ip-{_h.replace('.', '-')} -t R -o %u", 30).split() if l != "dhruv.patil"]
        if _o: other.add(_h)
    taken = set()   # taken_by_other.txt also lists OUR nodes (it guards the old night chain), so it is not used here
    other -= OK_SHARED; taken -= OK_SHARED
    for h in sorted(hosts & (other | taken)):
        sh(f"ssh -n -o BatchMode=yes -o ConnectTimeout=8 {h} 'docker rm -f dhruv.patil-judge'", 60); A.append(f"judge on {h}: node now has another user's job -> our judge removed, node released")
        u = [x for x in open(JU).read().strip().split(",") if x and f"//{h}:" not in x]; open(JU, "w").write(",".join(u))
    hosts -= other | taken
    hosts -= globals().get("GONE", set())
    open(HOSTS, "w").write("\n".join(sorted(hosts)) + "\n")
    up = []
    for h in sorted(hosts):
        if alive(h): up.append(h); dead_since.pop(h, None); continue
        dead_since.setdefault(h, t0)
        cs = sh(f"ssh -n -o BatchMode=yes -o ConnectTimeout=8 {h} 'docker ps -a --filter name=dhruv.patil-judge --format {{{{.Status}}}}'", 30).strip()
        if cs.startswith("Exited"):   # 29 Dec: docker restarts crashes itself (unless-stopped), so "Exited" = a person stopped it. The node is borrowed: leave, never start it again
            sh(f"ssh -n -o BatchMode=yes -o ConnectTimeout=8 {h} 'docker rm -f dhruv.patil-judge'", 60); gone = globals().setdefault("GONE", set()); gone.add(h); open(H + "/hand_removed.txt", "a").write(f"{h} {int(time.time())}\n")
            open("/nvme/dhruv.patil_text_data/night/taken_by_other.txt", "a").write(f"{h}   # someone stopped our judge by hand {time.strftime('%d %b %H:%M')}; do not retake\n"); A.append(f"judge on {h} was stopped by someone -> we left the node")
        elif not cs and "dl-qwen" not in sh(f"ssh -n -o BatchMode=yes -o ConnectTimeout=8 {h} 'docker ps --format {{{{.Names}}}}'", 30): A.append(f"judge on {h}: no container and not downloading")
    cur = [u for u in open(JU).read().strip().split(",") if u]
    keep = [u for u in cur if re.search(r"//([\d.]+):", u).group(1) in up or time.time() - dead_since.get(re.search(r"//([\d.]+):", u).group(1), time.time()) < 1800]
    drain = open(H + "/draining.txt").read().split() if os.path.exists(H + "/draining.txt") else []
    keep = [u for u in keep if re.search(r"//([\d.]+):", u).group(1) not in drain]
    for h in up:
        if h in drain: continue
        if not any(f"//{h}:" in u for u in keep): keep.append(f"http://{h}:8200/v1/chat/completions"); A.append(f"judge {h} healthy -> added")
    if keep and keep != cur: open(JU + ".tmp", "w").write(",".join(keep)); os.replace(JU + ".tmp", JU)
    for u in cur:
        if u not in keep: A.append(f"judge {u} dead >30 min -> removed from list")
    R.append(f"judges up {len(up)}: {', '.join(up)}")
    gens = int(sh("pgrep -fa '[g]en_dom.py' | grep -c out_judged").strip() or 0); R.append(f"generators running {gens}")
    ENGDONE = "OVERNIGHT_DONE" in open(H + "/overnight.log").read()[-20000:]   # 30 Dec: English finished on purpose at 1,000 h/domain; watch the rewrite and SODA instead
    if not ENGDONE:
        if gens < 12: A.append(f"only {gens} generators running")
        if not sh("pgrep -f '[o]vernight.py'").strip(): A.append("overnight.py NOT running")
    else:
        SDONE = os.path.exists(H + "/logs/chain_hinglish.log") and "SODA done" in open(H + "/logs/chain_hinglish.log").read()   # 31 Dec: SODA finished 03:01, watch Hinglish instead
        if not SDONE and int(sh("pgrep -fc '[s]oda_mass.py'").strip() or 0) < 24: A.append("SODA shards below 24")
        if SDONE and int(sh("pgrep -fc '[h]inglish_conv.py'").strip() or 0) < 24: A.append("Hinglish shards below 24")
        import glob as _g, ast as _a
        st=[_a.literal_eval(l.split(" ",1)[1].split("}")[0]+"}") for f in _g.glob("/nvme/dhruv.patil_text_data/hinglish_conv/logs/run_*.log") for l in open(f).readlines()[-1:] if l[:2].isdigit() and "{" in l]
        dn=sum(x.get("done",0) for x in st); nn=sum(x.get("none",0) for x in st)
        if dn+nn>2000 and dn/(dn+nn)<.6: A.append(f"Hinglish pass rate {100*dn/(dn+nn):.0f}% (<60%): check fail reasons")   # 31 Dec: 23% pass went unnoticed overnight
        if sh("pgrep -f '[e]xpress_run.sh'").strip() and len(open(H + "/export/keep.txt").read().split()) > sum(len(f) for _, _, f in os.walk(H + "/out_express")) and int(sh("pgrep -fc '[e]xpress_mass.py'").strip() or 0) < 24: A.append("rewrite shards below 24 before finishing")
    # crashes from generator logs (lines since last check)
    errs = lines = 0; ec = collections.Counter()
    for f in glob.glob(H + "/logs/*.log"):
        if "repair" in f or "judge_" in f: continue
        try:
            with open(f) as fh:
                fh.seek(offs.get(f, os.path.getsize(f) if f not in offs else 0)); new = fh.readlines(); offs[f] = fh.tell()
        except Exception: continue
        for l in new:
            if l.startswith("{"): lines += 1
            if '"err"' in l: errs += 1; ec[(re.search(r'"err": "([^"]{0,70})', l) or [0, "?"])[1]] += 1
    # data in the window
    W = collections.Counter(); P = collections.Counter(); hrs = 0; why = collections.Counter(); bad = 0; dom = collections.Counter(); domp = collections.Counter()
    for f in glob.glob(OUT + "/*/*.json"):
        if os.path.getmtime(f) < t0 - WIN: continue
        try: d = json.load(open(f))
        except Exception: continue
        k = "chat" if d["card"].get("peer_known") else "service"; W[k] += 1; dom[d["card"]["domain"]] += 1
        if d["status"] == "pass":
            if (d["card"].get("judge") or {}).get("verdict") != "pass":
                d["status"] = "fail"; d["review"] = d.get("review", []) + [dict(type="unjudged_pass", issue="watchdog: pass without Qwen judge pass")]; json.dump(d, open(f, "w"), indent=1, ensure_ascii=False); bad += 1; continue
            P[k] += 1; hrs += d["est_seconds"] / 3600; domp[d["card"]["domain"]] += 1
        else:
            for r in d.get("review", []): why[r.get("type")] += 1
            for e in d["card"].get("left_rules") or []: why["rule: " + e[0][:45]] += 1
            for i in (d["card"].get("judge") or {}).get("issues") or []:
                if str(i.get("severity")).lower() == "major": why["judge " + str(i.get("rule"))] += 1
    nw, np_ = sum(W.values()), sum(P.values())
    R.append(f"last {WIN//60} min: written {nw} (service {W['service']*100//max(1,nw)}%), passed {np_} ({np_*100//max(1,nw)}%; service {P['service']*100//max(1,np_)}% of passes), {hrs:.1f} h -> {hrs*86400/WIN:.0f} h/day")
    R.append(f"crashes {errs} of {lines} generator results: {ec.most_common(3)}")
    R.append(f"top failure reasons: {why.most_common(8)}")
    R.append(f"per domain passed: {dict(domp)}")
    if bad: A.append(f"{bad} passes without a judge pass -> set to fail")
    if lines and errs / lines > .05: A.append(f"crash rate {errs*100//lines}% ({ec.most_common(2)})")
    if nw > 50 and np_ / nw < .15: A.append(f"pass rate low: {np_*100//nw}%")
    if np_ > 30 and P["service"] / np_ < .35: A.append(f"service calls only {P['service']*100//np_}% of passes (overall target ~53% from per-domain SVC_T)")
    if nw > 50 and hrs * 86400 / WIN < 200: A.append(f"rate low: {hrs*86400/WIN:.0f} h/day")
    for d0 in sorted(dom):
        if dom[d0] > 20 and domp[d0] / dom[d0] < .1: A.append(f"{d0}: pass {domp[d0]}/{dom[d0]}")
    tot = sum(1 for f in glob.glob(OUT + "/*/*.json"))
    R.append(f"pool files {tot}"); R.append("ALERTS: " + ("; ".join(A) if A else "none"))
    open(H + "/watch_report.md", "w").write("\n".join(R) + "\n")
    if A:
        with open(H + "/watch_alerts.log", "a") as f: f.write(f"{ts()} " + " | ".join(A) + "\n")
    time.sleep(max(60, EVERY - (time.time() - t0)))
