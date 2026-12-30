import json,glob,random,collections
P="/tmp/claude-2015/s/055105423159/scratchpad/sodaaudio/"; R=random.Random(30)
J={}
for l in open("/nvme/dhruv.patil_text_data/soda_conv/judged/all.jsonl"): x=json.loads(l); J[x["id"]]=x["verdict"]
L=[]
for f in sorted(glob.glob("/nvme/dhruv.patil_text_data/soda_conv/out/*.jsonl")):
    ls=[l for l in open(f) if l.endswith("\n")][-250:]; L+=[x for x in map(json.loads,ls) if "skip" not in x and J.get(x["id"])!="fail" and min(x["card"]["caller"].get("age",30),x["card"]["agent"].get("age",30))>=18]
V=[json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl")]; G={g:[v for v in V if v["gender"]==g] for g in("male","female")}
want=["Relationships & feelings","Daily life & household","Work & career","Education","Healthcare","Food & cooking","Travel & hospitality","Entertainment & sports"]; pick=[]
for w in want:
    c=[d for d in L if d["card"]["domain"]==w and any(u["interrupts"] for u in d["utterances"]) and 12<=len(d["utterances"])<=20]
    if c: pick.append(R.choice(c))
meta=[]
for d in pick:
    sp={}; used=set()
    for u in d["utterances"]:
        if u["speaker"] in sp: continue
        g=(d["card"].get("s1") or {}).get("gender") if False else None
        p=d["card"]["caller"] if d["card"].get("caller",{}).get("name")==u["speaker"] else d["card"].get("agent",{})
        g=p.get("gender") or R.choice(["male","female"]); v=R.choice([x for x in G[g] if x["voice_id"] not in used]); used.add(v["voice_id"]); sp[u["speaker"]]=dict(gender=g,voice=v["voice_id"],wps=2.4,accent=v["accent"])
    U=[]; O=[]; t=0.0
    for i,u in enumerate(d["utterances"]):
        U.append(dict(sp=u["speaker"],emo=f"{u['voice']}|{u.get('energy',3)}",interrupt=bool(u["interrupts"]),text=u["text_tagged"],bc=[]))
        gap=-0.35 if u["interrupts"] else R.choice([0.15,0.25,0.35,0.5,0.7,0.9]); st=max(0,t+gap); dur=len(u["text"].split())/2.5+0.3; O.append(dict(start_time=round(st,2),end_time=round(st+dur,2))); t=st+dur
    k=d["id"]; json.dump(dict(speakers=sp,utterances=U),open(P+f"scripts/{k}.json","w"),ensure_ascii=False); json.dump(dict(utterances=O),open(P+f"src/{k}.json","w"))
    meta.append(dict(k=k,domain=d["card"]["domain"],situation=d["card"]["situation"],source=d["card"]["cause"],utt=d["utterances"],speakers=sp))
json.dump(meta,open(P+"meta.json","w"),ensure_ascii=False); print(len(meta),[m["domain"][:12] for m in meta])
