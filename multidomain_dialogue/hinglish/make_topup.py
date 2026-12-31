"""31 Dec: 500 h EVAL text set, fully held out from training. Ratio = training mix by hours (multi-domain : SODA-Indian : Hindi/Hinglish).
Multi-domain stratified by domain; SODA only judge-pass; Hinglish split hi/hing. Chai endings: use the endfix patch if present, else skip that talk.
Out: /nvme/dhruv.patil_text_data/eval500/{multidomain,soda,hinglish}.jsonl + heldout_ids.txt (training must drop these ids)."""
import json,gzip,glob,re,random,collections
R=random.Random(501); O="/nvme/dhruv.patil_text_data/eval500/"
HELD={l.rstrip("\n").split("\t")[-1] for l in open("/fsx/speech_data/team_folders/dhruv.patil/sft-data/eval500/heldout_ids.txt")}
PAT=re.compile(r"चाय|कॉफ़ी|कॉफी|\bchai\b|\btea\b|coffee",re.I)
def est(U): return sum(len(u["text"].split()) for u in U)/2.6+0.4*len(U)
def patches(s):
    P={}
    try:
        for l in open(f"/nvme/dhruv.patil_text_data/endfix/{s}.jsonl"): p=json.loads(l); P[p["id"]]=p
    except FileNotFoundError: pass
    return P
def fix(d,P):
    U=d["utterances"]
    if d.get("id") in P: p=P[d["id"]]; d["utterances"]=U[:p["from"]]+p["utterances"]; d["ending_patched"]=True; return d
    if PAT.search(" ".join(u["text"] for u in U[-3:])) and not PAT.search(" ".join(u["text"] for u in U[:-3])): return None
    return d
# multi-domain
MD=collections.defaultdict(list); mdh=0
for f in sorted(glob.glob("/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/final/*.jsonl.gz")):
    for i,l in enumerate(gzip.open(f,"rt")):
        if i>=1500: break
        d=json.loads(l)
        if d.get("id") in HELD: continue
        T=d.get("timeline") or []; h=(max(t["end"] for t in T) if T else est(d["utterances"]))/3600
        if True: d["_h"]=h; MD[d.get("domain") or f.split("/")[-1].split(".")[0]].append(d)
mdh=12090   # known total of the finished multi-domain set
# SODA (judge pass only)
ok={json.loads(l)["id"] for l in open("/nvme/dhruv.patil_text_data/soda_conv/judged/all.jsonl") if '"pass"' in l}
SP=patches("soda"); SO=[]; soh=0
import itertools
for f in sorted(glob.glob("/nvme/dhruv.patil_text_data/soda_conv/out/*.jsonl")):
    for l in itertools.islice(open(f),6000):
        if '"utterances"' not in l: continue
        d=json.loads(l)
        if d["id"] not in ok or d["id"] in HELD: continue
        h=est(d["utterances"])/3600; soh+=h; SN=globals().get("SN",0)+1; globals()["SN"]=SN
        if R.random()<0.3: d["_h"]=h; SO.append(d)
soh=soh/SN*len(ok)   # mean hours x all judge-pass talks
HP=patches("hinglish"); HI=collections.defaultdict(list); hih=0; n=0
for f in sorted(glob.glob("/nvme/dhruv.patil_text_data/hinglish_conv/out/*.jsonl")):
    for l in itertools.islice(open(f),6000):
        d=json.loads(l)
        if d.get("id") in HELD: continue
        h=est(d["utterances"])/3600; hih+=h; n+=1
        if R.random()<0.3: d["_h"]=h; HI[d.get("lang","x")].append(d)
hih_final=hih/max(n,1)*950000   # still writing: project to the end of the run
tot=mdh+soh+hih_final; share=dict(multidomain=mdh/tot,soda=soh/tot,hinglish=hih_final/tot)
print("training hours: md %.0f soda %.0f hinglish %.0f (projected; %d talks now)"%(mdh,soh,hih_final,n)); print("shares",{k:round(v,3) for k,v in share.items()})
def take(groups,hours,P,name):
    out=[]; g=list(groups.values()); per=hours/len(g)
    for L in g:
        R.shuffle(L); h=0
        for d in L:
            if h>=per: break
            d=fix(d,P) if P is not None else d
            if not d: continue
            h+=d.pop("_h"); out.append(d)
    with open(O+name+".jsonl","w") as F:
        for d in out: F.write(json.dumps(d,ensure_ascii=False)+"\n")
    return out
res={}
res["multidomain"]=take(MD,5.0,None,"topup_multidomain")
res["soda"]=take({"all":SO},10.7,SP,"topup_soda")
res["hinglish"]=take(HI,7.5,HP,"topup_hinglish")
with open("/nvme/dhruv.patil_text_data/eval500/topup_ids.txt","w") as F:
    for k,L in res.items():
        for d in L: F.write(f"{k}\t{d['id']}\n")
for k,L in res.items(): print(k,len(L),"talks")
