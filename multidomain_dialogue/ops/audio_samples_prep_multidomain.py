import json,glob,random,os
P="/tmp/claude-2015/s/055105423159/scratchpad/mdaudio/"; H="/nvme/dhruv.patil_text_data/multidomain_night/out_express/"; R=random.Random(8)
V=[json.loads(l) for l in open("/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl")]; G={g:[v for v in V if v["gender"]==g] for g in("male","female")}
plan=[("healthcare",0),("telecom",0),("legal",0),("agriculture",0),("food_cooking",1),("entertainment_sports",1),("daily_life_household",1),("news_current_affairs",1)]
meta=[]
for dom,chat in plan:
    fs=sorted(glob.glob(H+dom+"/*.json"),key=os.path.getmtime)[-400:]; R.shuffle(fs)
    for f in fs:
        d=json.load(open(f)); U=d["utterances"]
        if bool(d["card"].get("peer_known"))!=bool(chat) or not 12<=len(U)<=22 or not any(u.get("interrupts") for u in U): continue
        break
    T={t["idx"]:t for t in d["timeline"] if t["kind"]=="turn"}
    if len(T)!=len(U): continue
    sp={}; used=set()
    for who in ("caller","agent"):
        p=d["card"][who]; g=p.get("gender") or d["card"].get("caller_gender") or "female"; v=R.choice([x for x in G[g] if x["voice_id"] not in used]); used.add(v["voice_id"]); sp[p["name"]]=dict(gender=g,voice=v["voice_id"],wps=2.4,accent=v["accent"])
    names={u["speaker"] for u in U}
    if not names<=set(sp): continue
    bcs=lambda u:[(dict(text=b.get("text",""),after=b.get("after")) if isinstance(b,dict) else dict(text=str(b))) for b in u.get("backchannels") or []]
    S=dict(speakers=sp,utterances=[dict(sp=u["speaker"],emo=f"{u.get('voice','natural')}|{u.get('energy',3)}",interrupt=bool(u.get("interrupts")),text=u["text_tagged"],bc=bcs(u)) for u in U])
    O=dict(utterances=[dict(start_time=T[i]["start"],end_time=T[i]["end"],backchannels=[]) for i in range(len(U))])
    k=d["id"]; json.dump(S,open(P+f"scripts/{k}.json","w"),ensure_ascii=False); json.dump(O,open(P+f"src/{k}.json","w"))
    meta.append(dict(k=k,domain=d["card"]["domain"],situation=d["card"]["situation"],chat=chat,utt=U,speakers=sp,feeling=(d["card"].get("express") or {}).get("feeling","")))
json.dump(meta,open(P+"meta.json","w"),ensure_ascii=False); print(len(meta),[(m["domain"][:10],m["chat"]) for m in meta])
