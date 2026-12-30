"""Express pass over every approved English talk (30 Dec). Resumable: skips finished files. Usage: express_mass.py SHARD NSHARDS WORKERS"""
import json,os,sys,time,threading,random,concurrent.futures as cf
H="/nvme/dhruv.patil_text_data/multidomain_night/"; sys.path.insert(0,H+"code"); import express_pass as X
s,n,w=map(int,sys.argv[1:4]); O=H+"out_express/"; C=json.load(open(H+"totals_cache.json"))
K=sorted(l.split("/out_judged/")[1] for l in open(H+"export/keep.txt").read().split("\n") if l)   # 30 Dec: the cleaned list (295,227 talks), not every pass
T=[k for i,k in enumerate(K) if i%n==s]
random.Random(s).shuffle(T); c=dict(done=0,none=0,err=0); L=threading.Lock(); t0=time.time()
for d in os.listdir(H+"out_judged"): os.makedirs(O+d,exist_ok=True)
def go(k):
    if os.path.exists(O+k): return
    try:
        d=json.load(open(H+"out_judged/"+k))
        if d["status"]!="pass": return
        N=X.express(d); r="done" if N else "none"
        if N: N["status"]="express"; json.dump(N,open(O+k+f".{s}t","w"),ensure_ascii=False); os.replace(O+k+f".{s}t",O+k)
    except Exception as e: r="err"; time.sleep(2)
    with L: c[r]+=1
def log():
    while True: time.sleep(60); print(time.strftime("%H:%M"),c,f"{c['done']/(time.time()-t0)*3600:.0f}/h",flush=True)
threading.Thread(target=log,daemon=True).start()
with cf.ThreadPoolExecutor(w) as ex: list(ex.map(go,T))
print("finished",c,flush=True)
