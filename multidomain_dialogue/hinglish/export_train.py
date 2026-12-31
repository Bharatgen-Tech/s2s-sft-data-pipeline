"""31 Dec: render-ready TRAINING export for the render session. Same rules as eval500: judge-pass (SODA), chai endings patched
(endfix) or excluded, heldout_ids removed, emopunct+qfix applied (punct=true). Parts of 20k talks: train_render/<set>/part_NNN.jsonl,
then part_NNN.done; each part copied to fsx sft-data/train_render/<set>/. Resumable: done parts are skipped. Usage: export_train.py SET THREADS"""
import json,gzip,glob,re,os,sys,subprocess,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,"/nvme/dhruv.patil_text_data/wt_multidomain/multidomain_dialogue/voices")
from emopunct import emopunct
S=sys.argv[1]; TH=int(sys.argv[2]); O=f"/nvme/dhruv.patil_text_data/train_render/{S}/"; os.makedirs(O,exist_ok=True)
FS="/fsx/speech_data/team_folders/dhruv.patil/sft-data/train_render/"
HELD={l.rstrip("\n").split("\t")[-1] for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/eval500/heldout_ids.txt")}
PAT=re.compile(r"चाय|कॉफ़ी|कॉफी|\bchai\b|\btea\b|coffee",re.I)
P={}
if S in ("soda","hinglish"):
    for l in open(f"/nvme/dhruv.patil_text_data/endfix/{S}.jsonl"): p=json.loads(l); P[p["id"]]=p
OK=None
if S=="soda": OK={json.loads(l)["id"] for l in open("/nvme/dhruv.patil_text_data/soda_conv/judged/all.jsonl") if '"pass"' in l}
def rows():
    if S=="multidomain":
        for f in sorted(glob.glob("/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/final/*.jsonl.gz")):
            for l in gzip.open(f,"rt"): yield json.loads(l)
    else:
        src={"soda":"/nvme/dhruv.patil_text_data/soda_conv/out/","hinglish":"/nvme/dhruv.patil_text_data/hinglish_conv/out/"}[S]
        for f in sorted(glob.glob(src+"*.jsonl"),key=lambda x:int(os.path.basename(x)[:-6])):
            for l in open(f):
                if '"utterances"' in l: yield json.loads(l)
st=dict(seen=0,held=0,judge=0,chai=0,patched=0,names=0)
def keep(d):
    st["seen"]+=1
    if d["id"] in HELD: st["held"]+=1; return None
    if OK is not None and d["id"] not in OK: st["judge"]+=1; return None
    c=d.get("card") or {}
    if c.get("caller",{}).get("name") and c["caller"]["name"]==c.get("agent",{}).get("name"): st["names"]+=1; return None
    U=d["utterances"]
    if d["id"] in P: p=P[d["id"]]; d["utterances"]=U[:p["from"]]+p["utterances"]; d["ending_patched"]=True; st["patched"]+=1; return d
    if PAT.search(" ".join(u["text"] for u in U[-3:])) and not PAT.search(" ".join(u["text"] for u in U[:-3])): st["chai"]+=1; return None
    return d
def punct(d):
    U=d["utterances"]; V=[dict(text=u.get("text_tagged") or u["text"],voice=u.get("voice") or u.get("emotion","")) for u in U]
    for u,t in zip(U,emopunct(V)): u["text_tagged"]=t; u["text"]=re.sub(r"\s{2,}"," ",re.sub(r"\[[^\]]*\]","",t)).strip()
    d["punct"]=True; return d
EX=cf.ThreadPoolExecutor(TH); buf=[]; part=0
def flush(buf,part):
    fn=O+f"part_{part:03d}.jsonl"
    if os.path.exists(O+f"part_{part:03d}.done"): return
    D=list(EX.map(punct,buf))
    open(fn,"w").write("".join(json.dumps(d,ensure_ascii=False)+"\n" for d in D)); open(O+f"part_{part:03d}.done","w").write(str(len(D)))
    subprocess.run(["docker","run","--rm","--label","owner=dhruv.patil","--name",f"dhruv.patil-trcp-{S}-{part}","-v","/fsx:/fsx","-v",f"{O}:/o:ro","--entrypoint","bash","vllm/vllm-openai:latest","-c",f"mkdir -p {FS}{S} && cp /o/part_{part:03d}.jsonl /o/part_{part:03d}.done {FS}{S}/"],check=False,capture_output=True)
    print(f"part {part:03d}: {len(D)} talks",st,flush=True)
for d in rows():
    d=keep(d)
    if not d: continue
    buf.append(d)
    if len(buf)==20000: flush(buf,part); buf=[]; part+=1
if buf: flush(buf,part)
open(O+"ALL_DONE","w").write(json.dumps(st)); print("finished",st,flush=True)
