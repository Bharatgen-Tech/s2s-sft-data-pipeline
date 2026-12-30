"""Hours, service share and 3 fresh samples. Reads each finished file once: results are kept in totals_cache.json and only new or changed files are read (30 Dec)."""
import json,os,sys,time,random,collections
from multiprocessing import Pool
H="/nvme/dhruv.patil_text_data/multidomain_night/"; O=H+"out_judged"; C=H+"totals_cache.json"; M=int(sys.argv[1]) if len(sys.argv)>1 else 40; t=time.time()
def rd(p):
    try: d=json.load(open(p)); return p,(d["status"]=="pass",d["card"]["domain"],d["est_seconds"],bool(d["card"].get("peer_known")))
    except Exception: return p,None
if __name__=="__main__":
    try: K=json.load(open(C))
    except Exception: K={}
    N={}; todo=[]; fresh=[]
    for dm in os.scandir(O):
        if not dm.is_dir(): continue
        for e in os.scandir(dm.path):
            if not e.name.endswith(".json"): continue
            s=e.stat(); k=dm.name+"/"+e.name; v=K.get(k)
            if v and v[0]==s.st_size: N[k]=v
            else: todo.append((e.path,k,s.st_size))
            if s.st_mtime>t-M*60: fresh.append(e.path)
    with Pool(24) as p:
        for (path,k,sz),(_,r) in zip(todo,p.imap(rd,[x[0] for x in todo],chunksize=200)):
            if r: N[k]=[sz,*r]
    json.dump(N,open(C+".tmp","w")); os.replace(C+".tmp",C)
    h=collections.Counter(); s=collections.Counter()
    for sz,ok,d,sec,peer in N.values():
        if ok: h[d]+=sec/3600; s[d]+=0 if peer else sec/3600
    print("TOTAL",round(sum(h.values())),{k[:9]:f"{round(v)}h {100*s[k]/v:.0f}%svc" for k,v in h.most_common()},f"| read {len(todo)} files in {time.time()-t:.0f}s")
    random.seed(int(t)//3600); random.shuffle(fresh); G={}
    for f in fresh:
        try: d=json.load(open(f))
        except Exception: continue
        if d["status"]!="pass": continue
        k="farm" if d["card"]["domain"]=="Agriculture" else "chat" if d["card"].get("peer_known") else "service"; G.setdefault(k,d)
        if len(G)==3: break
    for k,d in G.items():
        c=d["card"]; print(f"\n=== {c['domain']} | r{c.get('judge_round')} | {c['situation'][:90]} | {c['agent']['role'][:35]}")
        for u in d["utterances"][:28]: print(f"{u['spk']}{'>' if u.get('interrupts') else ' '}[{u['emotion']}] {u['text'][:130]}")
