import json,gzip,random,sys,re
sys.path.insert(0,"/tmp/claude-2015/s/055105423159/scratchpad/matched"); from voice_match import Matcher
P="/tmp/claude-2015/s/055105423159/scratchpad/matched/"; F="/fsx/speech_data/team_folders/dhruv.patil/sft-data/multidomain_dialogue_data/final/"; R=random.Random(11)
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
for dom,ok in want:
    L=[json.loads(l) for l in gzip.open(F+dom+".jsonl.gz","rt")]; R.shuffle(L)
    for d in L:
        U=d["utterances"]
        if not 12<=len(U)<=20 or not ok(d["card"]): continue
        T={t["idx"]:t for t in d["timeline"] if t["kind"]=="turn"}
        if len(T)!=len(U): continue
        sp,why=voices(d)
        if not {u["speaker"] for u in U}<=set(sp): continue
        break
    else:
        print('no match for',dom); continue
    bcs=lambda u:[(dict(text=b.get("text",""),after=b.get("after")) if isinstance(b,dict) else dict(text=str(b))) for b in u.get("backchannels") or []]
    S=dict(speakers=sp,utterances=[dict(sp=u["speaker"],emo=f"{u.get('voice','natural')}|{u.get('energy',3)}",interrupt=bool(u.get("interrupts")),text=u["text_tagged"],bc=bcs(u)) for u in U])
    O=dict(utterances=[dict(start_time=T[i]["start"],end_time=T[i]["end"],backchannels=[]) for i in range(len(U))])
    k=d["id"]; json.dump(S,open(P+f"scripts/{k}.json","w"),ensure_ascii=False); json.dump(O,open(P+f"src/{k}.json","w"))
    meta.append(dict(k=k,set="Multi-domain",domain=d["card"]["domain"],situation=d["card"]["situation"],utt=U,speakers=sp,why=why))
H=[json.loads(l) for f in ("/nvme/dhruv.patil_text_data/hinglish_conv/out/5.jsonl","/nvme/dhruv.patil_text_data/hinglish_conv/out/17.jsonl") for l in open(f).read().splitlines()[-400:]]
R.shuffle(H); seen=set()
for d in H:
    U=d["utterances"]; c=d["card"]
    if c.get("safety") or not 12<=len(U)<=18 or c.get("city") in seen or not {u["speaker"] for u in U}<={c["caller"]["name"],c["agent"]["name"]}: continue
    seen.add(c.get("city")); sp,why=voices(d,hindi=True)
    O=[];t=0.0;Ux=[]
    for u in U:
        Ux.append(dict(sp=u["speaker"],emo=f"{u['voice']}|{u.get('energy',3)}",interrupt=bool(u["interrupts"]),text=u["text_tagged"],bc=[]))
        gap=-0.35 if u["interrupts"] else R.choice([0.15,0.25,0.35,0.5,0.7]); st=max(0,t+gap); dur=len(u["text"].split())/2.3+0.3; O.append(dict(start_time=round(st,2),end_time=round(st+dur,2),backchannels=[])); t=st+dur
    k=d["id"]; json.dump(dict(speakers=sp,utterances=Ux),open(P+f"scripts/{k}.json","w"),ensure_ascii=False); json.dump(dict(utterances=O),open(P+f"src/{k}.json","w"))
    meta.append(dict(k=k,set="Hinglish",domain=c["domain"],situation=c["situation"]+" ("+c.get("city","")+")",utt=U,speakers=sp,why=why))
    if len(seen)==4: break
json.dump(meta,open(P+"meta.json","w"),ensure_ascii=False,indent=1)
for m in meta:
    print(m["set"],"|",m["domain"]); [print("   ",n,":",w["persona"][:70],"->",w["voice"]) for n,w in m["why"].items()]
