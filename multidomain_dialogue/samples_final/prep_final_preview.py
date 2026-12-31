import json,gzip,random,sys,re
sys.path.insert(0,"/tmp/claude-2015/s/055105423159/scratchpad/final"); from voice_match import Matcher
from emopunct import emopunct
import bcpass
P="/tmp/claude-2015/s/055105423159/scratchpad/final/"; F="/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/final/"; R=random.Random(2027)
want=[("healthcare",lambda c:(c["caller"].get("age") or 0)>=60),("agriculture",lambda c:"rural" in c["caller"].get("desc","")),("education",lambda c:(c["caller"].get("age") or 99)<25),
 ("government_services",lambda c:(c["caller"].get("age") or 0)>=50),("telecom",lambda c:True),("legal",lambda c:True),
 ("daily_life_household",lambda c:True),("travel_hospitality",lambda c:c["caller"].get("region")=="Northeast" or c["caller"].get("region")=="West")]
M=Matcher(seed=3); meta=[]
def voices(d,hindi=False):
    sp={}; used=set(); why={}; M.hindi=hindi; like=None
    for who in("caller","agent"):
        p=d["card"][who]; g=p.get("gender") if p.get("gender") in("male","female") else "female"
        place=" ".join(str(x) for x in (p.get("desc",""),d["card"].get("city",""),d["card"].get("situation",""),d["card"]["caller"].get("desc","") if who=="agent" else ""))   # agent is local to the caller
        rural=True if "rural" in place.lower() else (False if "urban" in place.lower() else None)
        v,w=M.pick(g,p.get("age"),place,p.get("region") or d["card"]["caller"].get("region"),rural,used,like); used.add(v["voice_id"]); like=v["accent"]
        sp[p["name"]]=dict(gender=g,voice=v["voice_id"],wps=2.4,accent=v["accent"])
        why[p["name"]]=dict(persona=f"{p.get('age','?')}, {g}, {p.get('desc','')[:90]}",voice=f"{v['accent']} · {v['gender']} · {v.get('age_group')} · {v.get('state','').title()} · {v.get('area','')}",want=w)
    return sp,why
import glob,os
HELD={l.rstrip("\n").split("\t")[-1] for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/eval500/heldout_ids.txt")}
PAT=re.compile(r"चाय|कॉफ़ी|कॉफी|\bchai\b|\btea\b|coffee",re.I)
def patches(s):
    P={}
    if os.path.exists(f"/nvme/dhruv.patil_text_data/endfix/{s}.jsonl"):
        for l in open(f"/nvme/dhruv.patil_text_data/endfix/{s}.jsonl"): p=json.loads(l); P[p["id"]]=p
    return P
EP={"soda":patches("soda"),"hinglish":patches("hinglish")}
def ending(d,s):
    U=d["utterances"]
    if s in EP and d["id"] in EP[s]: p=EP[s][d["id"]]; d["utterances"]=U[:p["from"]]+p["utterances"]; return d,True
    if PAT.search(" ".join(u["text"] for u in U[-3:])): return None,False
    return d,False
def punct(U):   # final rule: punctuate the line the voice reads (sound tags kept); text = same without tags
    V=[dict(text=u.get("text_tagged") or u["text"],voice=u.get("voice","")) for u in U]
    for u,t in zip(U,emopunct(V)): u["text_tagged"]=t; u["text"]=re.sub(r"\s{2,}"," ",re.sub(r"\[[^\]]*\]","",t)).strip()
def ok_people(d):
    c=d["card"]; return c["caller"]["name"]!=c["agent"]["name"] and {u["speaker"] for u in d["utterances"]}<={c["caller"]["name"],c["agent"]["name"]}
import concurrent.futures as cf
EX=cf.ThreadPoolExecutor(32); FUT=[]
def md_rest(d,U,T,sp,why):
    punct(U)
    S=dict(speakers=sp,utterances=[dict(sp=u["speaker"],emo=f"{u.get('voice','natural')}|{u.get('energy',3)}",interrupt=bool(u.get("interrupts")),text=u["text_tagged"],bc=[]) for u in U])
    O=dict(utterances=[dict(start_time=T[i]["start"],end_time=T[i]["end"],backchannels=[]) for i in range(len(U))])
    for t in d["timeline"]:
        if t["kind"]=="backchannel" and t["idx"]<len(U):
            S["utterances"][t["idx"]]["bc"].append(dict(text=t["text"])); O["utterances"][t["idx"]]["backchannels"].append(dict(start_time=t["start"],end_time=t["end"]))
    if sum(len(u["bc"]) for u in S["utterances"])<1.5*sum(len(u["text"].split()) for u in U)/2.6/60:
        bcpass.add(S["utterances"],False,R)
        for u,o in zip(S["utterances"],O["utterances"]): o["backchannels"]+=[{}]*(len(u["bc"])-len(o["backchannels"]))
    k=d["id"]; json.dump(S,open(P+f"scripts/{k}.json","w"),ensure_ascii=False); json.dump(O,open(P+f"src/{k}.json","w"))
    return (dict(k=k,set="Multi-domain",domain=d["card"]["domain"],situation=d["card"]["situation"],utt=U,speakers=sp,why=why,patched=False))

# multi-domain: random domains, 1 random talk each
doms=sorted(os.path.basename(f)[:-9] for f in glob.glob(F+"*.jsonl.gz")); R.shuffle(doms)
for dom in doms[:10]:
    L=[json.loads(l) for i,l in zip(range(4000),gzip.open(F+dom+".jsonl.gz","rt"))]; R.shuffle(L)
    for d in L:
        U=d["utterances"]
        if d["id"] in HELD or len(U)>24 or not ok_people(d): continue
        T={t["idx"]:t for t in d["timeline"] if t["kind"]=="turn"}
        if len(T)!=len(U): continue
        break
    sp,why=voices(d); FUT.append(EX.submit(md_rest,d,U,T,sp,why))
def ot_rest(d,s,hindi,pat,sp,why):
    U=d['utterances']; punct(U)
    Ux=[dict(sp=u["speaker"],emo=f"{u.get('voice','natural')}|{u.get('energy',3)}",interrupt=bool(u.get("interrupts")),text=u["text_tagged"],bc=[]) for u in U]
    bcpass.add(Ux,hindi,R); O=bcpass.timing(Ux,R)
    for u,o in zip(Ux,O): o["backchannels"]=[{} for _ in u["bc"]]
    k=d["id"]; json.dump(dict(speakers=sp,utterances=Ux),open(P+f"scripts/{k}.json","w"),ensure_ascii=False); json.dump(dict(utterances=O),open(P+f"src/{k}.json","w"))
    c=d["card"]; return (dict(k=k,set="SODA → Indian" if s=="soda" else "Hindi/Hinglish",domain=c["domain"],situation=c["situation"]+(" ("+c.get("city","")+")" if c.get("city") else ""),utt=U,speakers=sp,why=why,patched=pat))

# SODA (judge-pass) and Hinglish: 4 random talks each
ok={json.loads(l)["id"] for l in open("/nvme/dhruv.patil_text_data/soda_conv/judged/all.jsonl") if '"pass"' in l}
for s,src,hindi in (("soda","/nvme/dhruv.patil_text_data/soda_conv/out/",False),("hinglish","/nvme/dhruv.patil_text_data/hinglish_conv/out/",True)):
    fs=sorted(glob.glob(src+"*.jsonl")); R.shuffle(fs); n=0
    for f in fs:
        L=[json.loads(l) for l in open(f).read().splitlines()[:3000] if '"utterances"' in l]; R.shuffle(L)
        for d in L:
            if d["id"] in HELD or (s=="soda" and d["id"] not in ok) or d["card"].get("safety") or len(d["utterances"])>24 or not ok_people(d): continue
            d,pat=ending(d,s)
            if d: break
        if not d: continue
        U=d["utterances"]; sp,why=voices(d,hindi=hindi); FUT.append(EX.submit(ot_rest,d,s,hindi,pat,sp,why))
        n+=1
        if n==10: break
meta=[f.result() for f in FUT]
json.dump(meta,open(P+"meta.json","w"),ensure_ascii=False,indent=1)
for m in meta: print(m["set"],"|",m["domain"],"|",m["k"],"| ending patched" if m["patched"] else "")
