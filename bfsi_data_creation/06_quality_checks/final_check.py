import json,glob,os,re,sys,collections
root,D=sys.argv[1],sys.argv[2]
DROP=set("sies_M1300,sies_M805,spont_152,sies_M654,sies_M118,spont_179,sies_M1650,sies_F271,sies_M2013,sies_M1847,spont_071,spont_154,spont_159,sies_M1273,sies_M1823,sies_M1033,spont_039,spont_047,sies_M2148,indictimit_M33,indictimit_M26".split(","))
reg={}
for l in open("/fsx/speech_data/team_folders/dhruv.patil/insurance_gen/voice_registry.jsonl"):
    r=json.loads(l); reg[r["voice_id"]]=r["gender"]
strip=lambda t: re.sub(r"\[[^\]]*\]","",t).strip()
SIR=re.compile(r"\bsir\b"); MAD=re.compile(r"\b(madam|ma'am)\b")
def cue(t):
    s,m=bool(SIR.search(t)),bool(MAD.search(t)); return "male" if s and not m else "female" if m and not s else None
def order(n): return 2 if n.startswith("fix2") else 1 if n.startswith("fix") else 0
cur={}
for d in sorted(os.listdir(root+"/out"),key=order):
    m=re.match(r"^(?:g2?_|fix2?_)(review_)?(\d+k)$",d)
    if not m: continue
    key=("review/" if m.group(1) else "")+m.group(2)
    for f in glob.glob(f"{root}/out/{d}/*/BFSI-*/timeline.json"): cur[(key,f.split("/")[-2])]=(f,d)
res=collections.defaultdict(collections.Counter); bad=collections.defaultdict(list)
for (key,name),(f,d) in cur.items():
    c=res[key]; c["dialogues"]+=1; dd=os.path.dirname(f)
    for fn in ("dialogue.wav","dialogue_mono.wav","dialogue.json"):
        if not os.path.exists(f"{dd}/{fn}"): c["missing_file"]+=1; bad[key].append((name,"missing "+fn))
    try: t=json.load(open(f)); u=json.load(open(f"{dd}/dialogue.json"))["utterances"]
    except Exception as e: c["unreadable"]+=1; bad[key].append((name,"unreadable")); continue
    refs=t["refs"]; ag=refs["S2"]["ref_id"]; cu=refs["S1"]["ref_id"]
    if {ag,cu}&DROP: c["dropped_voice"]+=1; bad[key].append((name,"dropped voice"))
    if ag==cu: c["same_voice_both_roles"]+=1; bad[key].append((name,"same voice"))
    al=" ".join(x["text"] for x in u if x["speaker"]=="S2").lower(); cl=" ".join(x["text"] for x in u if x["speaker"]=="S1").lower()
    ga,gc=cue(cl),cue(al)
    if ga and reg.get(ag)!=ga: c["agent_gender_mismatch"]+=1; bad[key].append((name,"agent gender"))
    if gc and reg.get(cu)!=gc: c["customer_gender_mismatch"]+=1; bad[key].append((name,"customer gender"))
    if len(t["timeline"])!=len(u): c["turn_count_mismatch"]+=1; bad[key].append((name,"turn count"))
    fl=0
    for x in t["timeline"]:
        w=len(strip(x["text"]).split()); dd2=x["end"]-x["start"]
        if w>=6 and dd2>0 and (w/dd2>4.9 or w/dd2<1.4): fl+=1
    if fl: c["flagged_dialogues"]+=1; c["flagged_turns"]+=fl; bad[key].append((name,f"flagged turns {fl}"))
    if cur[(key,name)][1].startswith("g_") or cur[(key,name)][1].startswith("g2_"): pass
for k in sorted(res):
    src=len([1 for p in glob.glob(f"{D}/{k.replace('review/','')}/{'_review/' if k.startswith('review') else ''}S*/BFSI-*.json")])
    print(k,"rendered",res[k]["dialogues"],"of source",src,dict((a,b) for a,b in res[k].items() if a!="dialogues"))
json.dump({k:v for k,v in bad.items()},open(f"{root}/logs/final_check_bad_{os.uname().nodename}.json","w"))
print("TOTAL dialogues",sum(r["dialogues"] for r in res.values()),"| issues:",{a:sum(r[a] for r in res.values()) for a in ("flagged_dialogues","flagged_turns","dropped_voice","same_voice_both_roles","agent_gender_mismatch","customer_gender_mismatch","missing_file","unreadable","turn_count_mismatch")})
