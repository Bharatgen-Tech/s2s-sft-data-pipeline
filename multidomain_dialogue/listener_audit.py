"""Listener audit (29 Dec): what a person HEARING the call would notice, measured on a sample of approved dialogues. Usage: listener_audit.py [n=8000] [minutes, 0=all]"""
import json,glob,random,re,sys,os,time,collections
H="/nvme/dhruv.patil_text_data/multidomain_night/out_judged"; N=int(sys.argv[1]) if len(sys.argv)>1 else 8000; M=int(sys.argv[2]) if len(sys.argv)>2 else 0
F=glob.glob(H+"/*/*.json"); F=[f for f in F if not M or os.path.getmtime(f)>time.time()-M*60]; random.seed(7); random.shuffle(F); D=[]
for f in F:
    try: d=json.load(open(f))
    except Exception: continue
    if d["status"]=="pass": D.append(d)
    if len(D)>=N: break
HOT={"angry","furious","frustrated","irritated"}; UP={"happy","excited","cheerful","amused","delighted","joyful"}; LOW={"sad","crying","heartbroken","grieving","panicked","terrified","desperate"}; FLAT={"neutral","informative","professional","curious","matter-of-fact"}
hit=collections.defaultdict(list); den=collections.Counter()
def add(k,d,i): U=d["utterances"]; hit[k].append(" / ".join(f"{u['spk']}[{u['emotion']}] {u['text'][:85]}" for u in U[max(0,i-1):i+1]))
for d in D:
    U=d["utterances"]; peer=d["card"].get("peer_known"); last={}; seen=collections.Counter()
    for i,u in enumerate(U):
        e=u.get("emotion","neutral"); t=u["text"]; p=U[i-1] if i else None
        if p and p["spk"]!=u["spk"]:
            if p["emotion"] in LOW: den["reply to a very sad/panicked line"]+=1; e in FLAT and add("reply to a very sad/panicked line is flat",d,i)
            if p["emotion"] in HOT and not peer and u["spk"]=="S2": den["agent reply to an angry line"]+=1; e in UP and add("agent sounds happy at an angry caller",d,i)
        if u["spk"] in last:
            den["turn pairs"]+=1; a=last[u["spk"]]
            if (a in HOT|LOW and e in UP) or (a in UP and e in HOT|LOW): add("one person jumps between angry/sad and happy in one step",d,i)
        last[u["spk"]]=e; den["turns"]+=1
        if re.search(r"\b(ha ha|haha|hehe|lol)\b",t,re.I) and e in HOT|LOW: add("laughs while tagged angry/sad",d,i)
        if "?" not in t and len(t.split())>5:
            k=re.sub(r"[^a-z ]","",t.lower()); seen[k]+=1
            if seen[k]==2: add("same sentence said twice in a talk",d,i)
        if re.search(r"\d|%|₹|https?:|www\.|/|\*|\(|\)",t): add("digits or symbols a voice cannot read",d,i)
        if re.search(r"\b[A-Z]{2,}\b",t): den["abbrev turns"]+=1
        if p and p["spk"]==u["spk"] and i>1 and U[i-2]["spk"]==u["spk"]: add("same person speaks 3 turns in a row",d,i)
    den["talks"]+=1
    if U[-1]["text"].rstrip().endswith(("—","?")): add("talk ends on a cut-off or a question",d,len(U)-1)
    if len({u["emotion"] for u in U if u["spk"]=="S2"})<=1 and len(U)>12: add("second speaker has one emotion all through",d,len(U)-1)
    a,b=d["card"]["caller"]["name"].split()[0],d["card"]["agent"]["name"].split()[0]
    if a.lower()==b.lower(): add("both speakers share a first name",d,1)
    for u in U:
        if (n:=a if u["spk"]=="S1" else b) and re.search(rf"^(?:hello|hi|yes|okay|thank you|thanks|sorry|listen),? {re.escape(n)}\b(?! (?:here|speaking|this|from))",u["text"],re.I): add("speaker calls the other by their own name",d,U.index(u)); break
print("talks",len(D)); dn={"reply to a very sad/panicked line is flat":"reply to a very sad/panicked line","agent sounds happy at an angry caller":"agent reply to an angry line","one person jumps between angry/sad and happy in one step":"turn pairs"}
for k,v in sorted(hit.items(),key=lambda x:-len(x[1])):
    q=dn.get(k,"talks"); print(f"\n{k}: {len(v)} of {den[q]} {q if q!='talks' else 'talks'} ({100*len(v)/max(1,den[q]):.1f}%)"); [print("    ",x[:260]) for x in random.sample(v,min(2,len(v)))]
