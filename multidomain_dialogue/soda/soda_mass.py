"""Full SODA conversion (30 Dec). One jsonl per shard, resumable by source id. Usage: soda_mass.py SHARD WORKERS"""
import json,os,sys,time,threading,concurrent.futures as cf
S="/nvme/dhruv.patil_text_data/soda_conv/"; sys.path.insert(0,"/nvme/dhruv.patil_text_data/multidomain_night/code"); import soda_conv as V
import re; HARM=re.compile(r"sexual|explicit|self.?harm|suicid|abuse|molest|rape|violen|cruel|hurt|kill|harm|torture|weapon|crime|illegal|safety",re.I)
k,w=int(sys.argv[1]),int(sys.argv[2]); out=S+f"out/{k}.jsonl"; done=set()
if os.path.exists(out):
    for l in open(out):
        try:
            x=json.loads(l)
            if "skip" in x and HARM.search(x["skip"]): continue   # 30 Dec: harm stories are now written as safety talks, redo them
            done.add((x["source"]["split"],x["source"]["i"]))
        except Exception: pass
T=[r for r in map(json.loads,open(S+f"in/{k}.jsonl")) if (r["split"],r["i"]) not in done]; F=open(out,"a"); L=threading.Lock(); c=dict(done=0,skip=0,none=0,err=0); t0=time.time(); last=[""]
def go(r):
    try: d=V.one(r,r["i"]*3+len(r["split"])); q="none" if not d else "skip" if "skip" in d else "done"
    except Exception as e: d=None; q="err"; last[0]=str(e)[:120]; time.sleep(2)
    with L:
        c[q]+=1
        if d: d["source"]=dict(split=r["split"],i=r["i"]); F.write(json.dumps(d,ensure_ascii=False)+"\n"); F.flush()
def log():
    while True: time.sleep(30); print(time.strftime("%H:%M"),c,f"{c['done']/(time.time()-t0)*3600:.0f}/h",last[0],flush=True)
threading.Thread(target=log,daemon=True).start()
with cf.ThreadPoolExecutor(w) as ex:
    import itertools; it=iter(T); P=set(ex.submit(go,r) for r in itertools.islice(it,w*2))
    while P:
        D,P=cf.wait(P,return_when=cf.FIRST_COMPLETED); P|=set(ex.submit(go,r) for r in itertools.islice(it,len(D)))
print("finished",c,flush=True)
