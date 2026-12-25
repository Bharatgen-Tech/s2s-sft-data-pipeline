"""Overnight chain, 24-25 Dec 2026 (user: BFSI -> chit-chat -> 40k caller-first dialogues + audio, over the night).
Runs on the balancer machine as the user; fsx writes go through root docker containers. State in night_state.json,
so a restart resumes at the phase it was in. Log: night.log next to this file.

  1 wait for the BFSI render (BFSI_v3/render_full) to finish
  2 GPT nodes -> gpt-oss (repair + barge-in words); render nodes -> chit-chat render of the 78k passed
  3 wait for the chit-chat render
  4 render nodes -> gpt-oss too; 40k caller-first dialogue run (prompt_gen_v3, run_parallel.py) on all gpt-oss servers,
    then one retry round of review/failed calls (--retry-failed), as for the 110k
  5 prep the 40k render (prep_full.py, 92 voices, parts caller40k_<part>); all nodes but <node> back to Drama 3;
    40k render to s3://.../BFSI_v2/caller40k_<part>/; chit-chat dialogues that passed in the repair are added and rendered too
  6 wait for both renders; write the summary
"""
import json, os, subprocess, sys, time

H = os.path.dirname(os.path.abspath(__file__))
T = "/fsx/speech_data/team_folders/dhruv.patil"
BF, CC = f"{T}/BFSI_v3", f"{T}/chitchat_v2"
P40 = "/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release/BFSI/results/scenarios_40k_caller_first_2026-12-24/scripts"
O40 = f"{T}/BFSI_v3_caller40k/dialogues"; R40 = f"{BF}/render_caller40k"
NIGHT = f"{T}/BFSI_v3/scripts/night"          # copies of these scripts, readable from every node
LB = "/nvme/dhruv.patil_text_data/chitchat_v2/lb/backends.txt"; LLM = os.environ.get("LLM", "http://127.0.0.1:8110/v1/chat/completions")
# Nodes come from nodes.env next to this file (not in git): lines GPT=ip ip ..., REN=ip ip ..., KEEP=ip
_N = dict(l.strip().split("=", 1) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "nodes.env")) if "=" in l and not l.startswith("#"))
GPT = _N.get("GPT", "").split(); REN = _N.get("REN", "").split()   # GPT: gpt-oss nodes first; REN: render nodes
KEEP = _N.get("KEEP", "")   # stays gpt-oss to the end of the 40k render (repair, barge-in words)
SSH = ["ssh", "-o", "ConnectTimeout=15", "-o", "BatchMode=yes"]
ST = f"{H}/night_state.json"; LOG = open(f"{H}/night.log", "a")


def log(*x):
    LOG.write(time.strftime("%Y-%m-%d %H:%M:%S IST ") + " ".join(str(y) for y in x) + "\n"); LOG.flush()


def sh(cmd, timeout=None):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr).strip()


def ssh(n, cmd, timeout=1800):
    try:
        r = subprocess.run(SSH + [n, cmd], capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def par(fn, items):
    """run fn(item) for every item at once; returns {item: result}"""
    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(len(items) or 1) as ex:
        return dict(zip(items, ex.map(fn, items)))


def root(cmd, timeout=None):
    """a command as root with /fsx writable (fsx is written only this way)"""
    return sh(["docker", "run", "--rm", "--label", "owner=dhruv.patil", "--name", f"dhruv.patil-night-{int(time.time()*1000)%10**8}",
               "--network", "host", "-v", "/fsx:/fsx", "-v", "/nvme:/nvme:ro", "python:3.10", "bash", "-c", cmd], timeout)


def queue_left(r):
    """(jobs, done + failed) of a render queue"""
    try:
        j = sum(1 for l in open(f"{r}/jobs.tsv") if l.strip())
        return j, len(os.listdir(f"{r}/done")) + len(os.listdir(f"{r}/failed"))
    except FileNotFoundError:
        return 0, 0


def running(name):
    return sh(f"docker ps -q --filter name=^{name}$")[1] != ""


def state():
    return json.load(open(ST)) if os.path.exists(ST) else {"phase": 1}


def save(s):
    json.dump(s, open(ST + ".tmp", "w")); os.replace(ST + ".tmp", ST)


def lb_add(nodes):
    have = set(l.strip() for l in open(LB) if l.strip())
    with open(LB, "a") as f:
        for n in nodes:
            for g in range(8):
                if f"{n}:{8100+g}" not in have: f.write(f"{n}:{8100+g}\n")


def lb_set(nodes):
    open(LB + ".tmp", "w").write("".join(f"{n}:{8100+g}\n" for n in nodes for g in range(8))); os.replace(LB + ".tmp", LB)


def gptoss_up(n):
    return ssh(n, 'n=0; for g in 0 1 2 3 4 5 6 7; do curl -s -m 2 localhost:$((8100+g))/v1/models | grep -q gpt-oss && n=$((n+1)); done; echo $n')[1] == "8"


def to_gptoss(n):
    if gptoss_up(n): log("  gpt-oss", n, "already up"); return True
    rc, out = sh(["bash", f"{H}/start_gptoss_node.sh", n], timeout=1800)
    log("  gpt-oss", n, out.splitlines()[-1] if out else rc); return out.endswith("8/8")


def to_drama3(n):
    """stop our gpt-oss there, start our stopped Drama 3 containers again, wait for 8 servers"""
    rc, out = ssh(n, 'for g in 0 1 2 3 4 5 6 7; do docker update --restart=no dhruv.patil-gptoss-$g >/dev/null 2>&1; docker stop -t 20 dhruv.patil-gptoss-$g >/dev/null 2>&1; done; sleep 10; '
                     'for c in $(docker ps -aq --filter label=owner=dhruv.patil --filter name=dhruv-d3-); do docker start $c >/dev/null; done; '
                     'for i in $(seq 1 90); do up=0; for g in 0 1 2 3 4 5 6 7; do curl -s -m 2 localhost:$((8020+g))/v1/models >/dev/null && up=$((up+1)); done; [ $up = 8 ] && break; '
                     '[ $i = 45 ] && for g in 0 1 2 3 4 5 6 7; do curl -s -m 2 localhost:$((8020+g))/v1/models >/dev/null || docker restart dhruv-d3-$g >/dev/null; done; sleep 10; done; echo drama3 $up/8', 2400)
    log("  drama3", n, out.splitlines()[-1] if out else rc); return out.endswith("8/8")


def start_cc(n, extra="", force=False):
    if not force and ssh(n, "docker ps -q --filter name=^dhruv.patil-cc-render$")[1]: log("  cc render", n, "already running"); return True
    rc, out = ssh(n, f"{extra} bash {NIGHT}/start_cc_node.sh 2>&1 | tail -1"); log("  cc render", n, out); return rc == 0


def stop_whisper_and_bfsi(n):
    ssh(n, "for c in dhruv.patil-whisper dhruv.patil-bfsi-render; do docker update --restart=no $c >/dev/null 2>&1; docker stop -t 10 $c >/dev/null 2>&1; done")


def main():
    s = state(); log("night.py start, phase", s["phase"])
    while s["phase"] < 11:
        p = s["phase"]
        if p >= 7: later(s); continue
        if p == 1:                                    # BFSI render
            j, d = queue_left(f"{BF}/render_full")
            if j and d >= j:
                log(f"BFSI render finished: {d}/{j}"); s["phase"] = 2; save(s); continue
            time.sleep(120); continue
        if p == 2:
            log("phase 2: GPT nodes -> gpt-oss, render nodes -> chit-chat render")
            ok = par(to_gptoss, GPT); lb_add([n for n in GPT if ok[n]])
            root(f"echo 2400 > {CC}/dialogues/repair_slots.txt")
            par(stop_whisper_and_bfsi, REN); par(lambda n: start_cc(n, "PER_SERVER=12"), REN)
            s["phase"] = 3; save(s); continue
        if p == 3:                                    # chit-chat render (78k passed)
            j, d = queue_left(f"{CC}/render_full")
            if j and d >= j:
                log(f"chit-chat render finished: {d}/{j}"); s["phase"] = 4; save(s); continue
            time.sleep(120); continue
        if p == 4:
            if not s.get("text_started"):
                log("phase 4: render nodes -> gpt-oss; 40k caller-first dialogue run")
                par(lambda n: ssh(n, "docker update --restart=no dhruv.patil-cc-render >/dev/null 2>&1; docker stop -t 10 dhruv.patil-cc-render >/dev/null 2>&1"), REN)
                ok = par(to_gptoss, REN); lb_add([n for n in REN if ok[n]])
                nodes = len(set(l.split(":")[0] for l in open(LB) if l.strip()))
                slots = min(2400, 150 * nodes)   # ~0.55 GB RAM per generator process on this machine (2 TB)
                root(f"mkdir -p {O40}"); sh("docker rm -f dhruv.patil-dlg-caller40k >/dev/null 2>&1")
                rc, out = sh(["docker", "run", "-d", "--name", "dhruv.patil-dlg-caller40k", "--label", "owner=dhruv.patil", "--network", "host",
                              "--ulimit", "nofile=1048576:1048576", "-v", "/fsx:/fsx", "python:3.10", "bash", "-c",
                              f"cd {BF}/scripts/prompt_gen_v3 && python3 run_parallel.py --scripts-root {P40} --out-root {O40} "
                              f"--servers http://127.0.0.1:8110/v1={slots} --parts 10k,20k,30k,40k --shards 128 --batch-size 16 --workers 16; chmod -R a+rX {O40}"])
                log("  40k dialogue run started,", nodes, "gpt-oss nodes,", slots, "slots", rc, out[:80])
                s["text_started"] = 1; save(s); time.sleep(300); continue
            if running("dhruv.patil-dlg-caller40k"): time.sleep(120); continue
            if not s.get("retry_started"):
                log("  40k first round finished:", sh(f"tail -2 {O40}/driver.log")[1][-300:])
                nodes = len(set(l.split(":")[0] for l in open(LB) if l.strip()))
                sh("docker rm dhruv.patil-dlg-caller40k-1 >/dev/null 2>&1; docker rename dhruv.patil-dlg-caller40k dhruv.patil-dlg-caller40k-1")
                rc, out = sh(["docker", "run", "-d", "--name", "dhruv.patil-dlg-caller40k", "--label", "owner=dhruv.patil", "--network", "host",
                              "--ulimit", "nofile=1048576:1048576", "-v", "/fsx:/fsx", "python:3.10", "bash", "-c",
                              f"cd {BF}/scripts/prompt_gen_v3 && python3 run_parallel.py --scripts-root {P40} --out-root {O40} "
                              f"--servers http://127.0.0.1:8110/v1={min(1200, 80 * nodes)} --parts 10k,20k,30k,40k --shards 64 --batch-size 16 --workers 16 -- --retry-failed; chmod -R a+rX {O40}"])
                log("  40k retry round started", rc, out[:80]); s["retry_started"] = 1; save(s); time.sleep(300); continue
            log("  40k retry round finished:", sh(f"tail -2 {O40}/driver.log")[1][-300:])
            s["phase"] = 5; save(s); continue
        if p == 5:
            log("phase 5: prep the 40k render; nodes back to Drama 3")
            rc, out = root(f"mkdir -p {R40} && cd {NIGHT} && for p in 10k 20k 30k 40k; do python3 -I prep_full.py {O40} {P40} {R40}/voices_caller40k.tsv {R40} $p > {R40}/prep_$p.log 2>&1 & done; wait; "
                           f"python3 -I {NIGHT}/rename_parts.py {R40} caller40k_", timeout=7200)
            log("  prep:", out[-400:])
            back = [n for n in GPT + REN if n != KEEP]
            ok = par(to_drama3, back)
            lb_set([KEEP])                    # gpt-oss stays on <node> only (repair, barge-in words)
            env = f"ROOT=render_caller40k CNAME=dhruv.patil-c40k-render"
            par(lambda n: log("  40k render", n, ssh(n, f"{env} bash {NIGHT}/start_render_node.sh 2>&1 | tail -1")[1]), [n for n in back if ok[n]])
            s["phase"] = 6; save(s); continue
        if p == 6:
            if not s.get("cc2_started") and not running("dhruv.patil-cc-repair"):
                # one more try for chit-chat dialogues that failed (mostly barge.py's "speaker still finishes the sentence" check)
                rc, out = root(f"cd {CC}/render_full && n=0; for f in $(ls failed); do mv failed/$f failed_once_$f 2>/dev/null; rm -f claims/$f; n=$((n+1)); done; "
                               f"mkdir -p failed_first_try && mv failed_once_* failed_first_try/ 2>/dev/null; echo requeued $n")
                log("  chit-chat failures requeued once:", out)
                rc, out = root(f"python3 -I {CC}/scripts/render_cc/prep_cc.py {CC}/dialogues {BF}/render_full/voices_bfsi_24dec.tsv {CC}/render_full --status passed", timeout=7200)
                log("  repair finished; repaired dialogues added to the chit-chat queue:", out.splitlines()[0] if out else rc)
                nodes = [n for n in GPT + REN if ssh(n, "curl -s -m 3 localhost:8020/v1/models >/dev/null && echo up")[1] == "up"]
                par(lambda n: start_cc(n, "PER_SERVER=4", force=True), nodes); s["cc2_started"] = 1; save(s)
            j1, d1 = queue_left(R40); j2, d2 = queue_left(f"{CC}/render_full")
            if j1 and d1 >= j1 and s.get("cc2_started") and d2 >= j2:
                log(f"40k render and chit-chat done: 40k {d1}/{j1}, chit-chat {d2}/{j2}"); s["phase"] = 7; s["t7"] = time.time(); save(s); continue
            time.sleep(180); continue


def free(n):
    rc, out = ssh(n, 'ids=$(docker ps -q --filter label=owner=dhruv.patil); for c in $ids; do docker update --restart=no $c >/dev/null 2>&1; done; '
                     '[ -n "$ids" ] && docker stop -t 20 $ids >/dev/null; echo "stopped $(echo $ids | wc -w), GPU MiB used: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr "\\n" " ")"')
    log("  freed", n, out)


P30 = "/fsx/priti.raychoudhury/ASR_LLM_analysis/S2S_prompt_acoustic_mapping/S2S_dec_release/BFSI/results/scenarios_30k_altid_2026-12-24/scripts"
O30 = f"{T}/BFSI_v3_altid30k/dialogues"; R30 = f"{BF}/render_altid30k"; PARTS30 = ["10k", "20k", "30k"]


def ready30():
    """the 30k altid set is complete: every part has scripts and metadata, and the build wrote counts.json after its checks"""
    try:
        return os.path.exists(os.path.join(os.path.dirname(P30), "counts.json")) and all(
            os.listdir(f"{P30}/{p}/metadata") and any(d.startswith("S") for d in os.listdir(f"{P30}/{p}")) for p in PARTS30)
    except FileNotFoundError:
        return False


def later(s):
    """phases 7-10 (user 25 Dec 04:40: "chain this also"): the 30k altid set, dialogues then audio, then free every GPU"""
    p = s["phase"]
    if p == 7:
        if not ready30():
            if time.time() - s.get("t7", time.time()) > 12 * 3600:
                log("30k altid scripts still not there after 12 h: stopping the balancer, chain ends")
                sh("docker update --restart=no dhruv.patil-gptoss-lb; docker stop dhruv.patil-gptoss-lb"); s["phase"] = 11; save(s); return
            if not s.get("w7"):
                # user: free GPU memory when it is not needed. Stop our containers now (the balancer on this machine stays);
                # phase 7 starts gpt-oss again and phase 9 restarts the stopped Drama 3 containers when the 30k scripts arrive
                log("phase 7: 40k audio done, 30k altid scripts not there yet: freeing every GPU while waiting for", P30)
                par(free, GPT + REN); s["w7"] = 1; save(s)
            time.sleep(300); return
        log("phase 7: 30k altid scripts found; all nodes -> gpt-oss; 30k dialogue run")
        par(lambda n: ssh(n, "for c in dhruv.patil-c40k-render dhruv.patil-cc-render; do docker update --restart=no $c >/dev/null 2>&1; docker stop -t 10 $c >/dev/null 2>&1; done"), GPT + REN)
        ok = par(to_gptoss, GPT + REN); lb_set([n for n in GPT + REN if ok[n]])
        nodes = sum(ok.values()); root(f"mkdir -p {O30}"); sh("docker rm -f dhruv.patil-dlg-altid30k >/dev/null 2>&1")
        rc, out = sh(["docker", "run", "-d", "--name", "dhruv.patil-dlg-altid30k", "--label", "owner=dhruv.patil", "--network", "host",
                      "--ulimit", "nofile=1048576:1048576", "-v", "/fsx:/fsx", "python:3.10", "bash", "-c",
                      f"cd {BF}/scripts/prompt_gen_v3 && python3 run_parallel.py --scripts-root {P30} --out-root {O30} "
                      f"--servers http://127.0.0.1:8110/v1={min(2400, 150 * nodes)} --parts {','.join(PARTS30)} --shards 128 --batch-size 16 --workers 16; chmod -R a+rX {O30}"])
        log("  30k dialogue run started on", nodes, "nodes", rc, out[:60]); s["phase"] = 8; save(s); time.sleep(300); return
    if p == 8:
        if running("dhruv.patil-dlg-altid30k"): time.sleep(120); return
        if not s.get("r30"):
            log("  30k first round finished:", sh(f"tail -1 {O30}/driver.log")[1][-200:])
            sh("docker rm dhruv.patil-dlg-altid30k-1 >/dev/null 2>&1; docker rename dhruv.patil-dlg-altid30k dhruv.patil-dlg-altid30k-1")
            nodes = len(set(l.split(":")[0] for l in open(LB) if l.strip()))
            rc, out = sh(["docker", "run", "-d", "--name", "dhruv.patil-dlg-altid30k", "--label", "owner=dhruv.patil", "--network", "host",
                          "--ulimit", "nofile=1048576:1048576", "-v", "/fsx:/fsx", "python:3.10", "bash", "-c",
                          f"cd {BF}/scripts/prompt_gen_v3 && python3 run_parallel.py --scripts-root {P30} --out-root {O30} "
                          f"--servers http://127.0.0.1:8110/v1={min(1200, 80 * nodes)} --parts {','.join(PARTS30)} --shards 64 --batch-size 16 --workers 16 -- --retry-failed; chmod -R a+rX {O30}"])
            log("  30k retry round started", rc); s["r30"] = 1; save(s); time.sleep(300); return
        log("  30k retry round finished:", sh(f"tail -1 {O30}/driver.log")[1][-200:]); s["phase"] = 9; save(s); return
    if p == 9:
        log("phase 9: prep the 30k render (92 voices, parts altid30k_<part>); all nodes -> Drama 3")
        rc, out = root(f"mkdir -p {R30} && cp {R40}/voices_caller40k.tsv {R30}/voices_altid30k.tsv && cd {NIGHT} && for p in {' '.join(PARTS30)}; do "
                       f"python3 -I prep_full.py {O30} {P30} {R30}/voices_altid30k.tsv {R30} $p > {R30}/prep_$p.log 2>&1 & done; wait; python3 -I {NIGHT}/rename_parts.py {R30} altid30k_", timeout=7200)
        log("  prep:", out[-300:])
        ok = par(to_drama3, GPT + REN)
        env = "ROOT=render_altid30k CNAME=dhruv.patil-a30k-render"
        par(lambda n: log("  30k render", n, ssh(n, f"{env} bash {NIGHT}/start_render_node.sh 2>&1 | tail -1")[1]), [n for n in GPT + REN if ok[n]])
        s["phase"] = 10; save(s); return
    if p == 10:
        j, d = queue_left(R30)
        if j and d >= j:
            log(f"ALL DONE: 30k altid render {d}/{j}; freeing every GPU of ours")
            par(free, GPT + REN); sh("docker update --restart=no dhruv.patil-gptoss-lb; docker stop dhruv.patil-gptoss-lb")
            s["phase"] = 11; save(s); return
        time.sleep(180); return


if __name__ == "__main__":
    main()
