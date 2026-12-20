#!/usr/bin/env python3
"""Folder of dialogue JSONs -> audio with Fish Audio Drama 3 (cloned Indian voices) -> output folder. Runs ON the GPU node (10.20.241.38); use dialogues_to_audio.sh to start it over ssh.
  python3 dialogues_to_audio.py <dialogue_dir> <out_dir> [--servers auto|docker:0,1,..|url:http://..] [--personas p.json] [--limit N] [--overwrite] [--keep-work]
Input : any folder (searched recursively; folders starting with '_' such as _failed/_judge/_review, 'logs' and report*/source_map* files are skipped) of dialogue files: {"utterances":[{"speaker":"S1"|"S2","text":"[calm, warm] Hello ...", "kind":"turn|backchannel|interruption|continuation", "pause_ms":500, ...}]}
        S2 = agent (speaks first), S1 = customer; inline [emotion tags] in the text are used; 'kind' and 'pause_ms' (negative = overlap) control backchannels / interruptions / gaps.
Output: <out_dir>/<name>/{dialogue.wav (stereo: S1 left, S2 right), dialogue_mono.wav, timeline.json (per-turn text, tags, start/end, voices), dialogue.json (your input file)} ; <out_dir>/manifest.csv ; <out_dir>/failed.txt (only if something failed). <name> = file name without .json (folder path added with '__' if two files share a name).
Voices: speaker name / gender / age are not in these files, so they are guessed (agent name from 'this is NAME from', 'sir'/'madam' for the customer, else a hash); override with --personas p.json {"<name>": {"S1": {"name":..,"gender":"male","age":45}, "S2": {...}}}.
Fixed voices: --agent-voice <id> and/or --customer-voice <id>[,<id>,...] use that voice (or a comma-separated pool: each dialogue gets one of them) for the agent (S2) / customer (S1) in EVERY dialogue (ids: --list-voices [filter], 435 voices from SIES, Svarah, IndicTTS, IndicTIMIT, bgstudio); a speaker without an option gets the guessed/pool voice as before.
Resumable: dialogues that already have dialogue.wav in <out_dir> are skipped (--overwrite to redo)."""
import argparse, random, hashlib, os, sys, json, glob, shutil, subprocess, time, re, csv, urllib.request
H = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("indir", nargs="?"); ap.add_argument("outdir", nargs="?"); ap.add_argument("--variants", type=int, default=1, help="render every dialogue N times (name__v1 .. name__vN), each with a different agent+customer voice pair taken from the --agent-voice/--customer-voice pools"); ap.add_argument("--agent-voice", default="", help="voice_id used for the AGENT (S2); several separated by commas = a pool (each dialogue gets one of them); see --list-voices"); ap.add_argument("--customer-voice", default="", help="voice_id used for the CUSTOMER (S1) in every dialogue"); ap.add_argument("--list-voices", nargs="?", const="", default=None, metavar="FILTER", help="print the voice ids (optionally only rows containing FILTER, e.g. female, Svarah, tamil) and exit"); ap.add_argument("--voice-registry", default=f"{H}/voice_registry.jsonl"); ap.add_argument("--servers", default="auto", help="auto = every live dhruv-d3-<gpu> container on this node; docker:0,1,..; url:http://127.0.0.1:8020[,..] (needs --python)")
ap.add_argument("--python", default="/nvme/dhruv_gen/venv/bin/python"); ap.add_argument("--pool", default=f"{H}/voice_pool_new.jsonl"); ap.add_argument("--personas", default=""); ap.add_argument("--workers", type=int, default=64); ap.add_argument("--base-port", type=int, default=8020)
ap.add_argument("--assemble-procs", type=int, default=8); ap.add_argument("--out-pause", default="0.18"); ap.add_argument("--out-keep", default="0.12"); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--overwrite", action="store_true"); ap.add_argument("--keep-work", action="store_true"); ap.add_argument("--work", default="")
ap.add_argument("--procs", type=int, default=8, help="with --servers file:<list>: renderer processes sharing all servers (load follows the live list)"); ap.add_argument("--per-server", type=int, default=48)
a = ap.parse_args()
REG = {x["voice_id"]: x for x in (json.loads(l) for l in open(a.voice_registry))} if os.path.exists(a.voice_registry) else {}
if a.list_voices is not None:
    print(f"{'voice_id':32s} {'dataset':18s} {'gender':7s} {'age_group':9s} accent / state")
    for v in REG.values():
        row = f"{v['voice_id']:32s} {v['dataset']:18s} {v['gender']:7s} {v['age_group']:9s} {v['accent']} {v['state']}".rstrip()
        if a.list_voices.lower() in row.lower(): print(row)
    sys.exit(0)
if not (a.indir and a.outdir): ap.error("indir and outdir are required (or use --list-voices)")
for who, vids in (("--agent-voice", a.agent_voice), ("--customer-voice", a.customer_voice)):
    for vid in [x.strip() for x in vids.split(",") if x.strip()]:
        if vid not in REG: sys.exit(f"{who} '{vid}' is not a known voice id. List them with:  python3 dialogues_to_audio.py --list-voices [filter]")
_ag = {x.strip() for x in a.agent_voice.split(",") if x.strip()}; _cu = {x.strip() for x in a.customer_voice.split(",") if x.strip()}
if _ag and _ag == _cu and len(_ag) == 1: sys.exit("agent and customer voice are the same: choose two different voices")
T0 = time.time(); indir = os.path.abspath(a.indir); outdir = os.path.abspath(a.outdir); os.makedirs(outdir, exist_ok=True); work = a.work or f"{outdir}/_work"
def sh(c, **k): return subprocess.run(c, **k)
def live_gpus():
    r = subprocess.run(["docker", "ps", "--filter", "name=dhruv-d3-", "--format", "{{.Names}}"], capture_output=True, text=True)
    if r.returncode: sys.exit("docker is not usable here (run this on the GPU node, 10.20.241.38): " + r.stderr[-200:])
    ok = []
    for g in sorted(int(n.replace("dhruv-d3-", "")) for n in r.stdout.split()):
        try: urllib.request.urlopen(f"http://127.0.0.1:{a.base_port + g}/v1/models", timeout=3).read(); ok.append(g)
        except Exception: pass
    return ok
def servers():
    kind, _, val = a.servers.partition(":")
    if a.servers == "auto":
        g = live_gpus()
        if not g: sys.exit("no live Drama 3 servers (containers dhruv-d3-<gpu>): start them first with  bash run_node.sh serve")
        kind, val = "docker", ",".join(map(str, g))
    if kind == "file": return [([a.python], "FILE:" + val) for _ in range(a.procs)]
    if kind == "docker": return [(["docker", "exec", "-e", "HOME=/tmp", "--user", f"{os.getuid()}:{os.getgid()}", f"dhruv-d3-{g}", a.python], f"http://127.0.0.1:{a.base_port + int(g)}") for g in val.split(",")]
    return [([a.python], u) for u in val.split(",")]
# 1. collect dialogue files
found = []
for root, dirs, files in os.walk(indir):
    dirs[:] = sorted(d for d in dirs if not d.startswith("_") and d != "logs")
    for f in sorted(files):
        if not f.endswith(".json") or f.startswith(("report", "source_map", "timeline")): continue
        p = os.path.join(root, f)
        try: u = json.load(open(p))["utterances"]; assert u and all(isinstance(x, dict) and x.get("speaker") in ("S1", "S2") and x.get("text") for x in u)
        except Exception: print(f"skipped (not a dialogue file): {os.path.relpath(p, indir)}"); continue
        found.append(p)
names = {}
for p in found:
    n = os.path.splitext(os.path.basename(p))[0]
    if n in names: n = os.path.splitext(os.path.relpath(p, indir))[0].replace("/", "__")
    names[n] = p
todo = {n: p for n, p in names.items() if a.overwrite or not os.path.exists(f"{outdir}/{n}/dialogue.wav")}
if a.limit: todo = dict(list(todo.items())[: a.limit])
VAR = {}; PAIRS = {}
if a.variants > 1:
    AP = list(dict.fromkeys(x.strip() for x in a.agent_voice.split(",") if x.strip())); CP = list(dict.fromkeys(x.strip() for x in a.customer_voice.split(",") if x.strip()))
    npairs = len([1 for x in AP for y in CP if x != y])
    if npairs < 2: sys.exit("--variants needs voice pools: give --agent-voice and --customer-voice with several comma-separated ids (at least 2 different agent+customer pairs)")
    if a.variants > npairs: print(f"warning: --variants {a.variants} but only {npairs} different agent+customer pairs: some variants will repeat a pair", flush=True)
    exp = {}
    for n, p in names.items():
        for i in range(1, a.variants + 1):
            v = f"{n}__v{i}"
            if a.overwrite or not os.path.exists(f"{outdir}/{v}/dialogue.wav"): exp[v] = p; VAR[v] = (n, i)
    todo = dict(list(exp.items())[: a.limit * a.variants]) if a.limit else exp
    names = {f"{n}__v{i}": p for n, p in names.items() for i in range(1, a.variants + 1)}
    for n in {b for b, _ in VAR.values()}:
        pr = [(x, y) for x in AP for y in CP if x != y]; random.Random(int(hashlib.md5(n.encode()).hexdigest(), 16)).shuffle(pr); PAIRS[n] = pr
print(f"{len(names)} dialogues in {indir}; {len(names) - len(todo)} already done; rendering {len(todo)}", flush=True)
if not todo: sys.exit(0)
SV = servers(); print(f"{len(SV)} Drama 3 server(s); output {outdir}", flush=True)
# 2. convert to renderer input (guessed personas unless --personas)
shutil.rmtree(work, ignore_errors=True); os.makedirs(f"{work}/in/S00")
for n, p in todo.items(): shutil.copy(p, f"{work}/in/S00/{n}.json")
pers = {}
if a.personas:
    for k, v in json.load(open(a.personas)).items():
        b = os.path.splitext(os.path.basename(k))[0]; pers[f"S00/{b}"] = v
        for vn, (bn, _) in VAR.items():
            if bn == b: pers[f"S00/{vn}"] = v
json.dump(pers, open(f"{work}/personas.json", "w"))
r = sh([sys.executable, "-I", f"{H}/linguist_to_dialogues.py", f"{work}/in", f"{work}/src", "--personas", f"{work}/personas.json"], capture_output=True, text=True)
if r.returncode: sys.exit("conversion failed: " + r.stderr[-400:])
smap = json.load(open(f"{work}/src/source_map.json")); ids = sorted(int(k[1:]) for k in smap)
for sid, v in smap.items():                       # variants: give every copy its own agent+customer pair
    nm = v["source"].split("/", 1)[1]
    if nm in VAR:
        b, i = VAR[nm]; ag, cu = PAIRS[b][(i - 1) % len(PAIRS[b])]; f = f"{work}/src/{sid}.json"; r_ = json.load(open(f)); r_["fixed_voices"] = {"S2": ag, "S1": cu}; json.dump(r_, open(f, "w"), ensure_ascii=False, indent=1)
# 3. render on all servers (each takes its share of the dialogues)
ps = [subprocess.Popen(cmd + ["-I", f"{H}/drama3_render.py", f"{work}/src", f"{work}/audio", *(["--url-file", url[5:], "--per-server", str(a.per_server), "--procs", str(len(SV))] if url.startswith("FILE:") else ["--url", url]), "--shard", f"{i}/{len(SV)}", "--workers", str(a.workers), "--pool", a.pool, "--inline-tags"] + (["--agent-voice", a.agent_voice] if a.agent_voice else []) + (["--customer-voice", a.customer_voice] if a.customer_voice else []) + (["--accent", os.environ["D3_ACCENT"]] if "D3_ACCENT" in os.environ else []) + ["--voice-registry", a.voice_registry,  "--out-pause", a.out_pause, "--out-keep", a.out_keep],
                     stdout=open(f"{work}/render_{i}.log", "w"), stderr=subprocess.STDOUT) for i, (cmd, url) in enumerate(SV)]
if [p.wait() for p in ps] != [0] * len(ps): sys.exit(f"the renderer failed, see {work}/render_*.log (kept)")
# 4. assemble stereo + mono (overlaps, backchannels, pauses) in parallel
n_ = max(1, min(a.assemble_procs, len(ids)))
ps = [subprocess.Popen(SV[i % len(SV)][0] + ["-I", f"{H}/reassemble.py", f"{work}/audio", f"{work}/final", "--ids", ",".join(str(x) for x in ids[i::n_])], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for i in range(n_)]
[p.wait() for p in ps]
# 5. output folders + manifest
rows, failed = [], []
for sid, v in smap.items():
    name = v["source"].split("/", 1)[1]; d = f"{work}/final/{sid}"
    if not os.path.exists(f"{d}/dialogue.wav"): failed.append(name); continue
    o = f"{outdir}/{name}"; os.makedirs(o, exist_ok=True)
    for fn in ("dialogue.wav", "dialogue_mono.wav", "timeline.json"): shutil.copy(f"{d}/{fn}", f"{o}/{fn}")
    shutil.copy(todo[name], f"{o}/dialogue.json"); t = json.load(open(f"{o}/timeline.json")); tl = t["timeline"]
    rows.append([name, t["duration_s"], len(tl), tl[0].get("persona_ref"), tl[1].get("persona_ref") if len(tl) > 1 else "", "; ".join(t.get("assembly_notes", []))[:200]])
old = list(csv.reader(open(f"{outdir}/manifest.csv"))) [1:] if os.path.exists(f"{outdir}/manifest.csv") else []
keep = [r_ for r_ in old if r_[0] not in {x[0] for x in rows}]
with open(f"{outdir}/manifest.csv", "w", newline="") as fh: w = csv.writer(fh); w.writerow(["name", "duration_s", "turns", "voice_turn0", "voice_turn1", "assembly_notes"]); w.writerows(keep + rows)
if failed: open(f"{outdir}/failed.txt", "w").write("\n".join(failed) + "\n")
if not a.keep_work: shutil.rmtree(work, ignore_errors=True)
print(f"DONE: {len(rows)} dialogues, {sum(r_[1] for r_ in rows) / 3600:.2f} h audio, {len(failed)} failed, {(time.time() - T0) / 60:.1f} min -> {outdir}" + (f"  (failed names in {outdir}/failed.txt)" if failed else ""), flush=True)
