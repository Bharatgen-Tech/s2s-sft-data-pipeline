"""Watchdog for the judged multi-domain run (27 Dec 2026). Every 20 min, no LLM calls:
- judge servers: health-check every judge host; restart a dead container; drop a URL that stays dead, re-add it when healthy
- generators: 12 running?
- data written in the window: crash share, pass rate, service-vs-chat mix (written and passed), top failure reasons, hours/day
- safety: any status=pass without a Qwen judge pass -> set to fail (and alert)
- writes watch_report.md (latest) and appends alerts to watch_alerts.log
Usage: nohup python3 watch.py > ../logs/watch.out 2>&1 &"""
import json, glob, os, time, subprocess, collections, re
H = "/nvme/dhruv.patil_text_data/multidomain_night"; OUT = H + "/out_judged"; JU = H + "/judge_urls.txt"; HOSTS = H + "/judge_hosts.txt"
EVERY = 1200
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
    st = json.load(open(H + "/state.json")); hosts |= set(st.get("judge_nodes", []))
    open(HOSTS, "w").write("\n".join(sorted(hosts)))
    up = []
    for h in sorted(hosts):
        if alive(h): up.append(h); dead_since.pop(h, None); continue
        dead_since.setdefault(h, t0)
        cs = sh(f"ssh -n -o BatchMode=yes -o ConnectTimeout=8 {h} 'docker ps -a --filter name=dhruv.patil-judge --format {{{{.Status}}}}'", 30).strip()
        if cs.startswith("Exited"): sh(f"ssh -n -o BatchMode=yes -o ConnectTimeout=8 {h} 'docker start dhruv.patil-judge'", 60); A.append(f"judge on {h} had exited -> restarted")
        elif not cs and "dl-qwen" not in sh(f"ssh -n -o BatchMode=yes -o ConnectTimeout=8 {h} 'docker ps --format {{{{.Names}}}}'", 30): A.append(f"judge on {h}: no container and not downloading")
    cur = [u for u in open(JU).read().strip().split(",") if u]
    keep = [u for u in cur if re.search(r"//([\d.]+):", u).group(1) in up or time.time() - dead_since.get(re.search(r"//([\d.]+):", u).group(1), time.time()) < 1800]
    for h in up:
        if not any(f"//{h}:" in u for u in keep): keep.append(f"http://{h}:8200/v1/chat/completions"); A.append(f"judge {h} healthy -> added")
    if keep and keep != cur: open(JU + ".tmp", "w").write(",".join(keep)); os.replace(JU + ".tmp", JU)
    for u in cur:
        if u not in keep: A.append(f"judge {u} dead >30 min -> removed from list")
    R.append(f"judges up {len(up)}: {', '.join(up)}")
    gens = int(sh("pgrep -fa '[g]en_dom.py' | grep -c out_judged").strip() or 0); R.append(f"generators running {gens}")
    if gens < 12: A.append(f"only {gens} generators running")
    if not sh("pgrep -f '[o]vernight.py'").strip(): A.append("overnight.py NOT running")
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
        if os.path.getmtime(f) < t0 - EVERY: continue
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
    R.append(f"last {EVERY//60} min: written {nw} (service {W['service']*100//max(1,nw)}%), passed {np_} ({np_*100//max(1,nw)}%; service {P['service']*100//max(1,np_)}% of passes), {hrs:.1f} h -> {hrs*86400/EVERY:.0f} h/day")
    R.append(f"crashes {errs} of {lines} generator results: {ec.most_common(3)}")
    R.append(f"top failure reasons: {why.most_common(8)}")
    R.append(f"per domain passed: {dict(domp)}")
    if bad: A.append(f"{bad} passes without a judge pass -> set to fail")
    if lines and errs / lines > .05: A.append(f"crash rate {errs*100//lines}% ({ec.most_common(2)})")
    if nw > 50 and np_ / nw < .15: A.append(f"pass rate low: {np_*100//nw}%")
    if np_ > 30 and P["service"] / np_ < .35: A.append(f"service calls only {P['service']*100//np_}% of passes (target ~60%)")
    if nw > 50 and hrs * 86400 / EVERY < 200: A.append(f"rate low: {hrs*86400/EVERY:.0f} h/day")
    for d0 in sorted(dom):
        if dom[d0] > 20 and domp[d0] / dom[d0] < .1: A.append(f"{d0}: pass {domp[d0]}/{dom[d0]}")
    tot = sum(1 for f in glob.glob(OUT + "/*/*.json"))
    R.append(f"pool files {tot}"); R.append("ALERTS: " + ("; ".join(A) if A else "none"))
    open(H + "/watch_report.md", "w").write("\n".join(R) + "\n")
    if A:
        with open(H + "/watch_alerts.log", "a") as f: f.write(f"{ts()} " + " | ".join(A) + "\n")
    time.sleep(max(60, EVERY - (time.time() - t0)))
