"""31 Dec (Dhruv chose option A): multi-domain training text = per talk, the better of v1 (original) and v3 (written again from its
card with the SODA/Hinglish writer rules). Both are scored by the audit reviewer; v3 is kept unless it has a wrong fact / incoherent
flag or a lower natural score (test on 200: natural 6.4 -> 7.1, wrong facts 4% -> 1%). v1 rows get the punctuation pass and keep
their timeline; v3 rows are SODA-like (no timeline: backchannels/timing from bcpass). Parts: train_render/multidomain_v2/part_NNN.jsonl + .done"""
import json,gzip,glob,re,os,sys,subprocess,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,"/nvme/dhruv.patil_text_data/wt_multidomain/multidomain_dialogue/voices")
import md_v3 as V3, audit_text_rev as AR
from emopunct import emopunct
TH=int(sys.argv[1]); O="/nvme/dhruv.patil_text_data/train_render/multidomain_v2/"; os.makedirs(O,exist_ok=True); FS="/fsx/speech_data/team_folders/dhruv.patil/sft-data/train_render/"
HELD={l.rstrip("\n").split("\t")[-1] for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/eval500/heldout_ids.txt")}
PAT=re.compile(r"\bchai\b|\btea\b|coffee",re.I)
def rv(U): return AR.review(dict(utterances=[dict(speaker=u["speaker"],text=u["text"]) for u in U]))
def punct(d):
    U=d["utterances"]; V=[dict(text=u.get("text_tagged") or u["text"],voice=u.get("voice") or u.get("emotion","")) for u in U]
    for u,t in zip(U,emopunct(V)): u["text_tagged"]=t; u["text"]=re.sub(r"\s{2,}"," ",re.sub(r"\[[^\]]*\]","",t)).strip()
    d["punct"]=True; return d
def build(d):
    try: n=V3.one(d)
    except Exception: n=None
    if n: n.pop("_U",None)
    r_new=rv(n["utterances"]) if n else None; r_old=rv(d["utterances"])
    bad=lambda r: (not r) or bool({"wrong_fact","incoherent"}&set(r.get("flags",[])))
    if n and not bad(r_new) and (not r_old or r_new.get("natural",0)>=r_old.get("natural",0)):
        n["pick"]="v3"; n["review"]=r_new; n["review_v1"]=r_old; return n
    d=punct(d); d["pick"]="v1"; d["review"]=r_old; d["review_v3"]=r_new; return d
def rows():
    for f in sorted(glob.glob("/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/final/*.jsonl.gz")):
        for l in gzip.open(f,"rt"):
            d=json.loads(l); c=d.get("card") or {}
            if d["id"] in HELD or c.get("caller",{}).get("name")==c.get("agent",{}).get("name"): continue
            yield d
EX=cf.ThreadPoolExecutor(TH); buf=[]; part=0
def flush(buf,part):
    if os.path.exists(O+f"part_{part:03d}.done"): return
    D=[x for x in EX.map(build,buf) if x]
    open(O+f"part_{part:03d}.jsonl","w").write("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in D)); open(O+f"part_{part:03d}.done","w").write(str(len(D)))
    subprocess.run(["docker","run","--rm","--label","owner=dhruv.patil","--name",f"dhruv.patil-trcp-mdv2-{part}","-v","/fsx:/fsx","-v",f"{O}:/o:ro","--entrypoint","bash","vllm/vllm-openai:latest","-c",f"mkdir -p {FS}multidomain_v2 && cp /o/part_{part:03d}.jsonl /o/part_{part:03d}.done {FS}multidomain_v2/"],check=False,capture_output=True)
    import collections; print(f"part {part:03d}: {len(D)} talks",collections.Counter(x["pick"] for x in D),flush=True)
for d in rows():
    buf.append(d)
    if len(buf)==20000: flush(buf,part); buf=[]; part+=1
if buf: flush(buf,part)
open(O+"ALL_DONE","w").write("done"); print("finished",flush=True)
