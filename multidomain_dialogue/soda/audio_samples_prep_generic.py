import json,random,sys
P=sys.argv[1]; SRC=sys.argv[2]; N=int(sys.argv[3]); R=random.Random(4); acc=set(sys.argv[4].split(",")) if len(sys.argv)>4 else None
V=[json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl")]
G={g:[v for v in V if v["gender"]==g and (not acc or v["accent"] in acc)] or [v for v in V if v["gender"]==g] for g in("male","female")}
L=[json.loads(l) for l in open(SRC) if l.strip()]; L=[d for d in L if "skip" not in d and 12<=len(d["utterances"])<=20 and min(d["card"]["caller"].get("age") or 30,d["card"]["agent"].get("age") or 30)>=18]
if "--safety" in sys.argv: L=[d for d in L if d["card"].get("safety")]
R.shuffle(L); meta=[]; seen=set()
for d in L:
    if d["card"]["domain"] in seen and "--safety" not in sys.argv: continue
    seen.add(d["card"]["domain"]); sp={}; used=set()
    for who in("caller","agent"):
        p=d["card"][who]; p["gender"]=p.get("gender") if p.get("gender") in G else "female"; v=R.choice([x for x in G[p["gender"]] if x["voice_id"] not in used]); used.add(v["voice_id"]); sp[p["name"]]=dict(gender=p["gender"],voice=v["voice_id"],wps=2.3,accent=v["accent"])
    if not {u["speaker"] for u in d["utterances"]}<=set(sp): continue
    U=[]; O=[]; t=0.0
    for u in d["utterances"]:
        U.append(dict(sp=u["speaker"],emo=f"{u['voice']}|{u.get('energy',3)}",interrupt=bool(u["interrupts"]),text=u["text_tagged"],bc=[]))
        gap=-0.35 if u["interrupts"] else R.choice([0.15,0.25,0.35,0.5,0.7]); st=max(0,t+gap); dur=len(u["text"].split())/2.3+0.3; O.append(dict(start_time=round(st,2),end_time=round(st+dur,2),backchannels=[])); t=st+dur
    k=d["id"]; json.dump(dict(speakers=sp,utterances=U),open(P+f"/scripts/{k}.json","w"),ensure_ascii=False); json.dump(dict(utterances=O),open(P+f"/src/{k}.json","w"))
    meta.append(dict(k=k,domain=d["card"]["domain"],situation=d["card"]["situation"],source=d["card"]["cause"],lang=d["card"].get("code_switch"),safety=d["card"].get("safety"),utt=d["utterances"],speakers=sp))
    if len(meta)==N: break
json.dump(meta,open(P+"/meta.json","w"),ensure_ascii=False); print(len(meta),[(m["domain"][:12],m["lang"],m["safety"]) for m in meta])
